import json
from pathlib import Path
import shutil

import pytest
from scripts.validate_emergency_packet import ROOT, PACKET
from scripts.validate_emergency_review import POLICY, REVIEW, validate_review


@pytest.fixture
def review_root(tmp_path):
    for name in [PACKET, POLICY, REVIEW, Path('docs/sources/acquired.json')]:
        target = tmp_path/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, target)
    return tmp_path


def test_review_binds_exact_policy_without_clinical_approval():
    _, review = validate_review()
    assert not review.qualified_clinical_review
    assert not review.runtime_activation_approved


@pytest.mark.parametrize('mutation', ['source_changed', 'policy_changed', 'missing_case', 'unknown_decision', 'invented_clinician', 'activation'])
def test_review_rejects_stale_or_false_approval(review_root, mutation):
    if mutation in ('source_changed', 'policy_changed'):
        path = review_root/(PACKET if mutation == 'source_changed' else POLICY)
        path.write_bytes(path.read_bytes()+b'\n')
    else:
        path = review_root/REVIEW
        data = json.loads(path.read_text(encoding='utf-8'))
        if mutation == 'missing_case': data['case_findings'].pop()
        if mutation == 'unknown_decision': data['case_findings'][0]['decision_id'] = 'all_clear'
        if mutation == 'invented_clinician': data['qualified_clinical_review'] = True
        if mutation == 'activation': data['runtime_activation_approved'] = True
        path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError):
        validate_review(review_root)
