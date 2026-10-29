from copy import deepcopy
import pytest
from backend.app.languages import PACKS, capabilities, validate_pack, speech_answer, asr_hint


def test_enabled_packs_are_complete_drafts():
    assert set(PACKS) == {'en', 'hi-en', 'kn', 'hi'}
    assert PACKS['en']['ui'].keys() == PACKS['hi-en']['ui'].keys()
    assert PACKS['en']['answers'].keys() == PACKS['hi-en']['answers'].keys()
    assert all(v for p in PACKS.values() for v in p['ui'].values())
    assert all(c.ui_review == 'draft' for c in capabilities())


def test_incomplete_pack_and_product_locale_as_asr_hint_are_rejected():
    candidate = deepcopy(PACKS['hi-en'])
    del candidate['ui']['send']
    with pytest.raises(ValueError, match='incomplete_locale_catalogue'):
        validate_pack(candidate, PACKS['en'])
    candidate = deepcopy(PACKS['hi-en'])
    candidate['speech']['asr']['language_hint'] = 'hi-en'
    with pytest.raises(ValueError, match='invalid_asr_hint'):
        validate_pack(candidate, PACKS['en'])


def test_speech_strings_and_asr_codes_are_separate_from_display_locale():
    assert asr_hint('en') == 'en' and asr_hint('hi-en') is None
    assert speech_answer('hi-en', 'help') == (None, None)
    candidate = deepcopy(PACKS['en'])
    candidate['speech']['playback']['answers']['help'] = 'Synthetic speech wording'
    validate_pack(candidate, PACKS['en'])
    assert candidate['answers']['help'] != candidate['speech']['playback']['answers']['help']


def test_validating_an_unregistered_candidate_does_not_enable_it():
    candidate = deepcopy(PACKS['en'])
    candidate.update(id='qaa', html_lang='qaa', label='Synthetic test language')
    candidate['speech']['asr']['configured_for_preflight'] = False
    candidate['speech']['playback']['mode'] = 'disabled'
    validate_pack(candidate, PACKS['en'])
    assert 'qaa' not in PACKS and 'qaa' not in {c.id for c in capabilities()}
