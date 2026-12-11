"""Unit tests for the standalone BM25 retrieval engine in retrieval.py."""

from unittest.mock import patch

from rank_bm25 import BM25Okapi

import retrieval


def test_load_documents_loads_all_20_entries() -> None:
    """Verify load_documents() loads all 20 KB files with id, topic, and text."""
    docs = retrieval.load_documents()

    assert len(docs) == 20
    assert [doc["id"] for doc in docs] == [f"kb-{i:03d}" for i in range(1, 21)]
    for doc in docs:
        assert set(doc.keys()) == {"id", "topic", "text"}
        assert doc["topic"]
        assert doc["text"]


def test_tokenize_normalizes_and_removes_stopwords() -> None:
    """Verify tokenize() lowercases, keeps words/numbers, and strips stopwords."""
    tokens = retrieval.tokenize("Keep Cold Brew at 2–6°C! What is the price: ₹540?")

    assert "keep" in tokens
    assert "cold" in tokens
    assert "brew" in tokens
    assert "2" in tokens
    assert "6" in tokens
    assert "540" in tokens
    assert "price" in tokens
    for stopword in ("at", "what", "is", "the"):
        assert stopword not in tokens
    assert retrieval.tokenize("") == []


def test_build_index_returns_bm25_and_is_reused(monkeypatch) -> None:
    """Verify build_index() returns BM25Okapi and retrieve() reuses the cached index."""
    monkeypatch.setattr(retrieval, "_CACHED_INDEX", None)
    monkeypatch.setattr(retrieval, "_CACHED_DOCUMENTS", None)

    with patch("retrieval.build_index", wraps=retrieval.build_index) as spy_build:
        index = retrieval.build_index()
        assert isinstance(index, BM25Okapi)
        assert spy_build.call_count == 1

        retrieval.retrieve("cold brew storage")
        retrieval.retrieve("caffeine content")
        # First retrieve() builds the cached index once; second reuses it.
        assert spy_build.call_count == 2


def test_retrieve_cold_brew_storage() -> None:
    """Verify cold brew storage queries retrieve kb-001 and kb-010."""
    results = retrieval.retrieve("cold brew refrigerated storage after opening")

    assert results
    ids = [r["id"] for r in results]
    assert "kb-001" in ids
    assert results[0]["id"] == "kb-001"
    assert all(r["score"] > 0 for r in results)


def test_retrieve_coffee_preparation() -> None:
    """Verify coffee preparation queries retrieve relevant brewing entries."""
    results = retrieval.retrieve("How to prepare instant coffee with hot water or milk?")

    assert results
    assert results[0]["id"] == "kb-007"
    assert results[0]["topic"] == "brewing"


def test_retrieve_caffeine_information() -> None:
    """Verify caffeine queries retrieve kb-005."""
    results = retrieval.retrieve("How much caffeine is in a 200 ml cold brew bottle?")

    assert results
    ids = [r["id"] for r in results]
    assert "kb-005" in ids
    assert results[0]["topic"] == "caffeine"


def test_retrieve_product_pricing() -> None:
    """Verify product pricing queries retrieve the matching product entry."""
    results = retrieval.retrieve("What is the price of 250 g roasted coffee beans?")

    assert results
    assert results[0]["id"] == "kb-013"
    assert results[0]["topic"] == "products"


def test_retrieve_empty_and_unrelated_queries_return_empty() -> None:
    """Verify empty, whitespace, stopword-only, and unrelated queries return []."""
    assert retrieval.retrieve("") == []
    assert retrieval.retrieve("   ") == []
    assert retrieval.retrieve("the and or is") == []
    assert retrieval.retrieve("cricket tournament stadium score") == []


def test_retrieve_respects_top_k_and_deterministic_ordering(monkeypatch) -> None:
    """Verify top_k limits results, drops <= 0 scores, and breaks ties deterministically."""
    docs = [
        {"id": "kb-003", "topic": "t", "text": "coffee"},
        {"id": "kb-001", "topic": "t", "text": "coffee"},
        {"id": "kb-002", "topic": "t", "text": "coffee"},
        {"id": "kb-004", "topic": "t", "text": "unrelated"},
    ]

    class _FakeIndex:
        def get_scores(self, _tokens: list[str]) -> list[float]:
            return [1.5, 1.5, 1.5, 0.0]

    monkeypatch.setattr(retrieval, "_CACHED_DOCUMENTS", docs)
    monkeypatch.setattr(retrieval, "_CACHED_INDEX", _FakeIndex())

    results_top2 = retrieval.retrieve("coffee", top_k=2)
    assert [r["id"] for r in results_top2] == ["kb-001", "kb-002"]

    results_all = retrieval.retrieve("coffee", top_k=5)
    assert [r["id"] for r in results_all] == ["kb-001", "kb-002", "kb-003"]
    assert retrieval.retrieve("coffee", top_k=0) == []


def test_expand_query_preserves_numbers_and_avoids_duplicates() -> None:
    """Verify expand_query() preserves numbers, expands synonyms, and deduplicates."""
    expanded = retrieval.expand_query("750 rs delivery charge delivery")

    assert "750" in expanded
    assert "shipping" in expanded
    assert "charge" in expanded
    assert "price" in expanded
    assert len(expanded) == len(set(expanded))


def test_expand_query_handles_multi_word_phrases() -> None:
    """Verify multi-word English and Hinglish phrases expand cleanly."""
    hinglish_refund = retrieval.expand_query("paisa wapas kab tak milega")
    assert "refund" in hinglish_refund
    assert "refunds" in hinglish_refund
    assert "days" in hinglish_refund

    shelf_life = retrieval.expand_query("What is the shelf life?")
    assert "storage" in shelf_life
    assert "days" in shelf_life


def test_retrieve_english_synonym_matching() -> None:
    """Verify English synonyms retrieve the expected KB entries."""
    promo_results = retrieval.retrieve("Can I combine two promo codes?")
    assert promo_results
    assert promo_results[0]["id"] == "kb-016"

    damaged_results = retrieval.retrieve("My bottle arrived broken with a leak")
    assert damaged_results
    assert damaged_results[0]["id"] == "kb-018"


def test_retrieve_hinglish_brewing_question() -> None:
    """Verify Hinglish brewing queries retrieve preparation instructions."""
    results = retrieval.retrieve("Instant coffee ghar pe kaise banana hai?")

    assert results
    assert results[0]["id"] == "kb-007"
    assert results[0]["topic"] == "brewing"


def test_retrieve_hinglish_shipping_charge_question() -> None:
    """Verify Hinglish shipping-charge queries retrieve kb-015."""
    results = retrieval.retrieve("750 rs ke order par delivery charge kitna lagega?")

    assert results
    assert results[0]["id"] == "kb-015"
    assert results[0]["topic"] == "offers"


def test_retrieve_hinglish_refund_question() -> None:
    """Verify Hinglish refund queries retrieve kb-020."""
    results = retrieval.retrieve("Order cancel karne par paisa wapas kab tak aayega?")

    assert results
    ids = [r["id"] for r in results]
    assert "kb-020" in ids
    assert results[0]["id"] == "kb-020"


def test_is_medical_query_detects_health_and_safety_concerns() -> None:
    """Verify is_medical_query() detects pregnancy, heart, BP, medication, and Hinglish medical queries."""
    assert retrieval.is_medical_query("Can I drink coffee during pregnancy or breastfeeding?")
    assert retrieval.is_medical_query("I have a heart condition and take daily medication.")
    assert retrieval.is_medical_query("Is cold brew okay if I have high blood pressure?")
    assert retrieval.is_medical_query("Diabetes aur BP ki dawai ke saath coffee peena safe hai?")
    assert retrieval.is_medical_query("How much caffeine is safe to drink with allergies?")


def test_is_medical_query_does_not_flag_ordinary_caffeine_or_non_medical() -> None:
    """Verify ordinary caffeine info and non-medical queries are not flagged as medical."""
    assert not retrieval.is_medical_query("How much caffeine is in one bottle of cold brew?")
    assert not retrieval.is_medical_query("Compare caffeine in cold brew and instant coffee.")
    assert not retrieval.is_medical_query("Does cold brew contain added sugar?")
    assert not retrieval.is_medical_query("Where is my order?")


def test_retrieve_medical_prioritizes_kb003_without_duplicates_and_respects_top_k() -> None:
    """Verify medical queries put kb-003 first, include relevant entries, and obey top_k."""
    bp_results = retrieval.retrieve("Can someone with high blood pressure drink cold brew?", top_k=3)
    assert bp_results
    assert bp_results[0]["id"] == "kb-003"
    assert len(bp_results) <= 3
    assert len({r["id"] for r in bp_results}) == len(bp_results)

    # Top-k=1 returns only kb-003
    top1 = retrieval.retrieve("Is coffee safe during pregnancy?", top_k=1)
    assert [r["id"] for r in top1] == ["kb-003"]

    # Even when kb-003 matches BM25 directly (e.g. medication/heart), it must not duplicate
    heart_results = retrieval.retrieve(
        "I have a heart condition and take medication, is coffee safe?", top_k=3
    )
    ids = [r["id"] for r in heart_results]
    assert ids[0] == "kb-003"
    assert ids.count("kb-003") == 1
    assert len(ids) <= 3


def test_retrieve_mixed_medical_and_order_status_question() -> None:
    """Verify mixed medical + order queries prioritize kb-003 while also retrieving order info."""
    results = retrieval.retrieve(
        "Where is my order tracking and is cold brew safe with thyroid medication?",
        top_k=3,
    )

    ids = [r["id"] for r in results]
    assert ids[0] == "kb-003"
    assert len(ids) <= 3
    assert any(doc_id in ids for doc_id in ("kb-019", "kb-004"))


