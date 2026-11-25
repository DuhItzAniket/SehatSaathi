"""Local CPU speech-to-text for Indian languages with AI4Bharat IndicConformer-600M (CTC head).

Model: ``christopherthompson81/indicconformer-600m-onnx`` (MIT, a repackaged ONNX export of
``ai4bharat/indic-conformer-600m-multilingual``, MIT). No Hugging Face login and no torch are
needed: preprocessing, encoder and CTC head are plain ONNX graphs run with onnxruntime on CPU.

Pipeline per request:
  16 kHz mono float32 PCM -> Silero VAD (bundled with faster-whisper) trims silence and rejects
  clips without speech -> 80-mel features (nemo128.onnx) -> Conformer encoder -> CTC logits ->
  logits masked to the requested language's 256-token span (+ shared blank) -> greedy CTC
  decode -> SentencePiece detokenisation.

The class keeps one lazily-loaded set of sessions per process; ``transcribe`` is thread-safe
(inference is serialised by a lock so concurrent requests do not oversubscribe the CPU).

Encoder weights: ``encoder-model.int8.onnx`` (dynamic int8 MatMul weights, ~0.84 GB file, ~1.0 GB RSS) is used
when present, otherwise the FP32 export ``encoder-model.onnx`` (+ .data, ~2.5 GB RSS). Measured 24 Nov 2026 on
FLEURS hi/kn/ta/te the int8 copy is within +-0.01 WER of FP32 and about twice as fast. Create it once with
  .venv-quant/Scripts/python.exe speech_workers/indic_asr.py --quantize   (needs onnx >= 1.16; .venv-ai has 1.15)
Force a file with ``encoder_file=`` or the INDIC_ASR_ENCODER environment variable.

Nothing here logs or stores the audio or the recognised text.

CLI (for testing a file; prints the transcript of *that* file to the terminal only):
  .venv-ai/Scripts/python.exe speech_workers/indic_asr.py clip.wav --lang kn [--threads 8] [--repeat 3] [--quiet]
"""
from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_DIR = ROOT / 'data' / 'models' / 'indicconformer-600m-onnx'
SAMPLE_RATE = 16000
SUPPORTED = ('hi', 'kn', 'ta', 'te')  # the model has 22 spans; these are the ones evaluated here
INT8_ENCODER = 'encoder-model.int8.onnx'
FP32_ENCODER = 'encoder-model.onnx'
REQUIRED_FILES = ('nemo128.onnx', 'encoder-model.onnx', 'encoder-model.onnx.data', 'ctc_decoder-model.onnx',
                  'vocab.txt', 'language_spans.json', 'config.json')


@dataclass
class ASRResult:
    text: str
    language: str
    audio_s: float
    speech_s: float
    decode_s: float
    confidence: float | None = None  # mean max-posterior over emitted (non-blank) frames, 0..1
    rejected: str | None = None  # 'no_speech' when VAD found nothing worth decoding
    chunks: int = 0
    timings: dict = field(default_factory=dict)


class IndicASR:
    """IndicConformer-600M CTC recogniser for an explicitly chosen language (hi/kn/ta/te...)."""

    def __init__(self, model_dir: str | os.PathLike | None = None, threads: int | None = None, *,
                 encoder_file: str | None = None, use_vad: bool = True, min_speech_s: float = 0.30,
                 vad_threshold: float = 0.5, vad_min_silence_ms: int = 500, vad_pad_ms: int = 300,
                 max_chunk_s: float = 25.0) -> None:
        self.model_dir = Path(model_dir or os.environ.get('INDIC_ASR_MODEL_DIR') or DEFAULT_MODEL_DIR)
        self.threads = int(threads or os.environ.get('INDIC_ASR_THREADS') or 8)
        # int8 encoder when it exists (see --quantize), else the FP32 export; explicit choice wins.
        chosen = encoder_file or os.environ.get('INDIC_ASR_ENCODER') or 'auto'
        if chosen == 'auto':
            chosen = INT8_ENCODER if (self.model_dir / INT8_ENCODER).is_file() else FP32_ENCODER
        self.encoder_file = chosen
        self.use_vad = use_vad
        self.min_speech_s = min_speech_s
        self.vad_threshold = vad_threshold
        self.vad_min_silence_ms = vad_min_silence_ms
        self.vad_pad_ms = vad_pad_ms
        self.max_chunk_s = max_chunk_s
        self._load_lock = threading.Lock()
        self._run_lock = threading.Lock()
        self._loaded = False
        self.load_s: float | None = None

    # ------------------------------------------------------------------ loading
    @property
    def loaded(self) -> bool:
        return self._loaded

    ready = loaded  # same name as the server's ASREngine protocol

    def warmup(self) -> 'IndicASR':
        """Load and push 1 s of faint noise through the encoder so the first real request is not slow."""
        self.load()
        noise = (np.random.default_rng(0).standard_normal(SAMPLE_RATE) * 1e-3).astype(np.float32)
        with self._run_lock:
            self._decode(noise, 'hi')
        return self

    def missing_files(self) -> list[str]:
        names = [n for n in REQUIRED_FILES if n != FP32_ENCODER]
        names.append(self.encoder_file)
        if self.encoder_file != FP32_ENCODER:
            names.remove(FP32_ENCODER + '.data')
        return [n for n in names if not (self.model_dir / n).is_file()]

    def load(self) -> 'IndicASR':
        """Load the ONNX sessions once (idempotent, thread-safe): 3-7 s; ~1.0 GB RAM int8, ~2.5 GB FP32."""
        if self._loaded:
            return self
        with self._load_lock:
            if self._loaded:
                return self
            missing = self.missing_files()
            if missing:
                raise FileNotFoundError(f'IndicConformer files missing in {self.model_dir}: {missing}')
            import onnxruntime as ort

            t0 = time.perf_counter()
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = self.threads
            opts.inter_op_num_threads = 1
            opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            opts.log_severity_level = 3
            providers = ['CPUExecutionProvider']
            small = ort.SessionOptions()
            small.intra_op_num_threads = min(4, self.threads)
            small.inter_op_num_threads = 1
            small.log_severity_level = 3
            self._pre = ort.InferenceSession(str(self.model_dir / 'nemo128.onnx'), small, providers=providers)
            self._enc = ort.InferenceSession(str(self.model_dir / self.encoder_file), opts, providers=providers)
            self._ctc = ort.InferenceSession(str(self.model_dir / 'ctc_decoder-model.onnx'), small, providers=providers)

            cfg = json.loads((self.model_dir / 'config.json').read_text(encoding='utf-8'))
            spans = json.loads((self.model_dir / 'language_spans.json').read_text(encoding='utf-8'))
            self._blank = int(cfg['ctc']['blank_token_id'])
            vocab = (self.model_dir / 'vocab.txt').read_text(encoding='utf-8').split('\n')
            self._vocab = vocab
            self._spans = {lang: (int(s['start']), int(s['length'])) for lang, s in spans['languages'].items()}
            self._columns = {lang: np.array(list(range(start, start + length)) + [self._blank], dtype=np.int64)
                             for lang, (start, length) in self._spans.items()}
            self._loaded = True
            self.load_s = time.perf_counter() - t0
        return self

    # ------------------------------------------------------------------ public API
    @property
    def languages(self) -> tuple[str, ...]:
        self.load()
        return tuple(sorted(self._spans))

    def transcribe(self, pcm_float32_16k: np.ndarray, language: str) -> str:
        """Return the transcript ('' when the clip has no speech). ``language`` must be explicit."""
        return self.transcribe_detailed(pcm_float32_16k, language).text

    def transcribe_detailed(self, pcm_float32_16k: np.ndarray, language: str) -> ASRResult:
        lang = (language or '').strip().lower().split('-')[0]
        self.load()
        if lang not in self._spans:
            raise ValueError(f'IndicASR: unsupported language {language!r}; choose one of {sorted(self._spans)}')
        audio = np.nan_to_num(np.asarray(pcm_float32_16k, dtype=np.float32).reshape(-1))  # copy: caller's buffer untouched
        if audio.size and np.abs(audio).max() > 1.5:  # int16 passed by mistake
            audio = audio / 32768.0
        audio_s = audio.size / SAMPLE_RATE
        t0 = time.perf_counter()
        pieces = self._speech_pieces(audio)
        vad_s = time.perf_counter() - t0
        speech_s = sum(p.size for p in pieces) / SAMPLE_RATE
        if speech_s < self.min_speech_s:
            return ASRResult('', lang, audio_s, speech_s, time.perf_counter() - t0, None, 'no_speech', 0, {'vad_s': round(vad_s, 3)})
        texts, confs = [], []
        with self._run_lock:
            for piece in pieces:
                text, conf = self._decode(piece, lang)
                if text:
                    texts.append(text)
                if conf is not None:
                    confs.append(conf)
        decode_s = time.perf_counter() - t0
        return ASRResult(' '.join(texts).strip(), lang, audio_s, speech_s, decode_s,
                         float(np.mean(confs)) if confs else None, None, len(pieces), {'vad_s': round(vad_s, 3)})

    # ------------------------------------------------------------------ internals
    def _speech_pieces(self, audio: np.ndarray) -> list[np.ndarray]:
        """Silero VAD: drop silence, then group speech into <= max_chunk_s pieces for the encoder."""
        if audio.size < SAMPLE_RATE // 10:
            return []
        if not self.use_vad:
            spans = [{'start': 0, 'end': audio.size}]
        else:
            from faster_whisper.vad import VadOptions, get_speech_timestamps

            spans = get_speech_timestamps(audio, VadOptions(threshold=self.vad_threshold,
                                                            min_silence_duration_ms=self.vad_min_silence_ms,
                                                            speech_pad_ms=self.vad_pad_ms,
                                                            min_speech_duration_ms=150))
        max_len = int(self.max_chunk_s * SAMPLE_RATE)
        gap = np.zeros(int(0.15 * SAMPLE_RATE), dtype=np.float32)
        pieces: list[np.ndarray] = []
        current: list[np.ndarray] = []
        cur_len = 0
        for span in spans:
            seg = audio[int(span['start']):int(span['end'])]
            while seg.size > max_len:  # a single very long segment: hard split
                if current:
                    pieces.append(np.concatenate(current))
                    current, cur_len = [], 0
                pieces.append(seg[:max_len])
                seg = seg[max_len:]
            if cur_len + seg.size + gap.size > max_len and current:
                pieces.append(np.concatenate(current))
                current, cur_len = [], 0
            if current:
                current.append(gap)
                cur_len += gap.size
            current.append(seg)
            cur_len += seg.size
        if current:
            pieces.append(np.concatenate(current))
        return [p for p in pieces if p.size >= SAMPLE_RATE // 10]

    def transcribe_multi(self, pcm_float32_16k: np.ndarray, languages) -> dict[str, ASRResult]:
        """Decode the same audio in several languages with ONE encoder pass.

        The encoder and CTC head are shared; a language is only a column span of the logits,
        so deciding between e.g. Kannada, Tamil and Telugu costs about the same as one decode.
        """
        langs = [(lang or '').strip().lower().split('-')[0] for lang in languages]
        self.load()
        langs = [lang for lang in dict.fromkeys(langs) if lang in self._spans]
        audio = np.nan_to_num(np.asarray(pcm_float32_16k, dtype=np.float32).reshape(-1))
        if audio.size and np.abs(audio).max() > 1.5:
            audio = audio / 32768.0
        audio_s = audio.size / SAMPLE_RATE
        t0 = time.perf_counter()
        pieces = self._speech_pieces(audio)
        vad_s = time.perf_counter() - t0
        speech_s = sum(p.size for p in pieces) / SAMPLE_RATE
        if speech_s < self.min_speech_s:
            return {lang: ASRResult('', lang, audio_s, speech_s, time.perf_counter() - t0, None, 'no_speech', 0,
                                    {'vad_s': round(vad_s, 3)}) for lang in langs}
        texts: dict[str, list[str]] = {lang: [] for lang in langs}
        confs: dict[str, list[float]] = {lang: [] for lang in langs}
        with self._run_lock:
            for piece in pieces:
                logits = self._logits(piece)
                for lang in langs:
                    text, conf = self._greedy(logits, lang)
                    if text:
                        texts[lang].append(text)
                    if conf is not None:
                        confs[lang].append(conf)
        decode_s = time.perf_counter() - t0
        return {lang: ASRResult(' '.join(texts[lang]).strip(), lang, audio_s, speech_s, decode_s,
                                float(np.mean(confs[lang])) if confs[lang] else None, None, len(pieces),
                                {'vad_s': round(vad_s, 3)}) for lang in langs}

    def _logits(self, audio: np.ndarray) -> np.ndarray:
        """Shared preprocessing + encoder + CTC head: logits [T, vocab] for every language."""
        wav = audio[None, :].astype(np.float32, copy=False)
        feats, feat_lens = self._pre.run(None, {'waveforms': wav, 'waveforms_lens': np.array([wav.shape[1]], dtype=np.int64)})
        encoded, enc_lens = self._enc.run(None, {'features': feats.astype(np.float32, copy=False),
                                                 'features_lens': feat_lens.astype(np.int64, copy=False)})
        logits = self._ctc.run(None, {'encoded': encoded})[0][0]  # [T, 5633]
        n = int(enc_lens[0]) if enc_lens is not None else logits.shape[0]
        return logits[:n]

    def _decode(self, audio: np.ndarray, lang: str) -> tuple[str, float | None]:
        return self._greedy(self._logits(audio), lang)

    def _greedy(self, logits: np.ndarray, lang: str) -> tuple[str, float | None]:
        sub = logits[:, self._columns[lang]]  # language span + blank (last column)
        sub = sub - sub.max(axis=-1, keepdims=True)
        probs = np.exp(sub)
        probs /= probs.sum(axis=-1, keepdims=True)
        best = probs.argmax(axis=-1)
        blank_local = sub.shape[1] - 1
        start, _length = self._spans[lang]
        out, conf = [], []
        prev = -1
        for t, idx in enumerate(best):
            idx = int(idx)
            if idx != prev and idx != blank_local:
                piece = self._vocab[start + idx]
                if piece and piece != '<unk>':
                    out.append(piece)
                    conf.append(float(probs[t, idx]))
            prev = idx
        text = ''.join(out).replace('▁', ' ')
        return ' '.join(text.split()), (float(np.mean(conf)) if conf else None)


# ---------------------------------------------------------------------- helpers
def load_audio_file(path: str | os.PathLike) -> np.ndarray:
    """Decode any audio/video file to 16 kHz mono float32 with ffmpeg (must be on PATH)."""
    import subprocess

    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-ac', '1', '-ar', str(SAMPLE_RATE),
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def quantize_encoder(model_dir: Path, out_name: str = INT8_ENCODER) -> Path:
    """Write a dynamic (weight-only) int8 copy of the encoder next to the FP32 one (~1 min, ~6 GB peak RAM)."""
    try:
        from onnxruntime.quantization import QuantType, quantize_dynamic
    except AttributeError as exc:  # onnxruntime 1.24 quantization needs onnx >= 1.16 (TensorProto.INT4)
        raise SystemExit('onnxruntime.quantization needs onnx >= 1.16; run this with .venv-quant (onnx 1.17)') from exc

    target = model_dir / out_name
    tmp = target.with_name(target.stem + '.tmp.onnx')
    quantize_dynamic(str(model_dir / FP32_ENCODER), str(tmp), weight_type=QuantType.QInt8,
                     op_types_to_quantize=['MatMul'], per_channel=False, reduce_range=False,
                     extra_options={'MatMulConstBOnly': True})
    os.replace(tmp, target)  # never leave a half-written encoder under the real name
    return target


def _main() -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(description='Transcribe one file with IndicConformer-600M (CPU).')
    parser.add_argument('audio', nargs='?', help='audio/video file (decoded with ffmpeg)')
    parser.add_argument('--lang', default='hi', help='hi | kn | ta | te (explicit; no auto-detect)')
    parser.add_argument('--threads', type=int, default=8)
    parser.add_argument('--model-dir', default=None)
    parser.add_argument('--encoder', default=None, help='encoder file (default: int8 if present, else FP32)')
    parser.add_argument('--no-vad', action='store_true')
    parser.add_argument('--repeat', type=int, default=1, help='run N times and report latency')
    parser.add_argument('--quiet', action='store_true', help='do not print the transcript (timings only)')
    parser.add_argument('--quantize', action='store_true', help='write encoder-model.int8.onnx and exit')
    args = parser.parse_args()
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:  # noqa: BLE001
        pass
    if args.quantize:
        print('wrote', quantize_encoder(Path(args.model_dir) if args.model_dir else DEFAULT_MODEL_DIR))
        return 0
    if not args.audio:
        parser.error('audio file required')
    asr = IndicASR(args.model_dir, args.threads, encoder_file=args.encoder, use_vad=not args.no_vad)
    asr.load()
    pcm = load_audio_file(args.audio)
    times = []
    result = None
    for _ in range(max(1, args.repeat)):
        result = asr.transcribe_detailed(pcm, args.lang)
        times.append(result.decode_s)
    assert result is not None
    info = {'language': result.language, 'audio_s': round(result.audio_s, 2), 'speech_s': round(result.speech_s, 2),
            'load_s': round(asr.load_s or 0, 2), 'latency_s': [round(t, 3) for t in times],
            'confidence': None if result.confidence is None else round(result.confidence, 3),
            'rejected': result.rejected, 'chunks': result.chunks, 'threads': asr.threads, 'encoder': asr.encoder_file}
    print(json.dumps(info))
    if not args.quiet:
        print(result.text)
    return 0


if __name__ == '__main__':
    raise SystemExit(_main())
