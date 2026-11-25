"""Word/character error rate of local ASR on the team's recordings (local only).

The recordings and best-effort transcripts live outside Git. This script prints and
saves only aggregate metrics (no transcripts, no hypotheses), so private speech text
never leaves the PC.

Engines:
  whisper         faster-whisper (CTranslate2), GPU or CPU
  indicconformer  AI4Bharat IndicConformer-600M CTC via onnxruntime CPU (speech_workers/indic_asr.py)

Usage:
  .venv-ai/Scripts/python.exe eval/asr_eval.py --model large-v3 [--device cuda] [--beam 5] [--server-config]
  .venv-ai/Scripts/python.exe eval/asr_eval.py --engine indicconformer --languages hi,kn,ta,te [--threads 8]
  add --dataset fleurs for the public FLEURS subset (eval/fetch_fleurs.py; clean human references),
  --bench-5s to also time 5-second crops, --tag NAME to keep several result files apart.

Metrics (corpus level, normalised text):
  wer / cer                 standard: every hypothesis word counts, including speech the reference omits
  wer_prefix / cer_prefix   reference aligned to the best-matching *prefix* of the hypothesis (free trailing
                            hypothesis words). Use this where the references transcribe only the first utterance
                            of a longer recording (diagnosed for the English set: see REFERENCE_SCOPE).
  hyp_ref_word_ratio        total hypothesis words / total reference words (>> 1 means insertions or
                            untranscribed reference speech)
  hyp_fraction_covered_by_ref  mean share of hypothesis words used by that best prefix alignment (1.0 = the
                            reference spans the whole recognised utterance)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _use_torch_cuda_dlls() -> None:
    """CTranslate2 needs cuBLAS 12 / cuDNN 9; the CUDA build of torch ships them."""
    try:
        import torch  # noqa: F401
        lib = Path(torch.__file__).parent / 'lib'
        if lib.is_dir():
            os.environ['PATH'] = str(lib) + os.pathsep + os.environ.get('PATH', '')
            if hasattr(os, 'add_dll_directory'):
                os.add_dll_directory(str(lib))
    except ImportError:
        pass


AUDIO_ROOT = ROOT / 'Audio Files-20261028T023219Z-1-001' / 'Audio Files'
TRANSCRIPTS = next(ROOT.glob('Audio questions*'), None)
LANGS = {'English': 'en', 'Hindi': 'hi', 'Kannada': 'kn', 'Tamil': 'ta', 'Telugu': 'te'}
FILE_LINE = re.compile(r'^\s*(\d+)\.(ogg|mp4|aac|m4a|wav|mp3)\s*$', re.I)
# Diagnosed 24 Nov 2026 (counts only, no text printed):
#  en  20/20 clips: references are Latin script, correctly paired (no duplicates), but each one transcribes
#      only the first sentence (mean 10.2 words) of a recording that holds 2-4 sentences (Whisper: 37.0 words,
#      Silero VAD: 13.8 s speech of 15.9 s). Whisper's first segment matches the reference (mean WER 0.04);
#      the ~27 extra words are real speech, not hallucination: large-v3 and medium agree on them at 1.7 %
#      cross-WER. Standard WER is therefore meaningless for en; read wer_prefix/cer_prefix.
#  hi  references are complete (hypothesis/reference word ratio 1.0).
#  kn/ta  references are correct-script but partial or paraphrased for several speakers ("best-effort draft"
#      documents: e.g. one Kannada speaker's references hold 0.8 words per speech second against 1.6 recognised);
#      prefix metrics help, but these sets are not verbatim, so the FLEURS run (--dataset fleurs) is the clean
#      accuracy check for kn/ta/te.
REFERENCE_SCOPE = {
    'en': 'first utterance only (reference omits the rest of each recording; read wer_prefix/cer_prefix)',
    'kn': 'best-effort draft; partial/paraphrased for some speakers (not verbatim)',
    'ta': 'best-effort draft; partial/paraphrased for some speakers (not verbatim)',
}
FLEURS_DIR = ROOT / 'work' / 'eval-data' / 'fleurs'
FLEURS_CONFIGS = {'en': 'en_us', 'hi': 'hi_in', 'kn': 'kn_in', 'ta': 'ta_in', 'te': 'te_in'}


def normalize(text: str) -> str:
    """Lowercase, drop punctuation/symbols, keep Indic combining marks, collapse spaces."""
    text = unicodedata.normalize('NFC', text).casefold()
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if cat[0] in ('P', 'S'):
            kept.append(' ')
        elif cat in ('Cf',):  # zero-width joiners vary between writers
            continue
        else:
            kept.append(ch)
    return ' '.join(''.join(kept).split())


def load_references() -> list[dict]:
    import docx  # python-docx

    items = []
    if not TRANSCRIPTS:
        raise SystemExit('Transcript folder not found')
    for path in sorted(TRANSCRIPTS.rglob('*.docx')):
        name = path.name
        if 'English translation' in name:
            continue
        user = name.split(' ')[0]
        lang_name = next((lang for lang in LANGS if f' {lang} ' in name), None)
        if not lang_name:
            continue
        paras = [p.text.strip() for p in docx.Document(path).paragraphs if p.text.strip()]
        for i, para in enumerate(paras):
            match = FILE_LINE.match(para)
            if match and i + 1 < len(paras) and not FILE_LINE.match(paras[i + 1]):
                audio = AUDIO_ROOT / user / lang_name / f'{match.group(1)}.{match.group(2).lower()}'
                if audio.exists():
                    items.append({'user': user, 'language': LANGS[lang_name], 'audio': audio, 'reference': paras[i + 1]})
    return items


def load_fleurs(root: Path) -> list[dict]:
    """Public FLEURS test clips fetched by eval/fetch_fleurs.py (human references, CC-BY-4.0)."""
    items = []
    for lang, cfg in FLEURS_CONFIGS.items():
        manifest = root / cfg / 'manifest.jsonl'
        if not manifest.is_file():
            continue
        for line in manifest.read_text(encoding='utf-8').splitlines():
            if line.strip():
                row = json.loads(line)
                items.append({'user': 'fleurs', 'language': lang, 'audio': root / cfg / row['file'], 'reference': row['reference']})
    if not items:
        raise SystemExit(f'No FLEURS manifests under {root}; run eval/fetch_fleurs.py first')
    return items


def decode(path: Path):
    import numpy as np

    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def _levenshtein_rows(ref: list, hyp: list) -> list[int]:
    """Last DP row: distance(ref, hyp[:j]) for every j (free trailing hypothesis tokens)."""
    prev = list(range(len(hyp) + 1))
    for i in range(1, len(ref) + 1):
        cur = [i] + [0] * len(hyp)
        r = ref[i - 1]
        for j in range(1, len(hyp) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != hyp[j - 1]))
        prev = cur
    return prev


def prefix_errors(ref: str, hyp: str) -> tuple[int, int, float]:
    """(word errors, char errors, covered fraction of hyp words) of ref against the best-matching hypothesis prefix."""
    hyp_w = hyp.split()
    row = _levenshtein_rows(ref.split(), hyp_w)
    w = min(row)
    c = min(_levenshtein_rows(list(ref), list(hyp)))
    return w, c, (row.index(w) / len(hyp_w)) if hyp_w else 1.0


def p95(sorted_values: list[float]) -> float:
    """Nearest-rank 95th percentile of an ascending list."""
    return sorted_values[max(0, math.ceil(0.95 * len(sorted_values)) - 1)]


def gpu_mem_used_mib() -> int | None:
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
                             capture_output=True, text=True, timeout=10).stdout
        return int(out.strip().splitlines()[0])
    except Exception:  # noqa: BLE001
        return None


def rss_mib() -> dict:
    try:
        import psutil

        mi = psutil.Process().memory_info()
        out = {'rss_mib': round(mi.rss / 2**20)}
        if hasattr(mi, 'peak_wset'):
            out['peak_mib'] = round(mi.peak_wset / 2**20)
        return out
    except Exception:  # noqa: BLE001
        return {}


class WhisperEngine:
    def __init__(self, args) -> None:
        _use_torch_cuda_dlls()
        from faster_whisper import WhisperModel

        self.args = args
        self.model = WhisperModel(args.model, device=args.device, compute_type=args.compute, cpu_threads=args.threads)
        self.vad_params = None
        self.prompts: dict[str, str] = {}
        if args.server_config:
            # Mirror ai_server/asr.py FasterWhisperEngine._run (read-only import, falls back to no prompts).
            args.vad_min_silence_ms = args.vad_min_silence_ms or 500
            args.no_speech_threshold = 0.6 if args.no_speech_threshold is None else args.no_speech_threshold
            args.initial_prompt = True
        if args.initial_prompt:
            try:
                sys.path.insert(0, str(ROOT))
                from ai_server.asr import INITIAL_PROMPTS
                self.prompts = dict(INITIAL_PROMPTS)
            except Exception:  # noqa: BLE001
                self.prompts = {}
        if args.vad_min_silence_ms or args.vad_threshold or args.vad_pad_ms:
            self.vad_params = {k: v for k, v in {'min_silence_duration_ms': args.vad_min_silence_ms,
                                                 'threshold': args.vad_threshold, 'speech_pad_ms': args.vad_pad_ms}.items() if v}

    def describe(self) -> dict:
        a = self.args
        return {'engine': 'whisper', 'model': a.model, 'device': a.device, 'compute_type': a.compute, 'beam_size': a.beam,
                'vad_filter': not a.no_vad, 'vad_parameters': self.vad_params,
                'no_speech_threshold': a.no_speech_threshold, 'hallucination_silence_threshold': a.hallucination_silence,
                'server_config': bool(a.server_config), 'initial_prompt_languages': sorted(self.prompts)}

    def transcribe(self, audio, lang: str) -> str:
        a = self.args
        kw = dict(language=lang, beam_size=a.beam, vad_filter=not a.no_vad, condition_on_previous_text=False)
        if self.vad_params and not a.no_vad:
            kw['vad_parameters'] = self.vad_params
        if a.no_speech_threshold is not None:
            kw['no_speech_threshold'] = a.no_speech_threshold
        if a.hallucination_silence is not None:
            kw['hallucination_silence_threshold'] = a.hallucination_silence
            kw['word_timestamps'] = True
        if self.prompts.get(lang):
            kw['initial_prompt'] = self.prompts[lang]
        if a.server_config:
            kw['temperature'] = [0.0, 0.2, 0.4]
        segments, _info = self.model.transcribe(audio, **kw)
        texts = []
        for seg in segments:
            if a.server_config and seg.no_speech_prob > 0.7 and seg.avg_logprob < -1.0:
                continue
            texts.append(seg.text.strip())
        return ' '.join(texts)


class IndicEngine:
    def __init__(self, args) -> None:
        sys.path.insert(0, str(ROOT))
        from speech_workers.indic_asr import IndicASR

        self.args = args
        self.asr = IndicASR(threads=args.threads or 8, encoder_file=args.encoder, use_vad=not args.no_vad).load()
        self.rejected = 0

    def describe(self) -> dict:
        return {'engine': 'indicconformer', 'model': 'indicconformer-600m-onnx (CTC, greedy)', 'device': 'cpu',
                'encoder_file': self.asr.encoder_file, 'threads': self.asr.threads, 'vad_filter': self.asr.use_vad,
                'vad': {'threshold': self.asr.vad_threshold, 'min_silence_ms': self.asr.vad_min_silence_ms,
                        'pad_ms': self.asr.vad_pad_ms, 'min_speech_s': self.asr.min_speech_s}}

    def transcribe(self, audio, lang: str) -> str:
        res = self.asr.transcribe_detailed(audio, lang)
        if res.rejected:
            self.rejected += 1
        return res.text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', choices=['whisper', 'indicconformer'], default='whisper')
    parser.add_argument('--model', default='large-v3')
    parser.add_argument('--device', default='cuda')
    parser.add_argument('--compute', default='int8_float16')
    parser.add_argument('--beam', type=int, default=5)
    parser.add_argument('--threads', type=int, default=0, help='CPU threads (IndicConformer default 8; whisper 0 = auto)')
    parser.add_argument('--encoder', default=None, help='IndicConformer encoder file (default: int8 if present, else encoder-model.onnx)')
    parser.add_argument('--no-vad', action='store_true')
    parser.add_argument('--vad-min-silence-ms', type=int, default=0, help='whisper VAD min_silence_duration_ms (0 = default 2000)')
    parser.add_argument('--vad-threshold', type=float, default=0.0)
    parser.add_argument('--vad-pad-ms', type=int, default=0)
    parser.add_argument('--no-speech-threshold', type=float, default=None)
    parser.add_argument('--hallucination-silence', type=float, default=None, help='whisper hallucination_silence_threshold (s)')
    parser.add_argument('--initial-prompt', action='store_true', help='whisper: native-script prompts from ai_server/asr.py')
    parser.add_argument('--server-config', action='store_true',
                        help='whisper: the exact decoding settings of ai_server/asr.py (prompts, VAD 500 ms, temperatures, segment filter)')
    parser.add_argument('--dataset', choices=['team', 'fleurs'], default='team',
                        help='team = private recordings (aggregates only); fleurs = public FLEURS test subset')
    parser.add_argument('--fleurs-dir', default=str(FLEURS_DIR))
    parser.add_argument('--languages', default='', help='comma list, e.g. hi,kn,ta,te (default all)')
    parser.add_argument('--limit', type=int, default=0, help='max clips per language (0 = all)')
    parser.add_argument('--bench-5s', action='store_true', help='also time the first 5 s of every clip')
    parser.add_argument('--tag', default='', help='suffix for the result file name')
    parser.add_argument('--resume', action='store_true', help='keep languages already in the result file, run the rest')
    parser.add_argument('--out', default=str(ROOT / 'eval' / 'results'))
    args = parser.parse_args()

    import jiwer
    import numpy as np

    items = load_fleurs(Path(args.fleurs_dir)) if args.dataset == 'fleurs' else load_references()
    scope = REFERENCE_SCOPE if args.dataset == 'team' else {}
    if args.engine == 'indicconformer' and not args.languages:
        args.languages = 'hi,kn,ta,te'  # no English span in IndicConformer
    if args.languages:
        wanted = {x.strip() for x in args.languages.split(',') if x.strip()}
        items = [it for it in items if it['language'] in wanted]
    if args.limit:
        seen: dict[str, int] = {}
        items = [it for it in items if seen.setdefault(it['language'], 0) < args.limit and not seen.__setitem__(it['language'], seen[it['language']] + 1)]
    print(f'{len(items)} reference clips:', {lang: sum(1 for it in items if it['language'] == lang) for lang in LANGS.values()}, flush=True)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"asr_{args.model.replace('/', '_')}_{args.device}" if args.engine == 'whisper' else 'asr_indicconformer-600m_cpu'
    if args.dataset == 'fleurs':
        name += '_fleurs'
    if args.tag:
        name += f'_{args.tag}'
    target = out / f'{name}.json'
    done_rows: dict[str, dict] = {}
    if args.resume and target.is_file():
        try:
            done_rows = json.loads(target.read_text(encoding='utf-8')).get('languages', {})
        except (OSError, ValueError):
            done_rows = {}
        items = [it for it in items if it['language'] not in done_rows]
        print('resume: keeping finished languages', sorted(done_rows), flush=True)
    order = list(LANGS.values())
    items.sort(key=lambda it: order.index(it['language']))  # one language at a time -> saved after each

    vram_before = gpu_mem_used_mib()
    mem_before = rss_mib()
    t0 = time.time()
    engine = IndicEngine(args) if args.engine == 'indicconformer' else WhisperEngine(args)
    load_s = time.time() - t0
    mem_loaded = rss_mib()
    vram_loaded = gpu_mem_used_mib()

    # Warm-up (not timed, not scored): first call allocates kernels / arenas.
    if items:
        engine.transcribe(decode(items[0]['audio'])[: 16000 * 3], items[0]['language'])
    if hasattr(engine, 'rejected'):
        engine.rejected = 0  # count VAD rejections of scored clips only
    note = ('References are best-effort team transcripts (machine-assisted, uncertain); treat as approximate.'
            if args.dataset == 'team' else
            'Public FLEURS test subset (read speech, human references, CC-BY-4.0); general ASR accuracy, not health questions.')

    def aggregate(b: dict, lang: str) -> dict:
        secs = sorted(b['secs'])
        row = {
            'clips': len(b['refs']),
            'wer': round(jiwer.wer(b['refs'], b['hyps']), 4),
            'cer': round(jiwer.cer(b['refs'], b['hyps']), 4),
            'wer_prefix': round(sum(b['pw']) / max(sum(b['rw']), 1), 4),
            'cer_prefix': round(sum(b['pc']) / max(sum(b['rc']), 1), 4),
            'hyp_ref_word_ratio': round(sum(b['hw']) / max(sum(b['rw']), 1), 2),
            'ref_words_mean': round(statistics.mean(b['rw']), 1),
            'hyp_words_mean': round(statistics.mean(b['hw']), 1),
            'hyp_fraction_covered_by_ref': round(statistics.mean(b['cover']), 2),
            'empty_hypotheses': b['empty'],
            'mean_latency_s': round(statistics.mean(b['secs']), 3),
            'p95_latency_s': round(p95(secs), 3),
            'mean_audio_s': round(statistics.mean(b['audio_s']), 2),
            'rtf': round(sum(b['secs']) / max(sum(b['audio_s']), 1e-6), 3),
        }
        if b['b5']:
            b5 = sorted(b['b5'])
            row['latency_5s_clip_mean_s'] = round(statistics.mean(b5), 3)
            row['latency_5s_clip_p95_s'] = round(p95(b5), 3)
        if b.get('rejected') is not None:
            row['vad_rejected_clips'] = b['rejected']
        if lang in scope:
            row['reference_scope'] = scope[lang]
        return row

    def save(complete: bool) -> dict:
        summary = {**engine.describe(), 'dataset': args.dataset, 'model_load_s': round(load_s, 2), 'note': note,
                   'reference_scope': scope, 'complete': complete,
                   'memory': {'process_before_load': mem_before, 'process_after_load': mem_loaded,
                              'process_after_eval': rss_mib(), 'gpu_used_mib_before_load': vram_before,
                              'gpu_used_mib_after_load': vram_loaded, 'gpu_used_mib_after_eval': gpu_mem_used_mib(),
                              'gpu_note': 'nvidia-smi total for the whole GPU (other processes included)'},
                   'languages': dict(done_rows)}
        if args.engine == 'indicconformer':
            summary['vad_rejected_clips'] = sum(r.get('vad_rejected_clips', 0) for r in summary['languages'].values())
        target.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        return summary

    per_lang: dict[str, dict] = {}
    for idx, it in enumerate(items):
        audio = decode(it['audio'])
        start = time.perf_counter()
        hyp = engine.transcribe(audio, it['language'])
        elapsed = time.perf_counter() - start
        ref_n, hyp_n = normalize(it['reference']), normalize(hyp)
        pw, pc, cover = prefix_errors(ref_n, hyp_n)
        bucket = per_lang.setdefault(it['language'], {'refs': [], 'hyps': [], 'secs': [], 'audio_s': [], 'pw': [], 'pc': [],
                                                      'rw': [], 'rc': [], 'hw': [], 'empty': 0, 'b5': [], 'cover': []})
        bucket['cover'].append(cover)
        bucket['refs'].append(ref_n or '∅')
        bucket['hyps'].append(hyp_n or '∅')
        bucket['secs'].append(elapsed)
        bucket['audio_s'].append(len(audio) / 16000)
        bucket['pw'].append(pw)
        bucket['pc'].append(pc)
        bucket['rw'].append(len(ref_n.split()))
        bucket['rc'].append(len(ref_n))
        bucket['hw'].append(len(hyp_n.split()))
        bucket['empty'] += 0 if hyp_n else 1
        if args.bench_5s and len(audio) >= 16000 * 5:
            crop = audio[: 16000 * 5]
            saved = getattr(engine, 'rejected', None)
            s5 = time.perf_counter()
            engine.transcribe(crop, it['language'])
            bucket['b5'].append(time.perf_counter() - s5)
            if saved is not None:
                engine.rejected = saved
        hyp = hyp_n = None  # never kept beyond scoring
        last_of_lang = idx + 1 == len(items) or items[idx + 1]['language'] != it['language']
        if last_of_lang:
            if hasattr(engine, 'rejected'):
                bucket['rejected'] = engine.rejected
                engine.rejected = 0
            done_rows[it['language']] = aggregate(bucket, it['language'])
            per_lang.pop(it['language'])  # drop the language's normalised texts as soon as it is scored
            save(complete=idx + 1 == len(items))
            print('scored', it['language'], json.dumps(done_rows[it['language']], ensure_ascii=False), flush=True)
    summary = save(complete=True)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print('saved', target)


if __name__ == '__main__':
    sys.exit(main())
