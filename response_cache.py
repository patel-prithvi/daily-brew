"""Lightweight, safe, in-memory LRU+TTL response cache for Brew Buddy."""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import OrderedDict
from collections.abc import Callable

from retrieval import is_medical_query
from routing import is_order_status_query

_WHITESPACE_RE = re.compile(r"\s+")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{8,}\d)")
_ORDER_ID_RE = re.compile(
    r"(?:#\s*[a-z0-9-]{3,}|\b(?:ord|db|order)[-#:\s]*[a-z0-9]*\d[a-z0-9-]*\b|\b[a-z]{1,4}-\d{3,}\b)",
    re.IGNORECASE,
)

_PERSONAL_PHRASES: tuple[str, ...] = (
    "my ",
    "mera ",
    "meri ",
    "mere ",
    "i ordered",
    "i received",
    "i have ",
    "my order",
    "my account",
    "my address",
)

_EXCLUDED_TOPICS: frozenset[str] = frozenset(
    {
        # Refunds, cancellations & complaints
        "refund",
        "refunds",
        "cancel",
        "cancellation",
        "cancelled",
        "canceled",
        "paisa",
        "paise",
        "wapas",
        "damaged",
        "damage",
        "leaking",
        "leak",
        "leaked",
        "broken",
        "cracked",
        "spilled",
        "missing",
        "incorrect",
        "wrong",
        "complaint",
        "ridiculous",
        "terrible",
        "worst",
        "kharab",
        "toota",
        # Time-sensitive offers, pricing & delivery charges
        "offer",
        "offers",
        "discount",
        "promo",
        "promotional",
        "coupon",
        "voucher",
        "code",
        "codes",
        "sale",
        "deal",
        "price",
        "priced",
        "mrp",
        "cost",
        "costs",
        "keemat",
        "kimat",
        "charge",
        "charges",
        "fee",
        "fees",
        "shipping",
        "delivery",
        "rs",
        "rupees",
    }
)

_UNCERTAIN_ANSWER_MARKERS: tuple[str, ...] = (
    "not sure",
    "don't know",
    "do not know",
    "cannot confirm",
    "unable to",
    "unavailable",
    "error",
    "failed",
)


def normalize_question(question: str) -> str:
    """Normalize case and whitespace while preserving numbers, negation, and punctuation."""
    if not isinstance(question, str):
        return ""
    return _WHITESPACE_RE.sub(" ", question.strip().lower())


def make_cache_key(
    question: str,
    model: str,
    kb_hash: str,
    prompt_version: str,
) -> str:
    """Build a deterministic cache key from normalized question, model, KB hash, and prompt version."""
    payload = json.dumps(
        [normalize_question(question), model, kb_hash, prompt_version],
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def is_cache_eligible(question: str, answer: str | None = None) -> bool:
    """Return True only for general, non-personal, stable product/prep questions and valid answers."""
    if not isinstance(question, str) or not question.strip():
        return False

    if is_medical_query(question) or is_order_status_query(question):
        return False

    # Reject emails, phone numbers, and order IDs
    if _EMAIL_RE.search(question) or _PHONE_RE.search(question) or _ORDER_ID_RE.search(question):
        return False

    normalized = normalize_question(question)

    # Reject ambiguous multi-question inputs
    if normalized.count("?") > 1:
        return False

    # Reject personal or customer-specific phrasing
    padded = f" {normalized} "
    if any(f" {phrase}" in padded for phrase in _PERSONAL_PHRASES):
        return False

    # Reject currency symbol or excluded time-sensitive / complaint terms
    if "₹" in normalized:
        return False

    tokens = set(re.findall(r"[a-z0-9]+", normalized))
    if tokens & _EXCLUDED_TOPICS:
        return False

    if answer is not None:
        if not isinstance(answer, str) or not answer.strip():
            return False
        answer_lower = answer.lower()
        if any(marker in answer_lower for marker in _UNCERTAIN_ANSWER_MARKERS):
            return False

    return True


class ResponseCache:
    """In-memory LRU + TTL cache storing only eligible answer strings (no token counts)."""

    def __init__(
        self,
        max_size: int = 256,
        ttl_seconds: float = 3600.0,
        time_fn: Callable[[], float] | None = None,
    ) -> None:
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._time_fn = time_fn or time.monotonic
        self._entries: OrderedDict[str, tuple[str, float]] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(
        self,
        question: str,
        model: str,
        kb_hash: str,
        prompt_version: str,
    ) -> str | None:
        """Retrieve a cached answer if eligible and unexpired, updating LRU and hit/miss stats."""
        if self.max_size <= 0 or self.ttl_seconds <= 0 or not is_cache_eligible(question):
            return None

        key = make_cache_key(question, model, kb_hash, prompt_version)
        entry = self._entries.get(key)
        if entry is None:
            self.misses += 1
            return None

        answer, expires_at = entry
        if self._time_fn() >= expires_at:
            del self._entries[key]
            self.misses += 1
            return None

        self._entries.move_to_end(key)
        self.hits += 1
        return answer

    def set(
        self,
        question: str,
        answer: str,
        model: str,
        kb_hash: str,
        prompt_version: str,
    ) -> bool:
        """Store an eligible answer with TTL and LRU eviction. Returns True if cached."""
        if (
            self.max_size <= 0
            or self.ttl_seconds <= 0
            or not is_cache_eligible(question, answer)
        ):
            return False

        key = make_cache_key(question, model, kb_hash, prompt_version)
        expires_at = self._time_fn() + self.ttl_seconds

        if key in self._entries:
            self._entries.move_to_end(key)
        self._entries[key] = (answer, expires_at)

        while len(self._entries) > self.max_size:
            self._entries.popitem(last=False)

        return True

    def clear(self) -> None:
        """Clear all cached entries and reset hit/miss statistics."""
        self._entries.clear()
        self.hits = 0
        self.misses = 0

    def stats(self) -> dict[str, int]:
        """Return cache size, hit count, and miss count."""
        return {
            "size": len(self._entries),
            "hits": self.hits,
            "misses": self.misses,
        }
