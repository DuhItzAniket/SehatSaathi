"""Check an already-running packaged server using public synthetic requests."""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse
parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:8787')
args=parser.parse_args()
if urlparse(args.url).hostname not in ('127.0.0.1','localhost'):raise SystemExit('Smoke tests are limited to localhost.')
def get(path):
    return urllib.request.urlopen(args.url+path,timeout=3)
for attempt in range(20):
    try:
        with get('/api/health') as response:assert json.load(response)=={'status':'ok'}
        break
    except (OSError,AssertionError):
        if attempt==19:raise SystemExit('Server did not become healthy.')
        time.sleep(.5)
with get('/') as response:
    assert response.status==200 and 'text/html' in response.headers['content-type']
    assert "script-src 'self'" in response.headers['content-security-policy']
    html=response.read().decode()
    assets=re.findall(r'(?:src|href)="(/assets/[^"<>]+)"',html)
assert assets,'Built entry assets were not found.'
for path in assets:
    with get(path) as response:assert response.status==200 and 'immutable' in response.headers['cache-control']
with get('/api/capabilities') as response:
    capabilities=json.load(response)
    assert capabilities['text_enabled'] and not capabilities['clinical_rules_enabled'] and not capabilities['transcription_enabled']
for path in ('/api/missing','/.env'):
    try:get(path);raise AssertionError('Unexpected public route')
    except urllib.error.HTTPError as error:assert error.code==404
print('Packaged server smoke checks passed.')
