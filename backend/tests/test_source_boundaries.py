from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import pytest

from scripts.check_source_boundaries import client_boundary_violations
from scripts.check_source_boundaries import document_boundary_violations, REVIEWED_DOCUMENTS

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


def test_document_review_is_exact_and_does_not_exempt_other_word_files():
    name = next(iter(REVIEWED_DOCUMENTS))
    data = (ROOT/name).read_bytes()
    assert document_boundary_violations(name, data) == []
    assert document_boundary_violations(name, data+b'changed')
    assert document_boundary_violations('docs/unreviewed.docx', data)


def test_document_scanner_detects_a_credential_split_between_xml_runs(monkeypatch):
    output = BytesIO()
    with ZipFile(output, 'w') as archive:
        archive.writestr('word/document.xml', '<root><t>gsk_</t><t>'+('x'*32)+'</t></root>')
    data = output.getvalue()
    monkeypatch.setitem(REVIEWED_DOCUMENTS, 'docs/test.docx', sha256(data).hexdigest())
    assert 'possible credential' in document_boundary_violations('docs/test.docx', data)[0]


@pytest.mark.parametrize('member', ['word/vbaProject.bin', 'word/embeddings/object.bin'])
def test_document_scanner_rejects_active_and_embedded_payloads(monkeypatch, member):
    output = BytesIO()
    with ZipFile(output, 'w') as archive:
        archive.writestr(member, b'synthetic payload')
    data = output.getvalue()
    monkeypatch.setitem(REVIEWED_DOCUMENTS, 'docs/test.docx', sha256(data).hexdigest())
    assert 'payload' in document_boundary_violations('docs/test.docx', data)[0]
