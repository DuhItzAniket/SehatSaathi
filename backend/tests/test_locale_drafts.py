from copy import deepcopy
import json
import pytest
from backend.app.languages import capabilities, PACKS
from scripts.validate_locale_drafts import ROOT, digest, main, validate_draft


@pytest.fixture(params=['kn', 'hi'])
def candidate(request):
    pack = json.loads((ROOT / f'data/locale-drafts/{request.param}.json').read_text(encoding='utf-8'))
    records = json.loads((ROOT / 'data/locale-drafts/manifest.json').read_text(encoding='utf-8'))
    record = next(record for record in records if record['id'] == request.param)
    return pack, record


def test_retained_drafts_match_their_baseline_after_separate_preview_admission():
    main()
    assert {entry.id for entry in capabilities()} == {'en', 'hi-en', 'kn', 'hi'}


@pytest.mark.parametrize('target', ['baseline', 'draft'])
def test_changed_text_requires_an_updated_binding(target, candidate):
    pack, record = candidate
    baseline = deepcopy(PACKS['en'])
    (pack if target == 'draft' else baseline)['ui']['send'] += ' changed'
    with pytest.raises(ValueError, match='locale_draft_binding_changed'):
        validate_draft(pack, baseline, record)


@pytest.mark.parametrize(('key', 'replacement', 'error'), [
    ('call', 'Call 999', 'locale_numeric_literal_changed'),
    ('tooLong', 'Limit 20,000', 'locale_numeric_literal_changed'),
    ('schemeTitle', 'Another scheme', 'locale_named_token_changed'),
])
def test_rebinding_does_not_accept_changed_literal_values(key, replacement, error, candidate):
    pack, record = candidate
    pack['ui'][key] = replacement  # Synthetic mutation, not translation evidence.
    record['draft_digest'] = digest(pack)
    with pytest.raises(ValueError, match=error):
        validate_draft(pack, PACKS['en'], record)


def test_draft_cannot_claim_speech_preflight_or_review(candidate):
    pack, record = deepcopy(candidate)
    pack['speech']['asr']['configured_for_preflight'] = True
    record['draft_digest'] = digest(pack)
    with pytest.raises(ValueError, match='draft_speech_must_be_disabled'):
        validate_draft(pack, PACKS['en'], record)
    pack, record = deepcopy(candidate)
    pack['ui_review'] = 'reviewed'
    record['draft_digest'] = digest(pack)
    with pytest.raises(ValueError, match='invalid_inactive_draft_status'):
        validate_draft(pack, PACKS['en'], record)


@pytest.mark.parametrize('change', ['missing', 'blank'])
def test_rebinding_cannot_hide_an_incomplete_translation(change, candidate):
    pack, record = candidate
    if change == 'missing':
        del pack['ui']['schemeNoCoverage']
    else:
        pack['answers']['health'] = ' '
    record['draft_digest'] = digest(pack)
    with pytest.raises(ValueError, match='incomplete_locale_catalogue|empty_locale_text'):
        validate_draft(pack, PACKS['en'], record)


def test_draft_cannot_enable_complete_playback_catalogue(candidate):
    pack, record = candidate
    pack['speech']['playback'] = {'mode': 'local_preview', 'language': pack['html_lang'],
        'answers': deepcopy(pack['answers']), 'review': 'draft'}
    record['draft_digest'] = digest(pack)
    with pytest.raises(ValueError, match='draft_speech_must_be_disabled'):
        validate_draft(pack, PACKS['en'], record)
