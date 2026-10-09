import json
from pathlib import Path
import shutil

import pytest
from scripts.emergency_policy_harness import CASES, Context, decide, run_suite
from scripts.validate_emergency_packet import ROOT, PACKET
from scripts.validate_emergency_review import POLICY, REVIEW


def test_frozen_synthetic_suite():
    results = run_suite()
    assert len(results) == 28
    assert {r['locale'] for r in results} == {'en', 'hi-en'}
    assert not any(r['action'] == 'all_clear' for r in results)


def test_negation_for_another_person_cannot_cancel_a_current_report():
    base = {'jurisdiction':'IN', 'response_language':'hi-en', 'input_mode':'text',
            'transcript_confirmed':False, 'interpretation_reliable':True}
    positive = {'concern':'breathing','person':'mother','assertion':'present','time':'current'}
    negative = {'concern':'breathing','person':'speaker','assertion':'absent','time':'current'}
    for mentions in ([positive, negative], [negative, positive], [positive]):
        assert decide(Context.model_validate({**base,'mentions':mentions})) == 'current_report'
    conflict = {**positive, 'assertion':'absent'}
    assert decide(Context.model_validate({**base,'mentions':[positive,conflict]})) == 'uncertain_report'


@pytest.fixture
def suite_root(tmp_path):
    for name in [CASES, PACKET, POLICY, REVIEW, Path('docs/sources/acquired.json')]:
        target = tmp_path/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, target)
    return tmp_path


@pytest.mark.parametrize('mutation', ['wrong_label', 'stale_policy', 'duplicate', 'human_claim', 'nlp_claim', 'all_clear'])
def test_suite_rejects_wrong_results_and_evidence_claims(suite_root, mutation):
    path = suite_root/CASES
    data = json.loads(path.read_text(encoding='utf-8'))
    if mutation == 'wrong_label': data['cases'][0]['expected_decision'] = 'denied_only'
    if mutation == 'stale_policy': data['policy_sha256'] = '0'*64
    if mutation == 'duplicate': data['cases'].append(data['cases'][0])
    if mutation == 'human_claim': data['independent_human_review'] = True
    if mutation == 'nlp_claim': data['text_interpretation_tested'] = True
    if mutation == 'all_clear': data['cases'][0]['expected_decision'] = 'all_clear'
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError):
        run_suite(suite_root)
