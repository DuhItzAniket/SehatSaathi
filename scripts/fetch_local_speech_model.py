"""Explicit operator download; runtime never calls this script."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.local_transcriber import MANIFEST, verify_model


def main():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    target = ROOT / 'data/models/whisper-tiny'
    target.mkdir(parents=True, exist_ok=True)
    for item in manifest['files']:
        path = target / item['name']
        if path.exists():
            if path.is_symlink() or path.stat().st_size != item['bytes'] or sha256(path.read_bytes()).hexdigest() != item['sha256']:
                raise SystemExit('Existing artifact differs. Inspect it before retrying; nothing was overwritten.')
            continue
        url = f"https://huggingface.co/{manifest['repository']}/resolve/{manifest['revision']}/{item['name']}"
        with urlopen(url, timeout=60) as response:
            data = response.read(item['bytes'] + 1)
        if len(data) != item['bytes'] or sha256(data).hexdigest() != item['sha256']:
            raise SystemExit('Downloaded artifact failed verification.')
        with path.open('xb') as handle:
            handle.write(data)
    verify_model(target)
    print('Pinned local speech model verified. Transcription remains disabled until explicitly configured.')


if __name__ == '__main__':
    main()
