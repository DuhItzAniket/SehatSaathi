"""Export the deterministic disabled-provider API contract; no server required."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime

if __name__ == '__main__':
    schema = create_app(SpeechRuntime()).openapi()
    (ROOT/'docs/openapi.json').write_text(json.dumps(schema,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
