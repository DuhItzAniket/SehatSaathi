"""Export the deterministic disabled-provider API contract; no server required."""
import json
import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    schema = create_app(SpeechRuntime()).openapi()
    path=ROOT/'docs/openapi.json'
    if args.check:
        if json.loads(path.read_text(encoding='utf-8'))!=schema:raise SystemExit('OpenAPI drift: regenerate the contract.')
        print('OpenAPI matches the backend.')
    else:
        path.write_text(json.dumps(schema,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
