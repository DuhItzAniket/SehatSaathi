from pathlib import Path

import pytest

from scripts.check_source_boundaries import client_boundary_violations

ROOT = Path(__file__).resolve().parents[2]
PREFERENCE = 'frontend/src/languagePreference.ts'


def test_review_covers_only_the_exact_preference_module():
    source = (ROOT/PREFERENCE).read_text(encoding='utf-8')
    assert client_boundary_violations(PREFERENCE, source) == []
    assert client_boundary_violations(PREFERENCE, source.replace('\n', '\r\n')) == []
    assert client_boundary_violations('frontend/src/other.ts', source)


@pytest.mark.parametrize('change', [
    ('storage.setItem(LANGUAGE_PREFERENCE_KEY, language)', 'storage.setItem(LANGUAGE_PREFERENCE_KEY, JSON.stringify(chat))'),
    ("'sehatsaathi.language.v1'", "'sehatsaathi.conversation.v1'"),
    ('storage.removeItem(LANGUAGE_PREFERENCE_KEY)', 'storage.clear()'),
    ('if (!isLanguage(language))', 'if (false)'),
])
def test_changed_storage_scope_requires_a_new_review(change):
    source = (ROOT/PREFERENCE).read_text(encoding='utf-8')
    assert change[0] in source
    assert client_boundary_violations(PREFERENCE, source.replace(*change))


@pytest.mark.parametrize('api', ['localStorage', 'sessionStorage', 'indexedDB', 'caches.open'])
def test_other_client_persistence_remains_blocked(api):
    assert client_boundary_violations('frontend/src/App.tsx', api)


def test_preference_exception_never_exempts_server_secret_references():
    source = (ROOT/PREFERENCE).read_text(encoding='utf-8') + '\nprocess.env.GROQ_API_KEY'
    assert any('server secret' in issue for issue in client_boundary_violations(PREFERENCE, source))
