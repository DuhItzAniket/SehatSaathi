"""Synthetic mutations of inactive content; these are not fluency experiments."""
import json
import shutil

import pytest

from backend.app.contracts import SessionRequest
from backend.app.languages import capabilities
from scripts.validate_content_translations import (
    ROOT, PACKET, PARENT_REVIEW, CONSUMER, DRAFT, REVIEW, NOTES, HEALTH,
    HEALTH_REVIEW, digest, read, validate,
)
from scripts.validate_health_cards import validate_health_draft


def write(root, name, value):
    (root/name).write_text(json.dumps(value, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')


@pytest.fixture
def content(tmp_path):
    paths = [PACKET, PARENT_REVIEW, CONSUMER, DRAFT, REVIEW, NOTES,
             'docs/sources/acquired.json', 'docs/sources/permissions.json', 'docs/sources/health-extraction-review.json']
    paths += [p.relative_to(ROOT) for folder in ('drafts', 'reviews')
              for p in (ROOT/f'docs/sources/{folder}/health').glob('*.json')]
    for name in paths:
        dest = tmp_path/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, dest)
    return tmp_path


def rebind_scheme(root):
    # Deliberate synthetic rebind probes invariants beyond hash identity.
    review = read(root/REVIEW)
    review['scheme_draft_digest'] = digest(read(root/DRAFT))
    write(root, REVIEW, review)


def test_content_is_complete_but_cannot_enable_runtime_capabilities(content):
    draft, review = validate(content)
    assert len(draft.strings) == len(review.decisions) == 19
    assert not draft.runtime_activation and not review.runtime_activation
    assert set(draft.canonical['rule']['children'][2]['value']) == {
        'government_subcentre', 'government_phc', 'government_chc', 'government_fru',
        'government_district_general_ward', 'government_state_general_ward',
    }
    assert [lang.id for lang in capabilities()] == ['en', 'hi-en', 'kn', 'hi']
    with pytest.raises(ValueError):
        SessionRequest.model_validate({'response_language': 'ta'})
    assert read(ROOT/'data/knowledge/manifest.json')['records'] == []


@pytest.mark.parametrize('mode', ['state', 'general_ward', 'pregnancy_type', 'source', 'document', 'channel', 'section'])
def test_even_rebound_translation_cannot_change_rules_or_evidence(content, mode):
    draft = read(content/DRAFT)
    canonical = draft['canonical']
    if mode == 'state': canonical['rule']['children'][0]['value'] = 'IN-KA'
    if mode == 'general_ward': canonical['rule']['children'][2]['value'][4] = 'government_district'
    if mode == 'pregnancy_type': canonical['rule']['children'][1]['value'] = 1
    if mode == 'source': canonical['sources'][0]['url'] = 'https://example.invalid/unverified'
    if mode == 'document': canonical['documents']['items'][1]['choices'][0]['id'] = 'mcp-card'
    if mode == 'channel': canonical['application']['channel'] = 'online'
    if mode == 'section': canonical['application']['steps'][0]['section'] = 'unreviewed section'
    write(content, DRAFT, draft)
    rebind_scheme(content)
    with pytest.raises(ValueError, match='rules or evidence changed'):
        validate(content)


@pytest.mark.parametrize('mode', ['missing', 'extra', 'english', 'date', 'name', 'script', 'blank'])
def test_even_rebound_translation_requires_coverage_values_and_script(content, mode):
    draft = read(content/DRAFT)
    strings = draft['strings']
    if mode == 'missing': strings.pop('unavailable')
    if mode == 'extra': strings['unreviewed'] = 'ಹೊಸ ಮಾಹಿತಿ'
    if mode == 'english': draft['english']['messages.needs_information'] = 'Ineligible'
    if mode == 'date': strings['limitations.0'] = strings['limitations.0'].replace('2026', '2027')
    if mode == 'name': strings['documents.mch-card.mch-card.label'] = 'MCP ಕಾರ್ಡ್'
    if mode == 'script': strings['unavailable'] = 'यह सेवा उपलब्ध नहीं है JSY'
    if mode == 'blank': strings['unavailable'] = ' '
    write(content, DRAFT, draft)
    rebind_scheme(content)
    with pytest.raises(ValueError):
        validate(content)


@pytest.mark.parametrize('target', ['scheme_negation', 'consumer', 'notes', 'health_claim', 'health_review', 'parent_review'])
def test_existing_review_rejects_later_text_and_parent_changes(content, target):
    if target == 'scheme_negation':
        draft = read(content/DRAFT)
        draft['strings']['messages.potential_match'] = draft['strings']['messages.potential_match'].replace('ನೀಡುವುದಿಲ್ಲ', 'ನೀಡುತ್ತದೆ')
        write(content, DRAFT, draft)
    elif target == 'health_claim':
        health = read(content/HEALTH)
        health['cards'][0]['claims'][0]['text'] = health['cards'][0]['claims'][0]['text'].replace('ನಂತರ', 'ಮೊದಲು')
        write(content, HEALTH, health)
    elif target in ('health_review', 'parent_review'):
        path = HEALTH_REVIEW if target == 'health_review' else PARENT_REVIEW
        review = read(content/path)
        if target == 'health_review': review['unresolved'] = ['Synthetic changed review']
        else: review['refresh_by'] = '2026-11-02'
        write(content, path, review)
    else:
        path = content/(CONSUMER if target == 'consumer' else NOTES)
        path.write_text(path.read_text(encoding='utf-8')+'\nSynthetic change', encoding='utf-8')
    with pytest.raises(ValueError):
        validate(content)


@pytest.mark.parametrize('field', ['native_speaker_approval', 'qualified_clinical_approval',
                                   'official_scheme_approval', 'runtime_activation', 'speech_evaluated'])
def test_ai_review_cannot_claim_missing_approval_or_activation(content, field):
    review = read(content/REVIEW)
    review[field] = True
    write(content, REVIEW, review)
    with pytest.raises(ValueError):
        validate(content)


@pytest.mark.parametrize('mode', ['missing_decision', 'blank_back_translation', 'scheme_renewal', 'health_renewal', 'before_parent', 'after_expiry'])
def test_review_covers_every_value_and_cannot_extend_parent_deadlines(content, mode):
    review = read(content/REVIEW)
    if mode == 'missing_decision': review['decisions'].pop('unavailable')
    if mode == 'blank_back_translation': review['decisions']['unavailable']['back_translation'] = ' '
    if mode == 'scheme_renewal': review['scheme_refresh_by'] = '2027-01-01'
    if mode == 'health_renewal': review['health_recheck_due'] = '2027-01-01'
    if mode == 'before_parent': review['reviewed_on'] = '2026-10-01'
    if mode == 'after_expiry': review['reviewed_on'] = '2026-11-04'
    write(content, REVIEW, review)
    with pytest.raises(ValueError):
        validate(content)


def test_withdrawn_parent_source_permission_invalidates_translation(content):
    path = 'docs/sources/permissions.json'
    permissions = read(content/path)
    selected = next(a for p in permissions['policies'] for a in p['selected_artifacts']
                    if a['id'] == 'nhm-jsy-landing-2026-10-04')
    selected['text_reuse_decision'] = 'restricted'
    write(content, path, permissions)
    with pytest.raises(ValueError, match='lacks permission'):
        validate(content)


@pytest.mark.parametrize('mode', ['script', 'english_only', 'new_number', 'worker_name', 'evidence', 'activate'])
def test_unreviewed_kannada_health_draft_already_enforces_translation_boundaries(content, mode):
    path = 'docs/sources/drafts/health/health-kn-v1.json'
    draft = read(content/path)
    claim = draft['cards'][2]['claims'][0]
    if mode == 'script': claim['text'] = 'ASHA हाथ'
    if mode == 'english_only': claim['text'] = 'Ask ASHA or ANM'
    if mode == 'new_number': claim['text'] += ' 20'
    if mode == 'worker_name': claim['text'] = claim['text'].replace('ANM', 'MCP')
    if mode == 'evidence': claim['evidence'][0]['section_id'] = 'caregiver-handwashing'
    if mode == 'activate': draft['admitted'] = True
    write(content, path, draft)
    with pytest.raises(ValueError):
        validate_health_draft(content/path, content)


def test_kannada_health_review_binds_english_and_cannot_claim_native_review(content):
    review = read(content/HEALTH_REVIEW)
    review['english_draft_sha256'] = '0'*64
    write(content, HEALTH_REVIEW, review)
    with pytest.raises(ValueError, match='English version mismatch'):
        validate_health_draft(content/HEALTH, content)
    review['english_draft_sha256'] = read(content/HEALTH)['translation_of']['sha256']
    review['native_speaker_approval'] = True
    write(content, HEALTH_REVIEW, review)
    content_review = read(content/REVIEW)
    content_review['health_review_digest'] = digest(review)
    write(content, REVIEW, content_review)
    with pytest.raises(ValueError, match='No native approval'):
        validate(content)
