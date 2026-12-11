"""Unit tests for optimized.py using mocked LLM calls."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

import optimized
from response_cache import ResponseCache


def test_only_retrieved_kb_entries_are_sent_to_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify answer() sends only retrieved KB entries (not all 20) to call_llm()."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cache = ResponseCache()

    captured: dict[str, str] = {}

    def fake_call_llm(system: str, user: str) -> tuple[str, int, int]:
        captured["system"] = system
        captured["user"] = user
        return "Keep cold brew refrigerated at 2-6°C and finish within 7 days.", 180, 15

    with patch("optimized.call_llm", side_effect=fake_call_llm) as mock_llm:
        result = optimized.answer(
            "How long does cold brew last after opening?", cache=cache
        )

    mock_llm.assert_called_once()
    assert set(result.keys()) == optimized.REQUIRED_RESULT_KEYS
    assert result["route"] == "bm25_llm"
    assert result["input_tokens"] == 180
    assert result["output_tokens"] == 15
    assert result["cache_hit"] is False
    assert 1 <= len(result["retrieved_ids"]) <= 3
    assert "kb-001" in result["retrieved_ids"]
    # Unrelated entries like kb-020 (refunds) must not be in the system prompt
    assert "kb-020" not in captured["system"]
    assert "kb-001" in captured["system"]


def test_order_status_bypass_makes_zero_llm_calls() -> None:
    """Verify standalone order-status queries bypass the LLM with zero tokens."""
    cache = ResponseCache()

    with patch("optimized.call_llm") as mock_llm:
        result = optimized.answer("Where is my package?", cache=cache)

    mock_llm.assert_not_called()
    assert set(result.keys()) == optimized.REQUIRED_RESULT_KEYS
    assert result["route"] == "order_status"
    assert result["input_tokens"] == 0
    assert result["output_tokens"] == 0
    assert result["retrieved_ids"] == []
    assert result["cache_hit"] is False
    assert "order number" in result["answer"].lower()


def test_repeated_eligible_questions_produce_cache_hits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify repeated eligible questions hit the cache and record zero tokens."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cache = ResponseCache()

    with patch(
        "optimized.call_llm", return_value=("Use 1:8 ratio.", 150, 10)
    ) as mock_llm:
        first = optimized.answer("How can I make cold brew at home?", cache=cache)
        second = optimized.answer("  how can i make cold brew at home? ", cache=cache)

    assert mock_llm.call_count == 1
    assert first["route"] == "bm25_llm"
    assert first["cache_hit"] is False
    assert first["input_tokens"] == 150
    assert first["output_tokens"] == 10

    assert second["route"] == "cache_hit"
    assert second["cache_hit"] is True
    assert second["answer"] == "Use 1:8 ratio."
    assert second["input_tokens"] == 0
    assert second["output_tokens"] == 0
    assert second["retrieved_ids"] == []


def test_medical_safety_takes_priority_and_mixed_medical_order_preserves_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify medical queries are never bypassed/cached and mixed medical+order includes both."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cache = ResponseCache()

    with patch(
        "optimized.call_llm",
        return_value=("Please consult your doctor and share your order number.", 190, 14),
    ) as mock_llm:
        result = optimized.answer(
            "Where is my order and is cold brew safe during pregnancy?", cache=cache
        )
        # Repeat same medical question: must NOT hit cache
        result2 = optimized.answer(
            "Where is my order and is cold brew safe during pregnancy?", cache=cache
        )

    assert mock_llm.call_count == 2
    assert result["route"] == "bm25_llm"
    assert result["cache_hit"] is False
    assert result["retrieved_ids"][0] == "kb-003"
    assert any(doc_id in result["retrieved_ids"] for doc_id in ("kb-004", "kb-019"))
    assert result2["cache_hit"] is False
    assert cache.stats() == {"size": 0, "hits": 0, "misses": 0}


def test_ineligible_questions_do_not_lookup_or_increment_cache_stats(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify medical, complaint, and other ineligible queries skip cache.get() and leave stats at 0."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cache = ResponseCache()

    with (
        patch.object(cache, "get", wraps=cache.get) as spy_get,
        patch("optimized.call_llm", return_value=("Handled safely.", 180, 12)),
    ):
        optimized.answer("Can I drink coffee while breastfeeding?", cache=cache)
        optimized.answer("My coffee arrived damaged! I am very disappointed.", cache=cache)
        optimized.answer("Where is my package?", cache=cache)
        optimized.answer("What is the price of Classic Cold Brew 6-pack?", cache=cache)

    spy_get.assert_not_called()
    assert cache.stats() == {"size": 0, "hits": 0, "misses": 0}


def test_mixed_intent_questions_are_not_bypassed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify mixed-intent order queries with extra clauses still route to the LLM."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cache = ResponseCache()

    with patch(
        "optimized.call_llm", return_value=("Handled via LLM.", 170, 8)
    ) as mock_llm:
        result = optimized.answer(
            "Where is my order and who won the IPL?", cache=cache
        )

    mock_llm.assert_called_once()
    assert result["route"] == "bm25_llm"


def test_empty_retrieval_produces_safe_no_context_fallback() -> None:
    """Verify off-topic queries with zero retrieved docs return no_context without LLM calls."""
    cache = ResponseCache()

    with patch("optimized.call_llm") as mock_llm:
        result = optimized.answer("Who won the IPL?", cache=cache)

    mock_llm.assert_not_called()
    assert set(result.keys()) == optimized.REQUIRED_RESULT_KEYS
    assert result["route"] == "no_context"
    assert result["input_tokens"] == 0
    assert result["output_tokens"] == 0
    assert result["retrieved_ids"] == []
    assert result["cache_hit"] is False
    assert "not sure" in result["answer"].lower()
    assert "support" in result["answer"].lower()


def test_failed_responses_are_not_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify LLM exceptions propagate and nothing is stored in the cache."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cache = ResponseCache()

    with (
        patch("optimized.call_llm", side_effect=RuntimeError("API failure")),
        pytest.raises(RuntimeError, match="API failure"),
    ):
        optimized.answer("How can I make cold brew at home?", cache=cache)

    assert cache.stats()["size"] == 0


def test_run_benchmark_checkpoints_and_validates_config(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify incremental checkpointing, resume, and config-mismatch invalidation."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    q_file = tmp_path / "questions.txt"
    q_file.write_text("Q1?\nQ2?\nQ3?\n", encoding="utf-8")
    out_file = tmp_path / "results_optimized.json"
    partial_file = tmp_path / "results_optimized.partial.json"

    calls: list[str] = []

    def fake_answer_interrupt(q: str, cache=None) -> dict:
        calls.append(q)
        if q == "Q2?":
            raise RuntimeError("Simulated interruption")
        return {
            "question": q,
            "answer": f"A:{q}",
            "input_tokens": 150,
            "output_tokens": 10,
            "latency_s": 0.2,
            "route": "bm25_llm",
            "retrieved_ids": ["kb-001"],
            "cache_hit": False,
        }

    with (
        patch("optimized.answer", side_effect=fake_answer_interrupt),
        pytest.raises(RuntimeError, match="Simulated interruption"),
    ):
        optimized.run_benchmark(str(q_file), str(out_file), str(partial_file))

    assert calls == ["Q1?", "Q2?"]
    assert partial_file.exists()
    assert not out_file.exists()

    # Resume with matching config: only Q2? and Q3? run
    calls.clear()

    def fake_answer_ok(q: str, cache=None) -> dict:
        calls.append(q)
        return {
            "question": q,
            "answer": f"A:{q}",
            "input_tokens": 150,
            "output_tokens": 10,
            "latency_s": 0.2,
            "route": "bm25_llm",
            "retrieved_ids": ["kb-001"],
            "cache_hit": False,
        }

    with patch("optimized.answer", side_effect=fake_answer_ok):
        results = optimized.run_benchmark(str(q_file), str(out_file), str(partial_file))

    assert calls == ["Q2?", "Q3?"]
    assert len(results) == 3
    assert out_file.exists()

    # Mismatched prompt/optimization config invalidates checkpoint and reruns all questions
    calls.clear()
    out_file.unlink()
    with (
        patch("optimized.get_optimization_config", return_value={"prompt_version": "changed"}),
        patch("optimized.answer", side_effect=fake_answer_ok),
    ):
        results = optimized.run_benchmark(str(q_file), str(out_file), str(partial_file))

    assert calls == ["Q1?", "Q2?", "Q3?"]
    assert len(results) == 3
