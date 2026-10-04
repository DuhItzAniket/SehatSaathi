import json
from pathlib import Path
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime


def test_committed_openapi_matches_current_backend():
    saved=json.loads((Path(__file__).resolve().parents[2]/'docs/openapi.json').read_text(encoding='utf-8'))
    assert saved==create_app(SpeechRuntime()).openapi()
    assert 'limitations' in saved['components']['schemas']['AnswerEnvelope']['required']
    assert saved['paths']['/api/turns']['post']['responses']['422']['content']['application/json']['schema']['$ref'].endswith('/ErrorEnvelope')
