"""Fetch one permission-screened PDF by ID, checking its recorded checksum.

This is an offline operator tool, never an API route or knowledge admission step.
Original bytes stay under the ignored data/raw directory. Metadata is printed for
the maintainer to review before adding it to the acquisition ledger.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('artifact_id')
args = parser.parse_args()
policies = json.loads((ROOT/'docs/sources/permissions.json').read_text(encoding='utf-8'))['policies']
matches = [(p, a) for p in policies for a in p['selected_artifacts'] if a['id'] == args.artifact_id]
if len(matches) != 1:
    raise SystemExit('Select exactly one artifact from the permission ledger.')
policy, artifact = matches[0]
if artifact['text_reuse_decision'] != 'permitted_with_attribution':
    raise SystemExit('This artifact has no recorded text reuse permission.')
url = artifact['url']
parts = urlsplit(url)
if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password:
    raise SystemExit('Expected an HTTPS public source URL.')
maximum = 10 * 1024 * 1024
with urlopen(Request(url, headers={'User-Agent': 'SehatSaathi source acquisition'}), timeout=30) as response:
    final = urlsplit(response.url)
    if final.scheme != 'https' or final.hostname != parts.hostname:
        raise SystemExit('Source redirected to another origin; inspect its rights before proceeding.')
    data = response.read(maximum + 1)
    mime = response.headers.get('Content-Type', '')
    final_url = response.url
if len(data) > maximum or not data.startswith(b'%PDF-'):
    raise SystemExit('Source is oversized or is not a PDF.')
digest = sha256(data).hexdigest()
if digest != artifact['sha256']:
    raise SystemExit('Source bytes changed. Repeat permission and source review; nothing was stored.')
destination = ROOT/'data/raw/sources'/f'{digest}.pdf'
destination.parent.mkdir(parents=True, exist_ok=True)
if destination.exists():
    if sha256(destination.read_bytes()).hexdigest() != digest:
        raise SystemExit('Stored artifact differs; preserve and investigate it before proceeding.')
else:
    with destination.open('xb') as output:
        output.write(data)
print(json.dumps({'id': artifact['id'], 'source_url': url, 'final_url': final_url,
                  'retrieved_at': datetime.now(timezone.utc).isoformat(), 'bytes': len(data),
                  'sha256': digest, 'content_type': mime, 'access_method': 'HTTPS GET, Python urllib, certificate validation enabled',
                  'local_path': destination.relative_to(ROOT).as_posix(), 'permission_evidence_id': policy['id'],
                  'source_currentness': 'unresolved', 'admission_status': 'not_admitted'}, indent=2))
