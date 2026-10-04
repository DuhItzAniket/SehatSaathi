"""Isolated optional Python process. Input/output are pipes; diagnostics stay private."""
import io
import json
import logging
import os
from pathlib import Path
import sys
import wave


def deny_network(event, _args):
    if event in {'socket.connect', 'socket.getaddrinfo', 'socket.bind'}:
        raise RuntimeError('network_disabled')


def main():
    sys.addaudithook(deny_network)
    logging.disable(logging.CRITICAL)
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    from importlib.metadata import version
    if version('faster-whisper') != '1.2.1':
        raise ValueError('worker_version_mismatch')
    import numpy as np
    from faster_whisper import WhisperModel
    directory = Path(sys.argv[1])
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError('model_unavailable')
    # All artifacts, including the tokenizer, must be local; no model-name fallback.
    model = WhisperModel(str(directory), device='cpu', compute_type='int8',
                         cpu_threads=2, num_workers=1, local_files_only=True)
    if sys.argv[2:] == ['--check']:
        sys.stdout.buffer.write(b'ready\n')
        return
    audio = sys.stdin.buffer.read(4194305)
    if len(audio) > 4194304:
        raise ValueError('audio_too_large')
    with wave.open(io.BytesIO(audio), 'rb') as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2 or source.getframerate() != 16000:
            raise ValueError('audio_not_normalized')
        frames = source.readframes(480001)
    if not 1600 <= len(frames) <= 960000:
        raise ValueError('audio_duration')
    samples = np.frombuffer(frames, dtype='<i2').astype(np.float32) / 32768.0
    segments, _ = model.transcribe(samples, language='en', task='transcribe', beam_size=1,
                                  temperature=0, condition_on_previous_text=False,
                                  vad_filter=True, max_new_tokens=128)
    pieces = []
    for segment in segments:
        pieces.append(segment.text.strip())
        if sum(map(len, pieces)) + len(pieces) > 2000:
            raise ValueError('transcript_too_long')
    text = ' '.join(pieces).strip()
    if not text:
        raise ValueError('no_speech')
    sys.stdout.buffer.write(json.dumps({'text': text, 'language': 'en'}, ensure_ascii=False).encode('utf-8'))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        # Never echo provider diagnostics, file paths, audio or recognized words.
        sys.exit(2)
