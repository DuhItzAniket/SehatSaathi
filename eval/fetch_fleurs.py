"""Fetch a small public ASR benchmark subset from Google FLEURS (test split).

FLEURS (dataset ``google/fleurs`` on Hugging Face, CC-BY-4.0, not gated) has read
speech with human transcripts. Each language's test audio is one large
``audio/test.tar.gz`` (hundreds of MB), so this script streams the archive and stops
as soon as it has one recording for each of the first ``--n`` distinct sentence ids.
Nothing is extracted with ``extractall``: each member is checked against the
language's ``test.tsv`` and written under a sanitised name.

Output (keep it under work/, which is gitignored):
  <out>/<cfg>/<file>.wav
  <out>/<cfg>/manifest.jsonl   one JSON object per clip:
      {"file", "reference", "raw", "language", "sentence_id", "gender",
       "num_samples", "sample_rate", "duration_s", "config", "dataset", "license"}
      reference = FLEURS normalised transcription, raw = raw_transcription
  <out>/fetch_summary.json     bytes downloaded, counts and durations per language

These are public benchmark recordings, not SehatSaathi users and not health
questions; they measure general ASR accuracy only.

Usage:
  python -I eval/fetch_fleurs.py [--n 40] [--out work/eval-data/fleurs]
                                 [--configs en_us hi_in kn_in ta_in te_in] [--max-mb 250]
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tarfile
import struct
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://huggingface.co/datasets/google/fleurs/resolve/main/data/{cfg}/{name}'
CONFIG_LANG = {'en_us': 'en', 'hi_in': 'hi', 'kn_in': 'kn', 'ta_in': 'ta', 'te_in': 'te'}
SAFE_WAV = re.compile(r'^[0-9]{1,40}\.wav$')
USER_AGENT = 'asr-eval-fetch/1.0 (python-requests)'


class CountingReader(io.RawIOBase):
    """Wraps the HTTP body so we know how many compressed bytes were pulled."""

    def __init__(self, raw) -> None:
        self.raw = raw
        self.bytes_read = 0

    def readable(self) -> bool:
        return True

    def read(self, size: int = -1) -> bytes:
        data = self.raw.read(size if size is not None and size >= 0 else None)
        self.bytes_read += len(data)
        return data

    def readinto(self, buffer) -> int:
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)


def fetch_tsv(cfg: str) -> tuple[dict[str, dict], int]:
    url = BASE_URL.format(cfg=cfg, name='test.tsv')
    resp = requests.get(url, timeout=120, headers={'User-Agent': USER_AGENT})
    resp.raise_for_status()
    text = resp.content.decode('utf-8')
    rows: dict[str, dict] = {}
    for line in text.splitlines():
        parts = line.split('\t')
        if len(parts) < 7:
            continue
        sid, file_name, raw, norm, _chars, num_samples, gender = parts[:7]
        file_name = file_name.strip()
        if not SAFE_WAV.match(file_name):
            continue
        rows[file_name] = {
            'sentence_id': int(sid),
            'raw': raw.strip(),
            'reference': norm.strip(),
            'num_samples': int(num_samples),
            'gender': gender.strip().upper(),
        }
    return rows, len(resp.content)


WAV_FORMATS = {1: 'pcm', 3: 'float', 0xFFFE: 'extensible'}


def wav_info(data: bytes) -> tuple[int, int, int, int, str]:
    """Parse RIFF/WAVE chunks directly (FLEURS ships IEEE-float WAV, which the
    stdlib ``wave`` module in Python 3.11 rejects). Returns frames, rate, channels,
    bits per sample and format name."""
    if len(data) < 12 or data[:4] != b'RIFF' or data[8:12] != b'WAVE':
        raise ValueError('not a RIFF/WAVE file')
    pos, fmt, data_size = 12, None, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack('<I', data[pos + 4:pos + 8])[0]
        body = pos + 8
        if cid == b'fmt ' and size >= 16:
            fmt = struct.unpack('<HHIIHH', data[body:body + 16])
        elif cid == b'data':
            data_size = min(size, len(data) - body)
            break
        pos = body + size + (size & 1)
    if fmt is None or data_size is None:
        raise ValueError('missing fmt or data chunk')
    tag, channels, rate, _byte_rate, block_align, bits = fmt
    if not block_align or not rate:
        raise ValueError('invalid fmt chunk')
    return data_size // block_align, rate, channels, bits, WAV_FORMATS.get(tag, f'tag{tag}')


def fetch_config(cfg: str, n: int, out_root: Path, max_bytes: int) -> dict:
    lang = CONFIG_LANG[cfg]
    out_dir = out_root / cfg
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob('*.wav'):
        old.unlink()

    rows, tsv_bytes = fetch_tsv(cfg)
    distinct_total = len({r['sentence_id'] for r in rows.values()})
    print(f'[{cfg}] test.tsv: {len(rows)} recordings, {distinct_total} distinct sentences '
          f'({tsv_bytes / 1e6:.2f} MB)', flush=True)

    url = BASE_URL.format(cfg=cfg, name='audio/test.tar.gz')
    started = time.time()
    seen_ids: set[int] = set()
    records: list[dict] = []
    members_scanned = 0
    stopped_early = False
    hit_cap = False
    total_size = None
    with requests.get(url, stream=True, timeout=120, headers={'User-Agent': USER_AGENT}) as resp:
        resp.raise_for_status()
        total_size = int(resp.headers.get('content-length') or 0) or None
        counter = CountingReader(resp.raw)
        stream = io.BufferedReader(counter, buffer_size=1 << 16)
        with tarfile.open(fileobj=stream, mode='r|gz') as tar:
            for member in tar:
                if not member.isfile():
                    continue
                members_scanned += 1
                if counter.bytes_read > max_bytes:
                    hit_cap = True
                    print(f'[{cfg}] reached --max-mb cap with {len(records)} sentences', flush=True)
                    break
                name = Path(member.name).name
                row = rows.get(name)
                if not row or not SAFE_WAV.match(name) or row['sentence_id'] in seen_ids:
                    continue
                fh = tar.extractfile(member)
                if fh is None:
                    continue
                data = fh.read()
                try:
                    frames, rate, channels, bits, sample_format = wav_info(data)
                except (ValueError, struct.error) as exc:
                    print(f'[{cfg}] skip unreadable {name}: {exc}', flush=True)
                    continue
                (out_dir / name).write_bytes(data)
                seen_ids.add(row['sentence_id'])
                records.append({
                    'file': name,
                    'reference': row['reference'],
                    'raw': row['raw'],
                    'language': lang,
                    'sentence_id': row['sentence_id'],
                    'gender': row['gender'],
                    'num_samples': frames,
                    'tsv_num_samples': row['num_samples'],
                    'sample_rate': rate,
                    'channels': channels,
                    'bits_per_sample': bits,
                    'sample_format': sample_format,
                    'duration_s': round(frames / rate, 3) if rate else None,
                    'config': cfg,
                    'dataset': 'google/fleurs',
                    'split': 'test',
                    'license': 'CC-BY-4.0',
                })
                if len(records) % 10 == 0:
                    print(f'[{cfg}] {len(records)}/{n} sentences, '
                          f'{counter.bytes_read / 1e6:.1f} MB pulled, {time.time() - started:.0f}s',
                          flush=True)
                if len(records) >= n:
                    stopped_early = True
                    break
        bytes_pulled = counter.bytes_read
    elapsed = time.time() - started

    records.sort(key=lambda r: r['sentence_id'])
    with (out_dir / 'manifest.jsonl').open('w', encoding='utf-8', newline='\n') as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')

    durations = [r['duration_s'] for r in records if r['duration_s']]
    mismatched = sum(1 for r in records if r['num_samples'] != r['tsv_num_samples'])
    summary = {
        'config': cfg,
        'language': lang,
        'clips': len(records),
        'distinct_sentences': len(seen_ids),
        'requested_n': n,
        'members_scanned': members_scanned,
        'tar_bytes_downloaded': bytes_pulled,
        'tar_total_bytes': total_size,
        'tsv_bytes': tsv_bytes,
        'stopped_early': stopped_early and (total_size is None or bytes_pulled < total_size),
        'hit_max_mb_cap': hit_cap,
        'download_seconds': round(elapsed, 1),
        'audio_total_s': round(sum(durations), 1),
        'audio_mean_s': round(sum(durations) / len(durations), 2) if durations else 0,
        'audio_min_s': round(min(durations), 2) if durations else 0,
        'audio_max_s': round(max(durations), 2) if durations else 0,
        'gender_counts': {g: sum(1 for r in records if r['gender'] == g)
                          for g in sorted({r['gender'] for r in records})},
        'num_samples_mismatch_vs_tsv': mismatched,
        'sample_rates': sorted({r['sample_rate'] for r in records}),
        'sample_formats': sorted({f"{r['sample_format']}{r['bits_per_sample']}" for r in records}),
    }
    print(f'[{cfg}] done: {len(records)} clips, {summary["audio_total_s"]:.1f}s audio, '
          f'{bytes_pulled / 1e6:.1f} MB of {((total_size or 0) / 1e6):.0f} MB pulled in {elapsed:.0f}s',
          flush=True)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--n', type=int, default=40, help='distinct sentences per language')
    parser.add_argument('--out', type=Path, default=ROOT / 'work' / 'eval-data' / 'fleurs')
    parser.add_argument('--configs', nargs='+', default=list(CONFIG_LANG), choices=list(CONFIG_LANG))
    parser.add_argument('--max-mb', type=float, default=250.0,
                        help='stop streaming a language after this many compressed MB')
    args = parser.parse_args()

    out_root = args.out if args.out.is_absolute() else (Path.cwd() / args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    summaries = []
    for cfg in args.configs:
        try:
            summaries.append(fetch_config(cfg, args.n, out_root, int(args.max_mb * 1e6)))
        except (requests.RequestException, tarfile.TarError, OSError) as exc:
            print(f'[{cfg}] FAILED: {type(exc).__name__}: {exc}', file=sys.stderr, flush=True)
            summaries.append({'config': cfg, 'language': CONFIG_LANG[cfg], 'error': f'{type(exc).__name__}: {exc}'})

    report = {
        'dataset': 'google/fleurs',
        'split': 'test',
        'license': 'CC-BY-4.0',
        'source_url': BASE_URL.format(cfg='<cfg>', name=''),
        'selection': f'first {args.n} distinct sentence ids in archive order, one recording each',
        'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'languages': summaries,
        'total_tar_bytes_downloaded': sum(s.get('tar_bytes_downloaded', 0) for s in summaries),
        'total_clips': sum(s.get('clips', 0) for s in summaries),
        'total_audio_s': round(sum(s.get('audio_total_s', 0) for s in summaries), 1),
    }
    (out_root / 'fetch_summary.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n',
                                                  encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'languages'}, indent=2))
    return 0 if all('error' not in s for s in summaries) else 1


if __name__ == '__main__':
    raise SystemExit(main())
