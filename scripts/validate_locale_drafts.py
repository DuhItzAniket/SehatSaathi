"""Check inactive translation drafts and their baseline bindings, not language quality."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.languages import PACKS, validate_pack


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def validate_draft(pack: dict, baseline: dict, record: dict) -> None:
    if (record['authorship'] != 'ai_draft' or record['review'] != 'pending'
            or record['id'] != pack['id'] or pack['id'] in PACKS or pack['ui_review'] != 'draft'):
        raise ValueError('invalid_inactive_draft_status')
    if record['baseline_digest'] != digest(baseline) or record['draft_digest'] != digest(pack):
        raise ValueError('locale_draft_binding_changed')
    validate_pack(pack, baseline)
    if pack['speech'] != {
        'asr': {'configured_for_preflight': False, 'language_hint': None, 'evaluation': 'not_measured'},
        'playback': {'mode': 'disabled', 'language': None, 'answers': {}, 'review': 'missing'},
    }:
        raise ValueError('draft_speech_must_be_disabled')
    for catalogue in ('ui', 'answers'):
        for key, original in baseline[catalogue].items():
            translated = pack[catalogue][key]
            if Counter(re.findall(r'[0-9]+(?:,[0-9]+)*', original)) != Counter(re.findall(r'[0-9]+(?:,[0-9]+)*', translated)):
                raise ValueError(f'locale_numeric_literal_changed:{catalogue}.{key}')
            for token in ('JSY', 'PHC', 'CHC', 'FRU', 'Groq', 'myScheme', 'SehatSaathi'):
                if original.count(token) != translated.count(token):
                    raise ValueError(f'locale_named_token_changed:{catalogue}.{key}')


def main() -> None:
    folder = ROOT / 'data/locale-drafts'
    records = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    ids = [record['id'] for record in records]
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', tag) for tag in ids):
        raise ValueError('invalid_draft_manifest_ids')
    if {path.stem for path in folder.glob('*.json') if path.name != 'manifest.json'} != set(ids):
        raise ValueError('untracked_locale_draft')
    baseline = json.loads((ROOT / 'data/locales/en.json').read_text(encoding='utf-8'))
    for record in records:
        pack = json.loads((folder / f'{record["id"]}.json').read_text(encoding='utf-8'))
        validate_draft(pack, baseline, record)
    print(f'Checked {len(records)} inactive locale draft(s), exact baseline bindings and literal tokens. Language meaning and speech remain unverified.')


if __name__ == '__main__':
    main()
