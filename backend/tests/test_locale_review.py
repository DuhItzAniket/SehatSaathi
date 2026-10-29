"""Synthetic review mutations; no participant or Kannada fluency evaluation."""
from copy import deepcopy
import json
import unicodedata

import pytest

from backend.app.answers import route_preview
from backend.app.contracts import SessionRequest
from backend.app.languages import capabilities
from scripts.validate_locale_review import (
    ROOT, Resources, digest, main, resolve_alias, validate_review,
)


def packet():
    read = lambda name: json.loads((ROOT / name).read_text(encoding='utf-8'))
    return {
        'baseline': read('data/locales/en.json'), 'draft': read('data/locale-drafts/kn.json'),
        'resources_raw': read('data/locale-drafts/resources/kn.json'),
        'review_raw': read('data/locale-reviews/kn.json'),
        'document': (ROOT / 'docs/evaluation/KANNADA_LANGUAGE_REVIEW.md').read_text(encoding='utf-8'),
        'scheme_component': (ROOT / 'frontend/src/components/SchemeCheck.tsx').read_text(encoding='utf-8'),
    }


def rebind_resources(value):
    # Synthetic deliberate rebind probes structural checks beyond version identity.
    value['review_raw']['resources_digest'] = digest(value['resources_raw'])


def test_historical_review_stays_complete_after_separate_preview_admission():
    main()
    value = packet()
    assert {language.id for language in capabilities()} == {'en', 'hi-en', 'kn', 'hi'}
    with pytest.raises(ValueError):
        SessionRequest.model_validate({'response_language': 'ta'})
    for key, answer in [('exampleHelp', 'help'), ('exampleHealth', 'health'), ('exampleSchemes', 'schemes')]:
        assert route_preview(value['draft']['ui'][key]) == answer


@pytest.mark.parametrize('target', ['baseline', 'draft', 'resources_raw', 'document', 'scheme_component'])
def test_review_rejects_changed_inputs_without_renewed_evidence(target):
    value = packet()
    if target in ('baseline', 'draft'):
        value[target]['ui']['schemeUnknownBody'] += ' synthetic alteration'
    elif target == 'resources_raw':
        value[target]['aliases'][0]['answer_key'] = 'schemes'
    else:
        value[target] += '\nSynthetic change'
    with pytest.raises(ValueError, match='locale_review_binding_changed'):
        validate_review(**value)


@pytest.mark.parametrize('target', ['native_speaker_approval', 'clinical_approval', 'runtime_activation', 'speech_evaluated'])
def test_ai_review_cannot_claim_missing_approvals(target):
    value = packet(); value['review_raw'][target] = True
    with pytest.raises(ValueError):
        validate_review(**value)


@pytest.mark.parametrize('mode', ['missing_key', 'duplicate_key', 'extra_catalogue'])
def test_review_inventory_covers_every_string_once(mode):
    value = packet(); keys = value['review_raw']['reviewed_keys']
    if mode == 'missing_key':
        keys['ui'].remove('regionHelp')
    elif mode == 'duplicate_key':
        keys['answers'].append('help')
    else:
        keys['unreviewed'] = []
    with pytest.raises(ValueError, match='locale_review_coverage_incomplete'):
        validate_review(**value)


@pytest.mark.parametrize('mode', ['duplicate_normalized', 'empty_normalized'])
def test_rebinding_cannot_accept_ambiguous_aliases(mode):
    value = packet(); alias = deepcopy(value['resources_raw']['aliases'][0])
    alias['text'] = ' .!? ' if mode == 'empty_normalized' else ' ' + alias['text'] + '!! '
    alias['answer_key'] = 'schemes'
    value['resources_raw']['aliases'].append(alias); rebind_resources(value)
    with pytest.raises(ValueError, match='empty_or_duplicate_alias'):
        validate_review(**value)


@pytest.mark.parametrize('key', ['exampleHelp', 'exampleSchemes', 'exampleHealth'])
def test_displayed_samples_cannot_silently_change_route(key):
    value = packet()
    alias = next(a for a in value['resources_raw']['aliases'] if a['text'] == value['draft']['ui'][key])
    alias['answer_key'] = 'greeting'; rebind_resources(value)
    with pytest.raises(ValueError, match='sample_question_mapping_changed'):
        validate_review(**value)


@pytest.mark.parametrize(('key', 'replacement'), [
    ('schemeNo', True), ('schemeUP', 'IN-KA'),
    ('schemeDistrict', 'government_state_general_ward'), ('schemeYes', 'true'),
])
def test_rebinding_cannot_reverse_or_reinterpret_canonical_choices(key, replacement):
    value = packet()
    choice = next(c for c in value['resources_raw']['scheme_choices'] if c['ui_key'] == key)
    choice['value'] = replacement; rebind_resources(value)
    with pytest.raises(ValueError, match='canonical_scheme_mapping_changed'):
        validate_review(**value)


def test_not_sure_cannot_become_a_negative_fact():
    value = packet(); value['resources_raw']['uncertainty']['action'] = 'set_false'
    rebind_resources(value)
    with pytest.raises(ValueError):
        validate_review(**value)


@pytest.mark.parametrize('case', packet()['resources_raw']['synthetic_cases'], ids=lambda case: case['reason'])
def test_reviewed_synthetic_alias_examples(case):
    resources = Resources.model_validate(packet()['resources_raw'])
    assert resolve_alias(case['text'], resources) == case['expected']


def test_decomposed_kannada_matches_without_discarding_added_words():
    value = packet(); resources = Resources.model_validate(value['resources_raw'])
    sample = value['draft']['ui']['exampleSchemes']
    assert resolve_alias(unicodedata.normalize('NFD', sample), resources) == 'schemes'
    assert resolve_alias(sample + ' ಬೇಡ', resources) is None
