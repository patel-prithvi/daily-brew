"""Unit tests for the in-memory LRU+TTL ResponseCache in response_cache.py."""

import pytest

from response_cache import ResponseCache, is_cache_eligible, normalize_question


def test_cache_hit_and_miss_and_normalization() -> None:
    """Verify hit/miss behavior and conservative case/whitespace normalization."""
    cache = ResponseCache()
    q1 = "How should I store cold brew?"
    q2 = "   how   should   i   store   cold   brew?  "

    assert cache.get(q1, "gemini-3.5-flash-lite", "kb1", "v1") is None
    assert cache.set(q1, "Refrigerate at 2-6°C.", "gemini-3.5-flash-lite", "kb1", "v1") is True

    assert cache.get(q2, "gemini-3.5-flash-lite", "kb1", "v1") == "Refrigerate at 2-6°C."
    assert cache.stats() == {"size": 1, "hits": 1, "misses": 1}


def test_different_numeric_values_remain_distinct() -> None:
    """Verify different numbers produce distinct cache keys."""
    cache = ResponseCache()
    cache.set("How much caffeine in 200 ml?", "150 mg", "m", "kb1", "v1")

    assert cache.get("How much caffeine in 200 ml?", "m", "kb1", "v1") == "150 mg"
    assert cache.get("How much caffeine in 400 ml?", "m", "kb1", "v1") is None


def test_negation_is_preserved() -> None:
    """Verify negation words are preserved in normalization and keys stay distinct."""
    assert normalize_question("  Do NOT  use hot water? ") == "do not use hot water?"

    cache = ResponseCache()
    cache.set("Can you use cold water?", "Yes.", "m", "kb1", "v1")
    assert cache.get("Can you not use cold water?", "m", "kb1", "v1") is None


def test_ttl_expiration_with_mocked_time() -> None:
    """Verify entries expire after ttl_seconds using mocked clock."""
    now = [100.0]
    cache = ResponseCache(ttl_seconds=60.0, time_fn=lambda: now[0])

    cache.set("How to brew instant coffee?", "Use 150-200 ml hot water.", "m", "kb1", "v1")
    now[0] = 159.0
    assert cache.get("How to brew instant coffee?", "m", "kb1", "v1") == "Use 150-200 ml hot water."

    now[0] = 160.0
    assert cache.get("How to brew instant coffee?", "m", "kb1", "v1") is None
    assert cache.stats()["size"] == 0


def test_capacity_and_lru_eviction() -> None:
    """Verify LRU eviction when max_size is reached and recency refresh on get()."""
    now = [0.0]
    cache = ResponseCache(max_size=2, ttl_seconds=3600.0, time_fn=lambda: now[0])

    cache.set("Q1?", "A1", "m", "kb1", "v1")
    cache.set("Q2?", "A2", "m", "kb1", "v1")
    # Access Q1 so Q2 becomes least recently used
    assert cache.get("Q1?", "m", "kb1", "v1") == "A1"

    cache.set("Q3?", "A3", "m", "kb1", "v1")
    assert cache.get("Q2?", "m", "kb1", "v1") is None
    assert cache.get("Q1?", "m", "kb1", "v1") == "A1"
    assert cache.get("Q3?", "m", "kb1", "v1") == "A3"


def test_model_kb_and_prompt_version_invalidation() -> None:
    """Verify changing model, kb_hash, or prompt_version causes a cache miss."""
    cache = ResponseCache()
    q = "How to make cold brew at home?"
    cache.set(q, "1:8 ratio for 12-16 hours.", "model-a", "kb-hash-1", "v1")

    assert cache.get(q, "model-b", "kb-hash-1", "v1") is None
    assert cache.get(q, "model-a", "kb-hash-2", "v1") is None
    assert cache.get(q, "model-a", "kb-hash-1", "v2") is None
    assert cache.get(q, "model-a", "kb-hash-1", "v1") == "1:8 ratio for 12-16 hours."


@pytest.mark.parametrize(
    "question",
    [
        "Is cold brew safe during pregnancy?",
        "I have high blood pressure, can I drink coffee?",
        "Where is my order?",
        "Check my order DB-12345",
        "Call me at +91 98765 43210 about coffee",
        "Email me at user@example.com",
        "I want a refund for my damaged bottle",
        "What is the price of Classic Cold Brew 6-pack?",
        "Can I use two promo codes?",
        "₹800 ke order par delivery charge kitna lagega?",
        "How to brew coffee? And how to store beans?",
    ],
)
def test_ineligible_questions_are_never_cached(question: str) -> None:
    """Verify medical, personal, PII, refund, pricing, and multi-question inputs are excluded."""
    cache = ResponseCache()
    assert is_cache_eligible(question, "Some answer.") is False
    assert cache.set(question, "Some answer.", "m", "kb1", "v1") is False
    assert cache.get(question, "m", "kb1", "v1") is None
    assert cache.stats() == {"size": 0, "hits": 0, "misses": 0}


def test_uncertain_or_empty_answers_are_not_cached() -> None:
    """Verify empty or uncertain fallback responses are never stored."""
    cache = ResponseCache()
    q = "Do you sell decaffeinated coffee?"

    assert cache.set(q, "", "m", "kb1", "v1") is False
    assert cache.set(q, "I am not sure about that. Would you like support?", "m", "kb1", "v1") is False
    assert cache.stats()["size"] == 0


def test_clear_resets_entries_and_stats() -> None:
    """Verify clear() empties the cache and resets hit/miss counters."""
    cache = ResponseCache()
    cache.set("How to store beans?", "Airtight container.", "m", "kb1", "v1")
    cache.get("How to store beans?", "m", "kb1", "v1")
    cache.get("How to brew pour-over?", "m", "kb1", "v1")
    assert cache.stats() == {"size": 1, "hits": 1, "misses": 1}

    cache.clear()
    assert cache.stats() == {"size": 0, "hits": 0, "misses": 0}
    assert cache.get("How to store beans?", "m", "kb1", "v1") is None
