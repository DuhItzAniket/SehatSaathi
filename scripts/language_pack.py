"""Prepare or validate a language pack without registering or enabling it."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.languages import PACKS, validate_pack

parser = argparse.ArgumentParser(description=__doc__)
commands = parser.add_subparsers(dest='command', required=True)
scaffold = commands.add_parser('scaffold')
scaffold.add_argument('--id', required=True)
scaffold.add_argument('--label', required=True)
scaffold.add_argument('--html-lang', required=True)
scaffold.add_argument('--direction', choices=('ltr', 'rtl'), default='ltr')
scaffold.add_argument('--output', type=Path, required=True)
check = commands.add_parser('validate')
check.add_argument('file', type=Path)
args = parser.parse_args()
if args.command == 'scaffold':
    if args.id in PACKS or not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', args.id):
        raise SystemExit('Use a new valid product-locale ID.')
    destination = args.output.resolve()
    if destination.is_relative_to((ROOT/'data/locales').resolve()):
        raise SystemExit('Scaffold outside the enabled catalogue directory first.')
    pack = deepcopy(PACKS['en'])
    pack.update(id=args.id, label=args.label, html_lang=args.html_lang, direction=args.direction, ui_review='draft')
    pack['ui'] = {key: '' for key in pack['ui']}
    pack['answers'] = {key: '' for key in pack['answers']}
    pack['speech'] = {'asr': {'configured_for_preflight': False, 'language_hint': None, 'evaluation': 'not_measured'},
                      'playback': {'mode': 'disabled', 'language': None, 'answers': {}, 'review': 'missing'}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8') as output:
        json.dump(pack, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print('Created an untranslated draft. No language or speech feature was enabled.')
else:
    try:
        validate_pack(json.loads(args.file.read_text(encoding='utf-8')), PACKS['en'])
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        raise SystemExit('Pack is incomplete or malformed. Check metadata, required keys, text and speech configuration.') from None
    print('Pack structure is valid. This is not language review or registration.')
