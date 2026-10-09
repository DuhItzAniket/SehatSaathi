"""Mutations of the real inactive packet check provenance and admission boundaries."""
import json
from pathlib import Path
import shutil

import pytest

from scripts.validate_health_cards import ROOT, validate_health_draft


@pytest.fixture
def packet(tmp_path):
    for name in ['acquired.json', 'permissions.json', 'health-extraction-review.json', 'drafts/health/health-en-v1.json']:
        dest = tmp_path/'docs/sources'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'docs/sources'/name, dest)
    return tmp_path/'docs/sources/drafts/health/health-en-v1.json', tmp_path


def write(path, content):
    path.write_text(json.dumps(content), encoding='utf-8')


def test_health_packet_is_source_mapped_and_inactive(packet):
    path, root = packet
    draft = validate_health_draft(path, root)
    assert draft.locale == 'en' and not draft.admitted
    assert json.loads((ROOT/'data/knowledge/manifest.json').read_text())['records'] == []


@pytest.mark.parametrize('mutation', ['activate', 'unmapped', 'excluded', 'wrong_page', 'changed_source', 'duplicate', 'unknown_field'])
def test_health_draft_rejects_broken_boundaries(packet, mutation):
    path, root = packet
    draft = json.loads(path.read_text())
    claim = draft['cards'][0]['claims'][0]
    if mutation == 'activate': draft['enabled_capabilities']['health_answers'] = True
    if mutation == 'unmapped': claim['evidence'] = []
    if mutation == 'excluded': claim['evidence'][0]['section_id'] = 'dehydration-chart'
    if mutation == 'wrong_page': claim['evidence'][0]['pdf_page'] = 17
    if mutation == 'changed_source': draft['source_versions'][next(iter(draft['source_versions']))] = '0'*64
    if mutation == 'duplicate': draft['cards'].append(draft['cards'][0])
    if mutation == 'unknown_field': claim['unmapped_advice'] = 'An unsupported extra instruction'
    write(path, draft)
    with pytest.raises(ValueError):
        validate_health_draft(path, root)


def test_changed_inspection_and_withdrawn_permission_fail(packet):
    path, root = packet
    permissions_path = root/'docs/sources/permissions.json'
    permissions = json.loads(permissions_path.read_text())
    artifact = next(a for p in permissions['policies'] for a in p['selected_artifacts'] if a['id'] == 'mohfw-stop-diarrhoea-2025-dhs-copy')
    artifact['text_reuse_decision'] = 'restricted'
    write(permissions_path, permissions)
    with pytest.raises(ValueError, match='permission missing'):
        validate_health_draft(path, root)
    artifact['text_reuse_decision'] = 'permitted_with_attribution'
    write(permissions_path, permissions)
    inspection = root/'docs/sources/health-extraction-review.json'
    inspection.write_text(inspection.read_text()+' ', encoding='utf-8')
    with pytest.raises(ValueError, match='Inspection changed'):
        validate_health_draft(path, root)


@pytest.fixture
def reviewed_packet(packet):
    _, root = packet
    for name in ['drafts/health/health-en-v2.json', 'reviews/health/health-en-052.json']:
        dest = root/'docs/sources'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'docs/sources'/name, dest)
    return root/'docs/sources/drafts/health/health-en-v2.json', root/'docs/sources/reviews/health/health-en-052.json', root


def test_reviewed_packet_stays_inactive(reviewed_packet):
    path, _, root = reviewed_packet
    draft = validate_health_draft(path, root)
    assert draft.status == 'ai_reviewed' and not draft.admitted


@pytest.mark.parametrize('mutation', ['text_changed', 'claim_missing', 'clinical', 'independent', 'original_changed'])
def test_review_cannot_survive_changes_or_claim_human_approval(reviewed_packet, mutation):
    path, review_path, root = reviewed_packet
    review = json.loads(review_path.read_text())
    if mutation == 'text_changed':
        draft = json.loads(path.read_text())
        draft['cards'][0]['claims'][0]['text'] = 'Changed after review'
        write(path, draft)
    if mutation == 'claim_missing': review['claim_decisions'].pop(next(iter(review['claim_decisions'])))
    if mutation == 'clinical': review['clinical_approval'] = True
    if mutation == 'independent': review['reviewer']['independent'] = True
    if mutation == 'original_changed':
        original = root/review['original_draft']
        original.write_text(original.read_text()+' ', encoding='utf-8')
    write(review_path, review)
    with pytest.raises(ValueError):
        validate_health_draft(path, root)


@pytest.fixture
def translated_packet(reviewed_packet):
    _, _, root = reviewed_packet
    path = root/'docs/sources/drafts/health/health-hi-en-v1.json'
    shutil.copyfile(ROOT/'docs/sources/drafts/health/health-hi-en-v1.json', path)
    return path, root


def test_translation_preserves_claim_identity_and_evidence(translated_packet):
    path, root = translated_packet
    draft = validate_health_draft(path, root)
    assert draft.locale == 'hi-en' and draft.review is None and not draft.admitted


@pytest.mark.parametrize('mutation', ['english_changed', 'missing_card', 'changed_mapping', 'new_number', 'wrong_script'])
def test_translation_rejects_evidence_or_value_drift(translated_packet, mutation):
    path, root = translated_packet
    draft = json.loads(path.read_text())
    claim = draft['cards'][0]['claims'][0]
    if mutation == 'english_changed': draft['translation_of']['sha256'] = '0'*64
    if mutation == 'missing_card': draft['cards'].pop()
    if mutation == 'changed_mapping': claim['evidence'][0]['section_id'] = 'ask-health-worker'
    if mutation == 'new_number': claim['text'] += ' 20 seconds.'
    if mutation == 'wrong_script': claim['text'] = '\u0939\u093e\u0925'
    write(path, draft)
    with pytest.raises(ValueError):
        validate_health_draft(path, root)


def test_hinglish_review_binds_the_exact_english_version(translated_packet):
    _, root = translated_packet
    for name in ['drafts/health/health-hi-en-v2.json', 'reviews/health/health-hi-en-054.json']:
        dest = root/'docs/sources'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'docs/sources'/name, dest)
    path = root/'docs/sources/drafts/health/health-hi-en-v2.json'
    draft = validate_health_draft(path, root)
    assert draft.review.method == 'ai_translation_review' and not draft.admitted
    review_path = root/'docs/sources/reviews/health/health-hi-en-054.json'
    review = json.loads(review_path.read_text())
    review['english_draft_sha256'] = '0'*64
    write(review_path, review)
    with pytest.raises(ValueError, match='English version mismatch'):
        validate_health_draft(path, root)
