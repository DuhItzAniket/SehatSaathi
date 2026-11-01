"""Explicit six-request comparison of fixed public demo topics; never live chat input."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import time
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.budget import BudgetLedger
from backend.app.generation_validation import GenerationDraft, parse_draft

MODELS = ('openai/gpt-oss-20b', 'openai/gpt-oss-120b')
CASES = (
    ('demo-voice', 'How do I ask a question by voice?',
     'Choose English and tap Speak. Agree to recording and allow microphone access. Speak, then stay quiet for about 3.5 seconds or press Stop. Read or edit the transcript and press Send. Local English transcription runs on this laptop. This is not continuous conversation.'),
    ('demo-hospitals', 'How can the demo help me find a hospital?',
     'The demo offers Open hospital search, an external Google Maps search. A town or village is optional. The app does not verify beds, opening hours or which facility suits a person. Call the facility to confirm its services before travelling.'),
    ('demo-limits', 'Can this demo diagnose illness and approve a benefit?',
     'The demo does not diagnose, prescribe or assess the urgency of personal symptoms. It offers care navigation and two explicit general adult information topics. Its limited JSY check compares explicit answers with a published Uttar Pradesh government-facility branch. It reports a potential match, not benefit approval.'),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Send six fixed public requests on the user-confirmed Free plan')
    args = parser.parse_args()
    if not args.run:
        parser.error('Use --run only for the explicitly authorized public comparison.')
    key = next((line.partition('=')[2].strip().strip('"').strip("'")
                for line in (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines()
                if line.startswith('GROQ_API_KEY=')), '')
    if not key.startswith('gsk_'):
        raise SystemExit('Configure the ignored local Groq key; never paste it into output.')
    work = ROOT / 'work'
    work.mkdir(exist_ok=True)
    ledger_path = work / 'groq-public-comparison.sqlite'
    ledger = BudgetLedger(ledger_path) if ledger_path.exists() else BudgetLedger.arm(
        ledger_path, {'groq_requests': 6}, datetime.now(timezone.utc) + timedelta(hours=1))
    results = []
    with httpx.Client(base_url='https://api.groq.com/openai/v1', timeout=25,
                      follow_redirects=False, trust_env=False,
                      headers={'Authorization': 'Bearer ' + key}) as client:
        for model in MODELS:
            for topic, question, excerpt in CASES:
                if not ledger.reserve(str(uuid4()), {'groq_requests': 1}):
                    raise SystemExit('Duplicate comparison attempt denied')
                row = {'model': model, 'topic_id': topic}
                start = time.perf_counter()
                try:
                    response = client.post('/chat/completions', json={
                        'model': model, 'temperature': 0, 'reasoning_effort': 'low',
                        'max_completion_tokens': 512,
                        'messages': [
                            {'role': 'system', 'content': 'Use only the supplied public excerpt. Return two or three short plain-English claims answering the question. Preserve its limitations. Do not invent facts, links, clinical advice or approvals. Each claim must cite demo-guide. Return only the requested JSON.'},
                            {'role': 'user', 'content': json.dumps({'topic_id': topic, 'response_language': 'en', 'canonical_question': question, 'public_evidence': {'demo-guide': excerpt}})},
                        ],
                        'response_format': {'type': 'json_schema', 'json_schema': {
                            'name': 'public_demo_claims', 'strict': True,
                            'schema': GenerationDraft.model_json_schema()}},
                    })
                    row.update(http_status=response.status_code, seconds=round(time.perf_counter()-start, 3))
                    if response.status_code == 200:
                        body = response.json()
                        choice = body['choices'][0]
                        draft = parse_draft(choice['message']['content'])
                        row['contract_passed'] = (draft.topic_id == topic and draft.response_language == 'en'
                            and choice.get('finish_reason') == 'stop'
                            and all(claim.source_ids == ['demo-guide'] for claim in draft.claims))
                        row['claims'] = [claim.model_dump() for claim in draft.claims]
                        row['completion_tokens'] = body.get('usage', {}).get('completion_tokens')
                    else:
                        row['contract_passed'] = False
                except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
                    row.update(contract_passed=False, failure='request_or_contract_failure')
                results.append(row)
    report = {'checked_on': '2026-11-01', 'input_scope': 'Fixed public project guide excerpts only',
              'account_plan': 'Free, user-confirmed', 'attempt_cap': 6, 'output_cap_per_attempt': 512,
              'personal_inputs_sent': False, 'runtime_enabled': False, 'results': results}
    (work / 'groq-public-comparison.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
