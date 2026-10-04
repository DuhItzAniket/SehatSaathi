from hashlib import sha256
import json
from pathlib import Path
import shutil

import pytest
from scripts.validate_source_drafts import ROOT, validate_draft


@pytest.fixture
def packet(tmp_path):
    for name in ['drafts/jsy-v1.json', 'drafts/jsy-v2.json', 'reviews/jsy-048.json']:
        dest = tmp_path/'docs/sources'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'docs/sources'/name, dest)
    artifacts = {a['id']: a for a in json.loads((ROOT/'docs/sources/acquired.json').read_text(encoding='utf-8'))['artifacts']}
    return tmp_path/'docs/sources/drafts/jsy-v2.json', tmp_path/'docs/sources/reviews/jsy-048.json', artifacts, tmp_path


def test_reviewed_packet_retains_inactive_status_and_exact_digest(packet):
    path, _, artifacts, root = packet
    validate_draft(path, artifacts, root)
    draft = json.loads(path.read_text(encoding='utf-8'))
    draft['fields']['english_summary']['value'] = 'Unreviewed changed text'
    path.write_text(json.dumps(draft), encoding='utf-8')
    with pytest.raises(AssertionError, match='Reviewed draft changed'):
        validate_draft(path, artifacts, root)


@pytest.mark.parametrize('change', ['independent', 'omit_field', 'approve_admission'])
def test_review_cannot_claim_human_independence_skip_fields_or_activate(packet, change):
    path, report, artifacts, root = packet
    review = json.loads(report.read_text(encoding='utf-8'))
    if change == 'independent': review['reviewer']['independent'] = True
    if change == 'omit_field': del review['field_decisions']['current_eligibility_rule']
    if change == 'approve_admission': review['admission_authorized'] = True
    report.write_text(json.dumps(review), encoding='utf-8')
    with pytest.raises(AssertionError):
        validate_draft(path, artifacts, root)


def test_asha_component_mismatch_fails_even_with_new_digest(packet):
    path, report, artifacts, root = packet
    draft = json.loads(path.read_text(encoding='utf-8'))
    row = next(r for r in draft['observed_payment_rows'] if r['recipient'] == 'asha')
    row['components'][0]['amount'] += 100
    path.write_text(json.dumps(draft), encoding='utf-8')
    review = json.loads(report.read_text(encoding='utf-8'))
    review['reviewed_draft_sha256'] = sha256(path.read_bytes()).hexdigest()
    report.write_text(json.dumps(review), encoding='utf-8')
    with pytest.raises(AssertionError, match='Component total changed'):
        validate_draft(path, artifacts, root)
