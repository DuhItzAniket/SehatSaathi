"""Hybrid retrieval over the knowledge base in data/kb/**/*.json.

Each entry is chunked into (title + section) passages. Dense retrieval uses
intfloat/multilingual-e5-base on the CPU ("query: " / "passage: " prefixes) so a
Kannada, Tamil, Telugu or Hindi question can find English passages. BM25 runs
over the English text plus every language's keywords. The two rankings are
merged with reciprocal-rank fusion. Embeddings are cached per file hash.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .text import search_tokens

log = logging.getLogger("sehat.rag")

CHUNKER_VERSION = "2"
GENERIC_SCHEME_WORDS = {
    "scheme", "schemes", "yojana", "yojna", "government", "sarkari", "free", "treatment", "insurance", "bima",
    "hospital", "health", "card", "benefit", "benefits", "पात्रता", "योजना", "योजनाएं", "योजनाएँ", "सरकारी",
    "स्वास्थ्य", "ಯೋಜನೆ", "ಸರ್ಕಾರಿ", "ಆರೋಗ್ಯ", "திட்டம்", "திட்ட", "அரசு", "சுகாதார", "పథకం", "పథక", "ప్రభుత్వ",
    "ఆరోగ్య",
}


STATE_NAMES: dict[str, list[str]] = {
    "Karnataka": ["karnataka", "कर्नाटक", "ಕರ್ನಾಟಕ", "கர்நாடக", "కర్ణాటక", "bengaluru", "bangalore", "mysuru",
                  "mysore", "ಬೆಂಗಳೂರು", "ಮೈಸೂರು", "hubli", "mangaluru"],
    "Tamil Nadu": ["tamil nadu", "tamilnadu", "तमिलनाडु", "तमिल नाडु", "ತಮಿಳುನಾಡು", "தமிழ்நாடு", "தமிழ்நாட்டு",
                   "తమిళనాడు", "chennai", "சென்னை", "madurai", "மதுரை", "coimbatore", "கோவை"],
    "Telangana": ["telangana", "तेलंगाना", "ತೆಲಂಗಾಣ", "தெலங்கானா", "తెలంగాణ", "hyderabad", "హైదరాబాద్", "warangal"],
    "Andhra Pradesh": ["andhra", "आंध्र", "ಆಂಧ್ರ", "ஆந்திர", "ఆంధ్ర", "vijayawada", "visakhapatnam", "విజయవాడ"],
    "Delhi": ["delhi", "दिल्ली", "ದೆಹಲಿ", "டெல்லி", "ఢిల్లీ"],
    "Bihar": ["bihar", "बिहार", "ಬಿಹಾರ", "பீகார்", "బీహార్", "patna", "पटना"],
    "Madhya Pradesh": ["madhya pradesh", "मध्य प्रदेश", "मध्यप्रदेश", "ಮಧ್ಯಪ್ರದೇಶ", "மத்தியப் பிரதேச", "మధ్యప్రదేశ్",
                       "bhopal", "भोपाल", "indore", "इंदौर"],
    "Rajasthan": ["rajasthan", "राजस्थान", "ರಾಜಸ್ಥಾನ", "ராஜஸ்தான்", "రాజస్థాన్", "jaipur", "जयपुर"],
    "Uttar Pradesh": ["uttar pradesh", "उत्तर प्रदेश", "ಉತ್ತರ ಪ್ರದೇಶ", "உத்தரப் பிரதேச", "ఉత్తర ప్రదేశ్", "lucknow",
                      "लखनऊ", "varanasi", "वाराणसी"],
}
HOME_STATES = {
    "kn": {"Karnataka"},
    "ta": {"Tamil Nadu", "Puducherry"},
    "te": {"Telangana", "Andhra Pradesh"},
    "hi": {"Uttar Pradesh", "Bihar", "Madhya Pradesh", "Rajasthan", "Delhi"},
    "en": set(),
}


def mentioned_states(query: str) -> set[str]:
    from .text import plain

    flat = plain(query)
    found = set()
    for state, names in STATE_NAMES.items():
        for name in names:
            if name.isascii():
                if f" {name} " in f" {flat} ":
                    found.add(state)
            elif name in flat:
                found.add(state)
    return found


def jurisdiction_weight(jurisdiction: str, language: str, states: set[str]) -> float:
    """Prefer national entries and the user's own state; demote other states unless named."""
    j = (jurisdiction or "").strip()
    if not j or j.lower() in {"india", "national", "all india", "all states"}:
        return 1.0 if states else 1.08
    if states:
        return 1.3 if any(s.lower() in j.lower() for s in states) else 0.8
    home = HOME_STATES.get(language, set())
    if any(s.lower() in j.lower() for s in home):
        return 1.05 if language != "hi" else 0.92
    return 0.75


class E5Embedder:
    """Lazy, thread-safe sentence-transformers wrapper for multilingual-e5."""

    def __init__(self, model_name: str = "intfloat/multilingual-e5-base", device: str = "cpu") -> None:
        self.model_name = model_name
        self.device = device
        self._model = None
        self._lock = threading.Lock()
        self.load_ms: float | None = None
        self.failed: str | None = None

    @property
    def ready(self) -> bool:
        return self._model is not None

    def _get(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    start = time.perf_counter()
                    try:
                        from sentence_transformers import SentenceTransformer

                        try:  # cached copy first: no hub round-trip (or stall) when offline
                            self._model = SentenceTransformer(self.model_name, device=self.device,
                                                              local_files_only=True)
                        except Exception:  # noqa: BLE001
                            self._model = SentenceTransformer(self.model_name, device=self.device)
                        self.failed = None
                    except Exception as exc:  # noqa: BLE001
                        self.failed = type(exc).__name__
                        raise
                    self.load_ms = (time.perf_counter() - start) * 1000
                    log.info("embedder %s loaded in %.0f ms", self.model_name, self.load_ms)
        return self._model

    def _encode(self, texts: list[str]) -> np.ndarray:
        model = self._get()
        with self._lock:
            vectors = model.encode(
                texts, batch_size=32, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
            )
        return np.asarray(vectors, dtype=np.float32)

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return self._encode([f"query: {t}" for t in texts])

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        return self._encode([f"passage: {t}" for t in texts])


@dataclass
class Passage:
    pid: str
    entry_id: str
    kind: str
    title: str
    heading: str
    text: str
    source_ids: list[str] = field(default_factory=list)
    embed_text: str = ""
    tokens: list[str] = field(default_factory=list)


@dataclass
class Retrieved:
    passage: Passage
    score: float
    dense: float
    bm25: float
    relevant: bool

    # convenience for prompts.format_context
    @property
    def title(self) -> str:
        return self.passage.title

    @property
    def heading(self) -> str:
        return self.passage.heading

    @property
    def text(self) -> str:
        return self.passage.text

    @property
    def entry_id(self) -> str:
        return self.passage.entry_id

    @property
    def kind(self) -> str:
        return self.passage.kind


def _as_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def entry_keywords(entry: dict) -> list[str]:
    keywords = entry.get("keywords")
    out: list[str] = []
    if isinstance(keywords, dict):
        for values in keywords.values():
            out.extend(_str(v) for v in _as_list(values) if _str(v))
    elif isinstance(keywords, list):
        out.extend(_str(v) for v in keywords if _str(v))
    return out


def chunk_entry(entry: dict) -> list[Passage]:
    entry_id = _str(entry.get("id"))
    kind = _str(entry.get("kind")) or "health"
    title = _str(entry.get("title")) or entry_id
    keywords = entry_keywords(entry)
    keyword_tokens = search_tokens(" ".join(keywords))
    first_source = [_str(s.get("id")) for s in _as_list(entry.get("sources")) if isinstance(s, dict)][:1]
    passages: list[Passage] = []

    def add(heading: str, text: str, source_ids: list[str], extra_embed: str = "") -> None:
        text = text.strip()
        if not text:
            return
        index = len(passages)
        embed = f"{title}. {heading}: {text}"
        if extra_embed:
            embed += f"\n{extra_embed}"
        passages.append(
            Passage(
                pid=f"{entry_id}#{index}",
                entry_id=entry_id,
                kind=kind,
                title=title,
                heading=heading,
                text=text,
                source_ids=source_ids or first_source,
                embed_text=embed[:2000],
                tokens=search_tokens(f"{title} {heading} {text}") + keyword_tokens,
            )
        )

    audience = _str(entry.get("audience"))
    summary = _str(entry.get("summary"))
    if summary:
        extra = " ; ".join(keywords)[:600]
        add("Summary", summary + (f" (For: {audience})" if audience else ""), first_source, extra)
    for section in _as_list(entry.get("sections")):
        if not isinstance(section, dict):
            continue
        add(
            _str(section.get("heading")) or "Details",
            _str(section.get("text")),
            [_str(s) for s in _as_list(section.get("source_ids")) if _str(s)],
        )
    red_flags = [_str(f) for f in _as_list(entry.get("red_flags")) if _str(f)]
    if red_flags:
        add("Danger signs - get help at once", "; ".join(red_flags), first_source)
    helplines = []
    helpline_sources: list[str] = []
    for item in _as_list(entry.get("helplines")):
        if isinstance(item, dict) and _str(item.get("number")):
            helplines.append(f"{_str(item.get('name')) or 'Helpline'}: {_str(item.get('number'))}")
            helpline_sources.extend(_str(s) for s in _as_list(item.get("source_ids")) if _str(s))
    if helplines:
        add("Helplines", "; ".join(helplines), helpline_sources)
    if not passages:
        add("Summary", title, first_source, " ; ".join(keywords)[:600])
    return passages


# Display translations of titles, summaries and section headings live in
# data/kb/i18n/<lang>.json (a leading "_" is also accepted). They are shown in
# the app only; retrieval and the model always use the English entry.
I18N_DIR = "i18n"
_I18N_HEADER_KEYS = {"language", "review", "headings", "entries", "note"}


def _infer_kind(path: Path) -> str:
    parent = path.parent.name.lower()
    if parent.startswith("scheme"):
        return "scheme"
    return "health"


class KnowledgeBase:
    def __init__(
        self,
        kb_dir: Path,
        embedder: E5Embedder | Any | None,
        cache_dir: Path | None = None,
        rescan_interval_s: float = 3.0,
    ) -> None:
        self.kb_dir = Path(kb_dir)
        self.embedder = embedder
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.rescan_interval_s = rescan_interval_s
        self._lock = threading.RLock()
        self._signature: tuple = ()
        self._last_scan = 0.0
        self.entries: dict[str, dict] = {}
        self.passages: list[Passage] = []
        self._vectors: np.ndarray | None = None
        self._bm25 = None
        self.version = 0
        self.skipped_files: list[str] = []
        self._file_passages_cache: list[tuple[str, list[Passage]]] = []
        self._i18n_cache: dict[str, tuple[tuple, dict]] = {}

    # ------------------------------------------------------------ loading
    def _files(self) -> list[Path]:
        if not self.kb_dir.exists():
            return []
        i18n_root = self.kb_dir / I18N_DIR
        return sorted(
            p
            for p in self.kb_dir.rglob("*.json")
            if p.is_file() and not p.name.startswith("_") and i18n_root not in p.parents
        )

    def _scan_signature(self) -> tuple:
        sig = []
        for path in self._files():
            try:
                st = path.stat()
                sig.append((str(path), st.st_mtime_ns, st.st_size))
            except OSError:
                continue
        return tuple(sig)

    def refresh(self, force: bool = False, embed: bool = True) -> bool:
        """Reload if any KB file changed. Returns True when the index was rebuilt."""
        now = time.monotonic()
        if not force and now - self._last_scan < self.rescan_interval_s and self.version:
            return False
        with self._lock:
            self._last_scan = now
            signature = self._scan_signature()
            if not force and signature == self._signature and self.version:
                if embed and self._vectors is None and self.passages and self.embedder is not None:
                    self._build_vectors(self._file_passages_cache)
                return False
            self._rebuild(signature, embed)
            return True

    def _rebuild(self, signature: tuple, embed: bool) -> None:
        entries: dict[str, dict] = {}
        file_passages: list[tuple[str, list[Passage]]] = []
        skipped: list[str] = []
        for path in self._files():
            try:
                raw = path.read_bytes()
                data = json.loads(raw.decode("utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                skipped.append(path.name)
                continue
            items = data if isinstance(data, list) else [data]
            file_items: list[Passage] = []
            for idx, entry in enumerate(items):
                if not isinstance(entry, dict):
                    continue
                entry = dict(entry)
                entry.setdefault("id", path.stem if len(items) == 1 else f"{path.stem}-{idx}")
                entry["id"] = _str(entry["id"]) or path.stem
                if not _str(entry.get("kind")):
                    entry["kind"] = _infer_kind(path)
                if entry["id"] in entries:
                    entry["id"] = f"{entry['id']}-{path.parent.name}"
                entries[entry["id"]] = entry
                file_items.extend(chunk_entry(entry))
            digest = hashlib.sha256(raw).hexdigest()[:20]
            file_passages.append((digest, file_items))
        passages = [p for _, items in file_passages for p in items]
        self.entries = entries
        self.passages = passages
        self.skipped_files = skipped
        self._file_passages_cache = file_passages
        self._signature = signature
        self._bm25 = None
        if passages:
            try:
                from rank_bm25 import BM25Okapi

                self._bm25 = BM25Okapi([p.tokens or ["_"] for p in passages])
            except Exception:  # noqa: BLE001
                log.warning("BM25 index could not be built")
        self._vectors = None
        if embed and self.embedder is not None and passages:
            self._build_vectors(file_passages)
        self.version += 1
        log.info("knowledge base: %d entries, %d passages, %d skipped files", len(entries), len(passages),
                 len(skipped))

    def _cache_path(self, digest: str) -> Path | None:
        if not self.cache_dir:
            return None
        model = getattr(self.embedder, "model_name", "embedder").replace("/", "_")
        return self.cache_dir / f"emb-{model}-v{CHUNKER_VERSION}-{digest}.npy"

    def _build_vectors(self, file_passages: list[tuple[str, list[Passage]]]) -> None:
        blocks: list[np.ndarray] = []
        try:
            for digest, items in file_passages:
                if not items:
                    continue
                cache = self._cache_path(digest)
                vectors = None
                if cache and cache.exists():
                    try:
                        vectors = np.load(cache)
                        if vectors.shape[0] != len(items):
                            vectors = None
                    except (OSError, ValueError):
                        vectors = None
                if vectors is None:
                    vectors = self.embedder.encode_passages([p.embed_text for p in items])
                    if cache:
                        try:
                            cache.parent.mkdir(parents=True, exist_ok=True)
                            np.save(cache, vectors)
                        except OSError:
                            pass
                blocks.append(np.asarray(vectors, dtype=np.float32))
            self._vectors = np.vstack(blocks) if blocks else None
        except Exception:  # noqa: BLE001 - dense retrieval is optional; BM25 still works
            log.warning("passage embedding failed; using keyword retrieval only")
            self._vectors = None

    # ------------------------------------------------------------ queries
    def scheme_names(self) -> list[str]:
        names: list[str] = []
        for entry in self.entries.values():
            if _str(entry.get("kind")) != "scheme":
                continue
            for keyword in entry_keywords(entry):
                tokens = keyword.lower().split()
                if tokens and not any(t in GENERIC_SCHEME_WORDS for t in tokens) and len(keyword) >= 4:
                    names.append(keyword)
        return names

    def i18n_pack(self, language: str | None) -> dict:
        """The display-translation pack for a language ({} for English or when missing)."""
        if not language or language == "en" or not language.isalpha() or len(language) > 5:
            return {}
        root = self.kb_dir / I18N_DIR
        path = next((p for p in (root / f"{language}.json", root / f"_{language}.json") if p.is_file()), None)
        if path is None:
            return {}
        try:
            st = path.stat()
        except OSError:
            return {}
        key = (str(path), st.st_mtime_ns, st.st_size)
        cached = self._i18n_cache.get(language)
        if cached and cached[0] == key:
            return cached[1]
        try:
            data = json.loads(path.read_bytes().decode("utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            log.warning("knowledge base translation pack %s could not be read", path.name)
            data = {}
        if not isinstance(data, dict):
            data = {}
        entries = data.get("entries")
        if not isinstance(entries, dict):
            entries = {k: v for k, v in data.items() if k not in _I18N_HEADER_KEYS and isinstance(v, dict)}
        headings = data.get("headings") if isinstance(data.get("headings"), dict) else {}
        pack = {
            "review": _str(data.get("review")),
            "headings": {_str(k): _str(v) for k, v in headings.items() if _str(k) and _str(v)},
            "entries": {k: v for k, v in entries.items() if isinstance(v, dict)},
        }
        self._i18n_cache[language] = (key, pack)
        return pack

    def _translated(self, entry: dict, language: str | None) -> tuple[str, str, bool, str]:
        """(title, summary, translated, review note) for an entry in a language."""
        title = _str(entry.get("title")) or _str(entry.get("id"))
        summary = _str(entry.get("summary"))
        if not language or language == "en":
            return title, summary, False, ""
        found: dict = {}
        review = ""
        inline = entry.get("translations")
        if isinstance(inline, dict) and isinstance(inline.get(language), dict):
            found = inline[language]
        else:
            pack = self.i18n_pack(language)
            found = pack.get("entries", {}).get(_str(entry.get("id"))) or {}
            review = pack.get("review", "")
        t_title, t_summary = _str(found.get("title")), _str(found.get("summary"))
        if not t_title and not t_summary:
            return title, summary, False, ""
        return t_title or title, t_summary or summary, True, review

    def list(self, kind: str | None = None, language: str | None = None) -> list[dict]:
        self.refresh(embed=False)
        items = []
        for entry in self.entries.values():
            entry_kind = _str(entry.get("kind"))
            if kind and entry_kind != kind:
                continue
            title, summary, translated, _ = self._translated(entry, language)
            item = {
                "id": entry["id"],
                "kind": entry_kind,
                "title": title,
                "summary": summary,
                "jurisdiction": _str(entry.get("jurisdiction")),
                "translated": translated,
            }
            if translated:
                item["original_title"] = _str(entry.get("title")) or entry["id"]
            items.append(item)
        items.sort(key=lambda item: item["title"].lower())
        return items

    def get(self, entry_id: str) -> dict | None:
        self.refresh(embed=False)
        return self.entries.get(entry_id)

    def localised(self, entry_id: str, language: str | None = None) -> dict | None:
        """The full entry with its title, summary and section headings in `language`
        when a translation exists. Section text, red flags and helplines stay English."""
        entry = self.get(entry_id)
        if entry is None:
            return None
        out = dict(entry)
        out.pop("translations", None)
        title, summary, translated, review = self._translated(entry, language)
        out["translated"] = translated
        if translated:
            out["original_title"] = _str(entry.get("title")) or entry_id
            out["title"] = title
            if summary:
                out["summary"] = summary
            out["display_language"] = language
            out["text_language"] = "en"
            if review:
                out["translation_note"] = review
        headings = self.i18n_pack(language).get("headings", {}) if language and language != "en" else {}
        if headings:
            sections = []
            for section in _as_list(entry.get("sections")):
                if isinstance(section, dict):
                    heading = _str(section.get("heading"))
                    section = dict(section)
                    if heading and headings.get(heading):
                        section["heading"] = headings[heading]
                        section["original_heading"] = heading
                sections.append(section)
            out["sections"] = sections
        return out

    def source_for(self, entry_id: str, source_ids: list[str] | None = None) -> dict:
        entry = self.entries.get(entry_id) or {}
        sources = [s for s in _as_list(entry.get("sources")) if isinstance(s, dict)]
        chosen = None
        for sid in source_ids or []:
            chosen = next((s for s in sources if _str(s.get("id")) == sid), None)
            if chosen:
                break
        chosen = chosen or (sources[0] if sources else {})
        return {
            "id": entry_id,
            "title": _str(entry.get("title")) or entry_id,
            "publisher": _str(chosen.get("publisher")),
            "url": _str(chosen.get("url")),
        }

    def retrieve(
        self,
        query: str,
        language: str = "en",
        k: int = 4,
        dense_threshold: float | None = None,
        max_per_entry: int = 3,
    ) -> list[Retrieved]:
        self.refresh()
        passages = self.passages
        if not passages or not query.strip():
            return []
        if dense_threshold is None:
            dense_threshold = 0.82 if language == "en" else 0.79
        n = len(passages)
        dense = np.zeros(n, dtype=np.float32)
        dense_rank: list[int] = []
        if self._vectors is not None and self.embedder is not None and self._vectors.shape[0] == n:
            try:
                q = self.embedder.encode_queries([query])[0]
                dense = self._vectors @ q
                dense_rank = list(np.argsort(-dense))
            except Exception:  # noqa: BLE001
                log.warning("query embedding failed; keyword retrieval only")
        bm25 = np.zeros(n, dtype=np.float32)
        bm25_rank: list[int] = []
        if self._bm25 is not None:
            tokens = search_tokens(query)
            if tokens:
                bm25 = np.asarray(self._bm25.get_scores(tokens), dtype=np.float32)
                bm25_rank = [int(i) for i in np.argsort(-bm25) if bm25[i] > 0]
        fused = np.zeros(n, dtype=np.float64)
        for rank, idx in enumerate(dense_rank):
            fused[idx] += 1.0 / (60 + rank)
        for rank, idx in enumerate(bm25_rank):
            fused[idx] += 1.0 / (60 + rank)
        states = mentioned_states(query)
        for idx in range(n):
            if fused[idx] > 0:
                entry = self.entries.get(passages[idx].entry_id) or {}
                fused[idx] *= jurisdiction_weight(_str(entry.get("jurisdiction")), language, states)
        order = [int(i) for i in np.argsort(-fused) if fused[i] > 0]
        bm25_max = float(bm25.max()) if n else 0.0
        results: list[Retrieved] = []
        per_entry: dict[str, int] = {}
        for idx in order:
            passage = passages[idx]
            if per_entry.get(passage.entry_id, 0) >= max_per_entry:
                continue
            d = float(dense[idx])
            b = float(bm25[idx])
            # keyword-only mode (no dense vectors): trust the top BM25 hits; otherwise require a strong score
            strong_keyword = bm25_max > 0 and b >= 0.7 * bm25_max and (b >= 3.0 or not dense_rank)
            relevant = d >= dense_threshold or (strong_keyword and (d >= dense_threshold - 0.05 or not dense_rank))
            results.append(Retrieved(passage=passage, score=float(fused[idx]), dense=d, bm25=b, relevant=relevant))
            per_entry[passage.entry_id] = per_entry.get(passage.entry_id, 0) + 1
            if len(results) >= k:
                break
        return results

    @property
    def dense_ready(self) -> bool:
        return self._vectors is not None and self._vectors.shape[0] == len(self.passages)

    def warmup(self) -> None:
        self.refresh(force=True)
