"""Scope first, lexical ranking second. Ranking scores are not confidence."""
from dataclasses import dataclass
from datetime import date
import re
import unicodedata
from collections.abc import Callable, Sequence
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord


def tokens(text: str) -> set[str]:
    # English/Roman Hinglish baseline. Negation words and numbers are retained.
    return set(re.findall(r'[^\W_]+', unicodedata.normalize('NFC', text).casefold()))


def lexical_rank(query: str, records: Sequence[KnowledgeRecord]) -> list[str]:
    terms = tokens(query)
    scored = [(2*len(terms & tokens(record.title))+len(terms & tokens(record.body)),record.id) for record in records]
    return [id for score,id in sorted(scored, key=lambda item:(-item[0],item[1])) if score > 0]


def fuse_ranks(rankings: Sequence[Sequence[str]], allowed: set[str], limit: int = 5) -> list[tuple[str, float]]:
    scores = {}
    for ranking in rankings:
        seen = set()
        rank = 0
        for id in ranking[:200]:
            if id not in allowed or id in seen:
                continue
            seen.add(id)
            rank += 1
            scores[id] = scores.get(id,0.0)+1/(60+rank)
    return sorted(scores.items(), key=lambda item:(-item[1],item[0]))[:limit]


@dataclass(frozen=True)
class Retrieved:
    record: KnowledgeRecord
    rank_score: float
    content_digest: str


class Retriever:
    def __init__(self, records: list[KnowledgeRecord], admission: AdmissionPolicy, rankers: Sequence[Callable] = (lexical_rank,)):
        if len(records) > 10000 or len(rankers) > 4:
            raise ValueError('retrieval_capacity')
        self.records, self.admission, self.rankers = records, admission, rankers

    def search(self, query: str, *, jurisdiction: str, language: str, kind: str, today: date, limit=5) -> list[Retrieved]:
        if not query.strip() or len(query) > 2000 or not 1 <= limit <= 10:
            return []
        scoped = tuple(record for record in self.admission.admit(self.records, today)
                       if record.kind == kind and jurisdiction in record.jurisdictions and language in record.languages)
        if not scoped:
            return []
        by_id = {record.id:record for record in scoped}
        rankings = [ranker(query, scoped) for ranker in self.rankers]
        return [Retrieved(by_id[id], score, by_id[id].digest()) for id,score in fuse_ranks(rankings,set(by_id),limit)]
