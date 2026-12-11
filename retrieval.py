"""Standalone BM25 retrieval engine for the Daily Brew knowledge base."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi

KB_DIR = Path(__file__).resolve().parent / "kb"

STOPWORDS = frozenset(
    {
        "a",
        "about",
        "after",
        "all",
        "am",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "because",
        "been",
        "before",
        "being",
        "below",
        "between",
        "both",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "doing",
        "down",
        "during",
        "each",
        "few",
        "for",
        "from",
        "further",
        "had",
        "has",
        "have",
        "having",
        "he",
        "her",
        "here",
        "hers",
        "herself",
        "him",
        "himself",
        "his",
        "how",
        "i",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "itself",
        "just",
        "me",
        "might",
        "more",
        "most",
        "must",
        "my",
        "myself",
        "no",
        "nor",
        "not",
        "now",
        "of",
        "off",
        "on",
        "once",
        "only",
        "or",
        "other",
        "our",
        "ours",
        "ourselves",
        "out",
        "over",
        "own",
        "same",
        "shall",
        "she",
        "should",
        "so",
        "some",
        "such",
        "than",
        "that",
        "the",
        "their",
        "theirs",
        "them",
        "themselves",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "to",
        "too",
        "under",
        "until",
        "up",
        "very",
        "was",
        "we",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "whom",
        "why",
        "will",
        "with",
        "would",
        "you",
        "your",
        "yours",
        "yourself",
        "yourselves",
    }
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# General English and Roman Hindi phrases/terms indicating medical or health concerns.
MEDICAL_PHRASES: frozenset[str] = frozenset(
    {
        "blood pressure",
        "blood sugar",
        "sugar patient",
        "sugar level",
        "sugar ki bimari",
        "heart condition",
        "heart disease",
        "heart problem",
        "chest pain",
        "dil ki bimari",
        "side effect",
        "side effects",
        "allergic reaction",
        "acid reflux",
        "health condition",
        "medical condition",
        "medical advice",
        "safe to drink",
        "safely drink",
        "safe amount",
        "safe limit",
        "medically safe",
        "peena safe",
        "pi sakte",
        "pee sakte",
        "doodh pilana",
        "consult doctor",
    }
)

MEDICAL_TERMS: frozenset[str] = frozenset(
    {
        "pregnant",
        "pregnancy",
        "breastfeeding",
        "breastfeed",
        "lactating",
        "nursing",
        "garbhvati",
        "garbhavastha",
        "heart",
        "cardiac",
        "hypertension",
        "palpitations",
        "bp",
        "diabetes",
        "diabetic",
        "thyroid",
        "kidney",
        "liver",
        "ulcer",
        "gastritis",
        "asthma",
        "migraine",
        "medication",
        "medications",
        "medicine",
        "medicines",
        "meds",
        "drug",
        "drugs",
        "prescription",
        "tablet",
        "tablets",
        "dawai",
        "dawa",
        "dawaiyan",
        "goli",
        "doctor",
        "physician",
        "medical",
        "allergy",
        "allergic",
        "nausea",
        "dizziness",
        "insomnia",
        "anxiety",
        "acidity",
        "bimari",
        "rog",
        "illness",
        "disease",
        "nuksan",
        "harmful",
        "safely",
    }
)

# Lightweight multi-word phrase synonyms (English & Hinglish) mapped to KB terms.
PHRASE_SYNONYMS: dict[str, tuple[str, ...]] = {
    "shelf life": ("storage", "days", "weeks", "best", "before"),
    "kitne din": ("days", "weeks"),
    "delivery charge": ("shipping", "charge"),
    "shipping fee": ("shipping", "charge"),
    "money back": ("refund", "refunds"),
    "paisa wapas": ("refund", "refunds"),
    "paise wapas": ("refund", "refunds"),
    "kab tak": ("days", "time"),
    "promo code": ("promotional", "discount", "code"),
    "coupon code": ("promotional", "discount", "code"),
    "discount code": ("promotional", "discount", "code"),
    "order tracking": ("tracking", "order"),
    "track order": ("tracking", "order"),
}

# Lightweight single-token synonyms (English & Hinglish) mapped to KB terms.
TOKEN_SYNONYMS: dict[str, tuple[str, ...]] = {
    # Brewing & preparation
    "make": ("prepare", "brewing"),
    "brew": ("brewing", "prepare"),
    "recipe": ("prepare", "brewing", "mix"),
    "instructions": ("prepare", "brewing"),
    "banaye": ("prepare", "make"),
    "banana": ("prepare", "make"),
    "banao": ("prepare", "make"),
    # Storage & shelf life
    "keep": ("store", "storage"),
    "preserve": ("store", "storage"),
    "refrigerator": ("refrigerated", "fridge"),
    "fridge": ("refrigerated",),
    "expire": ("best", "before", "days"),
    "expiry": ("best", "before", "days"),
    "last": ("days", "weeks"),
    "rakhna": ("store", "storage"),
    "rakhe": ("store", "storage"),
    # Product pricing
    "cost": ("price", "mrp"),
    "costs": ("price", "priced"),
    "pricing": ("price", "mrp"),
    "rate": ("price", "mrp"),
    "keemat": ("price", "mrp"),
    "kimat": ("price", "mrp"),
    "daam": ("price", "mrp"),
    "kitna": ("price", "charge"),
    "kitni": ("price", "charge"),
    "kitne": ("price", "charge"),
    "rupees": ("price",),
    "rs": ("price",),
    # Shipping & delivery
    "delivery": ("shipping",),
    "shipping": ("delivery",),
    "fee": ("charge",),
    "fees": ("charge",),
    "charges": ("charge",),
    "lagega": ("charge",),
    "lagta": ("charge",),
    # Refunds & cancellations
    "refund": ("refunds",),
    "refunds": ("refund",),
    "cancel": ("cancellation",),
    "cancelled": ("cancellation", "cancel"),
    "canceled": ("cancellation", "cancel"),
    "wapas": ("refund",),
    # Damaged or leaking products
    "broken": ("damaged",),
    "defective": ("damaged",),
    "cracked": ("damaged",),
    "kharab": ("damaged",),
    "toota": ("damaged",),
    "leak": ("leaking",),
    "leaked": ("leaking",),
    "spilled": ("leaking",),
    "wrong": ("incorrect",),
    "photo": ("photographs",),
    "photos": ("photographs",),
    "picture": ("photographs",),
    "pictures": ("photographs",),
    # Discounts & promotional codes
    "promo": ("promotional", "discount"),
    "coupon": ("promotional", "discount", "code"),
    "voucher": ("promotional", "discount", "code"),
    "offer": ("offers", "discount"),
    "combine": ("applied",),
    "stack": ("applied",),
    # Order tracking
    "track": ("tracking",),
    "status": ("tracking", "order"),
    "delayed": ("delays", "delivery"),
    "late": ("delays", "delivery"),
    "kahan": ("tracking", "status"),
}

_CACHED_INDEX: BM25Okapi | None = None
_CACHED_DOCUMENTS: list[dict[str, str]] | None = None
_CACHED_KB_HASH: str | None = None


def _parse_kb_file(path: Path) -> dict[str, str]:
    """Parse a single KB file into id, topic, and text fields."""
    entry: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        entry[key.strip()] = value.strip()
    return {
        "id": entry["id"],
        "topic": entry["topic"],
        "text": entry["text"],
    }


def load_documents(kb_dir: str | Path | None = None) -> list[dict[str, str]]:
    """Load all knowledge base entries with their ID, topic, and text."""
    directory = Path(kb_dir) if kb_dir is not None else KB_DIR
    return [_parse_kb_file(path) for path in sorted(directory.glob("*.txt"))]


def tokenize(text: str) -> list[str]:
    """Normalize lowercase text and tokenize words/numbers, removing stopwords."""
    if not text:
        return []
    tokens = _TOKEN_RE.findall(text.lower())
    return [tok for tok in tokens if tok not in STOPWORDS]


def expand_query(query: str | list[str]) -> list[str]:
    """Expand meaningful query tokens with lightweight English and Hinglish synonyms.

    Preserves original meaningful tokens (including numbers), matches multi-word
    phrases before single-token expansion, and avoids duplicate tokens.
    """
    if isinstance(query, str):
        if not query.strip():
            return []
        raw_tokens = _TOKEN_RE.findall(query.lower())
        base_tokens = [tok for tok in raw_tokens if tok not in STOPWORDS]
    else:
        raw_tokens = [tok.lower() for tok in query if tok]
        base_tokens = [tok for tok in raw_tokens if tok not in STOPWORDS]

    if not base_tokens:
        return []

    expanded: list[str] = []
    seen: set[str] = set()

    def _add(token: str) -> None:
        if token not in seen:
            seen.add(token)
            expanded.append(token)

    for tok in base_tokens:
        _add(tok)

    for i in range(len(raw_tokens) - 1):
        phrase = f"{raw_tokens[i]} {raw_tokens[i + 1]}"
        for syn in PHRASE_SYNONYMS.get(phrase, ()):
            _add(syn)

    for tok in base_tokens:
        for syn in TOKEN_SYNONYMS.get(tok, ()):
            _add(syn)

    return expanded


def build_index(documents: list[dict[str, str]] | None = None) -> BM25Okapi:
    """Build a reusable BM25Okapi index over the knowledge base documents."""
    docs = documents if documents is not None else load_documents()
    corpus = [tokenize(f"{doc['topic']} {doc['text']}") for doc in docs]
    return BM25Okapi(corpus)


def get_kb_hash(kb_dir: str | Path | None = None) -> str:
    """Compute a SHA-256 hash of all knowledge base files for cache/index freshness."""
    directory = Path(kb_dir) if kb_dir is not None else KB_DIR
    hasher = hashlib.sha256()
    for path in sorted(directory.glob("*.txt")):
        hasher.update(path.name.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(path.read_bytes())
        hasher.update(b"\0")
    return hasher.hexdigest()


def _get_cached_index() -> tuple[BM25Okapi, list[dict[str, str]]]:
    """Return the cached (BM25Okapi, documents) pair, rebuilding if KB files changed."""
    global _CACHED_INDEX, _CACHED_DOCUMENTS, _CACHED_KB_HASH
    if _CACHED_INDEX is None or _CACHED_DOCUMENTS is None:
        _CACHED_KB_HASH = get_kb_hash()
        _CACHED_DOCUMENTS = load_documents()
        _CACHED_INDEX = build_index(_CACHED_DOCUMENTS)
    elif _CACHED_KB_HASH is not None:
        current_hash = get_kb_hash()
        if current_hash != _CACHED_KB_HASH:
            _CACHED_KB_HASH = current_hash
            _CACHED_DOCUMENTS = load_documents()
            _CACHED_INDEX = build_index(_CACHED_DOCUMENTS)
    return _CACHED_INDEX, _CACHED_DOCUMENTS


def is_medical_query(question: str) -> bool:
    """Detect medical, health, pregnancy, or safe-consumption queries."""
    if not question or not question.strip():
        return False

    raw_tokens = _TOKEN_RE.findall(question.lower())
    if not raw_tokens:
        return False

    token_set = set(raw_tokens)
    if token_set & MEDICAL_TERMS:
        return True

    for size in (2, 3):
        for i in range(len(raw_tokens) - size + 1):
            phrase = " ".join(raw_tokens[i : i + size])
            if phrase in MEDICAL_PHRASES:
                return True

    if "safe" in token_set and (
        token_set
        & {"caffeine", "coffee", "brew", "drink", "cup", "cups", "bottle", "bottles", "peena", "pi"}
    ):
        return True

    return False


def retrieve(question: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Return up to top_k relevant KB documents with positive BM25 scores.

    For detected medical queries, kb-003 (health-safety) is always included
    and prioritized first while preserving top_k and avoiding duplicates.
    """
    if not question or not question.strip() or top_k <= 0:
        return []

    medical = is_medical_query(question)
    query_tokens = expand_query(question)
    if not query_tokens and not medical:
        return []

    index, documents = _get_cached_index()
    scores = index.get_scores(query_tokens) if query_tokens else [0.0] * len(documents)

    scored_docs = [
        (float(score), doc)
        for doc, score in zip(documents, scores)
        if score > 0
    ]
    # Deterministic tie-breaking: highest score first, then ascending document ID.
    scored_docs.sort(key=lambda item: (-item[0], item[1]["id"]))

    if not medical:
        return [
            {
                "id": doc["id"],
                "topic": doc["topic"],
                "text": doc["text"],
                "score": score,
            }
            for score, doc in scored_docs[:top_k]
        ]

    results: list[dict[str, Any]] = []
    for score, doc in zip(scores, documents):
        if doc["id"] == "kb-003":
            results.append(
                {
                    "id": doc["id"],
                    "topic": doc["topic"],
                    "text": doc["text"],
                    "score": float(score),
                }
            )
            break

    for score, doc in scored_docs:
        if len(results) >= top_k:
            break
        if doc["id"] == "kb-003":
            continue
        results.append(
            {
                "id": doc["id"],
                "topic": doc["topic"],
                "text": doc["text"],
                "score": score,
            }
        )

    # For mixed medical + order-status queries, ensure an order-status policy
    # document (kb-004 or kb-019) is also present within the top_k limit.
    order_cues = {"order", "package", "parcel", "shipment", "tracking", "track", "status", "shipped"}
    if top_k >= 2 and (set(_TOKEN_RE.findall(question.lower())) & order_cues):
        if not any(r["id"] in ("kb-004", "kb-019") for r in results):
            order_candidates = [
                (float(score), doc)
                for score, doc in zip(scores, documents)
                if doc["id"] in ("kb-004", "kb-019")
            ]
            if order_candidates:
                order_candidates.sort(key=lambda item: (-item[0], item[1]["id"]))
                best_score, best_doc = order_candidates[0]
                entry = {
                    "id": best_doc["id"],
                    "topic": best_doc["topic"],
                    "text": best_doc["text"],
                    "score": best_score,
                }
                if len(results) < top_k:
                    results.append(entry)
                else:
                    results[-1] = entry

    return results[:top_k]
