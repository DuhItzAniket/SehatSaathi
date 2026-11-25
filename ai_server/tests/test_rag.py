"""Retrieval. The synthetic tests are fast (BM25 only); the `slow` test loads multilingual-e5
and queries the real data/kb written by the knowledge-base agents."""

from __future__ import annotations

import pytest

from ai_server.config import load_settings
from ai_server.rag import KnowledgeBase, chunk_entry

from .conftest import ROOT


def test_chunking_tolerates_missing_and_extra_fields():
    passages = chunk_entry({"id": "x", "title": "Only a title", "unexpected": {"a": 1}, "sections": [None, {"text": ""}]})
    assert len(passages) == 1 and passages[0].heading == "Summary"
    full = chunk_entry({
        "id": "y", "kind": "health", "title": "T", "summary": "S",
        "sections": [{"heading": "H", "text": "body", "source_ids": ["s1"]}],
        "red_flags": ["r"], "helplines": [{"name": "Ambulance", "number": "108"}],
        "keywords": {"en": ["kw"], "hi": ["कम"]}, "sources": [{"id": "s1", "url": "u"}],
    })
    assert [p.heading for p in full] == ["Summary", "H", "Danger signs - get help at once", "Helplines"]
    assert "kw" in full[0].tokens and "कम" in full[0].tokens


def test_keyword_retrieval_on_synthetic_kb(kb_dir, tmp_path):
    kb = KnowledgeBase(kb_dir, embedder=None, cache_dir=tmp_path / "c")
    results = kb.retrieve("fever home care paracetamol", "en", k=3)
    assert results and results[0].entry_id == "fever"
    hindi = kb.retrieve("bukhar", "hi", k=3)
    assert hindi and hindi[0].entry_id == "fever"
    assert kb.retrieve("", "en") == []
    assert "broken.json" in kb.skipped_files


REAL_QUERIES = [
    ("en", "my child has loose motions, how much ORS should I give", {"diarrhoea-ors-zinc", "dehydration"}),
    ("en", "what to do after a snake bite", {"snakebite-first-aid"}),
    ("hi", "डेंगू बुखार के लक्षण क्या हैं", {"dengue"}),
    ("hi", "ayushman card se kitne ka ilaj free hota hai", {"ayushman-bharat-pm-jay"}),
    ("kn", "ಹಾವು ಕಚ್ಚಿದರೆ ಏನು ಮಾಡಬೇಕು", {"snakebite-first-aid"}),
    ("kn", "ಗರ್ಭಿಣಿಯರಿಗೆ ಹೆರಿಗೆಗೆ ಹಣ ಸಿಗುವ ಯೋಜನೆ", {"janani-suraksha-yojana", "pm-matru-vandana-yojana",
                                                   "janani-shishu-suraksha-karyakram", "pregnancy-care",
                                                   "karnataka-ab-arogya-karnataka"}),
    ("ta", "சர்க்கரை நோய் இருந்தால் என்ன சாப்பிட வேண்டும்", {"diabetes"}),
    ("ta", "முதலமைச்சர் காப்பீட்டுத் திட்டம் பற்றி சொல்லுங்கள்", {"tamil-nadu-cmchis"}),
    ("te", "నాకు జ్వరం వస్తోంది ఏం చేయాలి", {"fever", "dengue", "malaria", "typhoid", "common-cold-cough-flu"}),
    ("te", "ఆరోగ్యశ్రీ పథకం గురించి చెప్పండి", {"telangana-aarogyasri", "andhra-pradesh-ntr-vaidya-seva"}),
]


@pytest.mark.slow
@pytest.mark.parametrize("language,query,expected", REAL_QUERIES)
def test_multilingual_retrieval_on_real_kb(real_kb, language, query, expected):
    present = expected & set(real_kb.entries)
    if not present:
        pytest.skip(f"none of {sorted(expected)} is in data/kb yet")
    results = real_kb.retrieve(query, language, k=4)
    top_ids = [r.entry_id for r in results[:3]]
    assert present & set(top_ids), (query, top_ids)


@pytest.fixture(scope="module")
def real_kb():
    from ai_server.rag import E5Embedder

    settings = load_settings()
    kb = KnowledgeBase(ROOT / "data" / "kb", E5Embedder(settings.embed_model), cache_dir=settings.cache_dir)
    kb.refresh(force=True)
    if not kb.entries:
        pytest.skip("data/kb is empty")
    assert kb.dense_ready
    return kb
