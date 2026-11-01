"""Compare a running loopback demo's advertised coverage with current admissions."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.capabilities import get_capabilities


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8787')
    args = parser.parse_args()
    url = urlparse(args.url)
    if (url.scheme != 'http' or url.hostname not in {'localhost', '127.0.0.1'}
            or url.username or url.password or url.path not in {'', '/'} or url.query or url.fragment):
        parser.error('Use a loopback HTTP origin only.')
    with httpx.Client(base_url=args.url, timeout=5, trust_env=False, follow_redirects=False) as client:
        response = client.get('/api/capabilities')
        response.raise_for_status()
        actual = response.json()
    expected = get_capabilities().model_dump(mode='json')
    for key in ('profile', 'languages', 'coverage', 'generation_enabled', 'clinical_rules_enabled', 'kb_version'):
        if actual[key] != expected[key]:
            raise SystemExit(f'Running server differs from current admitted source: {key}. Restart and review.')
    if actual['transcription_enabled'] and (actual['transcription_mode'] != 'local'
            or actual['transcription_languages'] != ['en']):
        raise SystemExit('This release rehearsal expects local English speech or speech disabled.')
    deadlines = {}
    for name, path in (
        ('care', 'data/demo-care/answers.json'),
        ('jsy', 'data/schemes/jsy-up-public-review-v1.json'),
        ('emergency_navigation', 'data/rules/emergency-navigation-review-v1.json'),
    ):
        packet = json.loads((ROOT / path).read_text(encoding='utf-8'))
        deadlines[name] = packet.get('refresh_by')
    print(json.dumps({
        'checked_on': datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat(),
        'admitted_coverage_matches': True,
        'text_languages': [language['id'] for language in actual['languages']],
        'transcription_mode': actual['transcription_mode'],
        'transcription_languages': actual['transcription_languages'],
        'coverage': actual['coverage'],
        'generation_enabled': actual['generation_enabled'],
        'clinical_rules_enabled': actual['clinical_rules_enabled'],
        'refresh_by': deadlines,
        'scope': 'Running laptop configuration, not a clinical, speech-accuracy or real-device evaluation',
    }, indent=2))


if __name__ == '__main__':
    main()
