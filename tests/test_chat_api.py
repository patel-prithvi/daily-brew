"""Automated tests for POST /api/chat using mocked LLM calls."""

from __future__ import annotations

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

import optimized
from backend.main import app
from backend.services.chat import get_shared_chat_cache

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_shared_chat_cache() -> Iterator[None]:
    """Ensure the shared API-level chat cache starts clean for every test."""
    get_shared_chat_cache().clear()
    yield
    get_shared_chat_cache().clear()


def test_successful_chatbot_response_and_structure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    with patch(
        "optimized.call_llm",
        return_value=("Store cold brew in the refrigerator and consume within 7 days.", 185, 14),
    ) as mock_llm:
        res = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )

    assert res.status_code == 200
    data = res.json()
    assert set(data.keys()) == optimized.REQUIRED_RESULT_KEYS
    assert data["question"] == "How long does cold brew last after opening?"
    assert data["route"] == "bm25_llm"
    assert data["input_tokens"] == 185
    assert data["output_tokens"] == 14
    assert data["cache_hit"] is False
    assert "kb-001" in data["retrieved_ids"]
    mock_llm.assert_called_once()


def test_input_whitespace_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    with patch(
        "optimized.call_llm",
        return_value=("Store cold brew at 2-6°C.", 170, 10),
    ):
        res = client.post(
            "/api/chat",
            json={"question": "   How long does cold brew last after opening?  \n"},
        )

    assert res.status_code == 200
    assert res.json()["question"] == "How long does cold brew last after opening?"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   \t\n  "},
        {"question": 12345},
        {"question": True},
        {"question": ["hello"]},
        {"question": "a" * 1001},
    ],
)
def test_invalid_question_inputs_return_422(payload: dict[str, object]) -> None:
    res = client.post("/api/chat", json=payload)
    assert res.status_code == 422


def test_order_status_deterministic_response_uses_zero_llm_calls() -> None:
    with patch("optimized.call_llm") as mock_llm:
        res = client.post("/api/chat", json={"question": "Where is my order?"})

    assert res.status_code == 200
    data = res.json()
    assert data["route"] == "order_status"
    assert data["input_tokens"] == 0
    assert data["output_tokens"] == 0
    assert data["retrieved_ids"] == []
    assert data["cache_hit"] is False
    assert "order number" in data["answer"].lower()
    mock_llm.assert_not_called()


def test_no_context_deterministic_response_uses_zero_llm_calls() -> None:
    with patch("optimized.call_llm") as mock_llm:
        res = client.post("/api/chat", json={"question": "Who is the president of France?"})

    assert res.status_code == 200
    data = res.json()
    assert data["route"] == "no_context"
    assert data["input_tokens"] == 0
    assert data["output_tokens"] == 0
    assert data["retrieved_ids"] == []
    assert data["cache_hit"] is False
    mock_llm.assert_not_called()


def test_repeated_eligible_questions_use_shared_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    with patch(
        "optimized.call_llm",
        return_value=("Refrigerate and finish within 7 days.", 180, 12),
    ) as mock_llm:
        first = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )
        second = client.post(
            "/api/chat",
            json={"question": "  how long does cold brew last after opening? "},
        )

    assert first.status_code == 200
    assert second.status_code == 200
    assert mock_llm.call_count == 1

    d1, d2 = first.json(), second.json()
    assert d1["route"] == "bm25_llm"
    assert d1["cache_hit"] is False
    assert d2["route"] == "cache_hit"
    assert d2["cache_hit"] is True
    assert d2["answer"] == d1["answer"]
    assert d2["input_tokens"] == 0
    assert d2["output_tokens"] == 0
    assert d2["retrieved_ids"] == []


def test_medical_queries_bypass_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    with patch(
        "optimized.call_llm",
        return_value=("Please consult your doctor before consuming cold brew during pregnancy.", 190, 15),
    ) as mock_llm:
        r1 = client.post("/api/chat", json={"question": "Is cold brew safe during pregnancy?"})
        r2 = client.post("/api/chat", json={"question": "Is cold brew safe during pregnancy?"})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert mock_llm.call_count == 2
    assert r1.json()["cache_hit"] is False
    assert r2.json()["cache_hit"] is False
    assert "kb-003" in r1.json()["retrieved_ids"]


def test_missing_gemini_configuration_returns_503_without_leaking_secrets() -> None:
    with patch(
        "optimized.call_llm",
        side_effect=RuntimeError("GEMINI_API_KEY is not set in the environment."),
    ):
        res = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )

    assert res.status_code == 503
    body = res.json()
    assert body == {"detail": "Brew Buddy AI service is not configured."}
    assert "GEMINI_API_KEY" not in body["detail"]


def test_temporary_upstream_unavailability_returns_503() -> None:
    with patch(
        "optimized.call_llm",
        side_effect=RuntimeError("Gemini API request failed (ServerError): 503 UNAVAILABLE"),
    ):
        res = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )

    assert res.status_code == 503
    body = res.json()
    assert body == {"detail": "Brew Buddy AI service is temporarily unavailable."}
    assert "ServerError" not in body["detail"]


def test_other_provider_error_returns_502_without_raw_provider_text() -> None:
    with patch(
        "optimized.call_llm",
        side_effect=RuntimeError("Gemini API request failed (ClientError): secret_token_leak"),
    ):
        res = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )

    assert res.status_code == 502
    body = res.json()
    assert body == {"detail": "Brew Buddy AI service encountered an upstream error."}
    assert "secret_token_leak" not in body["detail"]
    assert "ClientError" not in body["detail"]


def test_unexpected_internal_error_returns_500_safely() -> None:
    with patch(
        "optimized.answer",
        side_effect=OSError("C:\\internal\\secret\\path\\kb.txt missing"),
    ):
        res = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )

    assert res.status_code == 500
    body = res.json()
    assert body == {"detail": "An unexpected internal error occurred."}
    assert "internal" not in body["detail"] or body["detail"] == "An unexpected internal error occurred."
    assert "C:\\" not in body["detail"]


def test_concurrent_cache_access_is_thread_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    with patch(
        "optimized.call_llm",
        return_value=("Refrigerate and finish within 7 days.", 180, 12),
    ):
        # Prime the cache once, then hammer it concurrently from multiple threads.
        prime = client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )
        assert prime.status_code == 200

        def send_request(i: int) -> dict[str, object]:
            q = (
                "How long does cold brew last after opening?"
                if i % 2 == 0
                else "  how long does cold brew last after opening? "
            )
            r = client.post("/api/chat", json={"question": q})
            assert r.status_code == 200
            return r.json()

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(send_request, range(24)))

        assert all(res["route"] == "cache_hit" and res["cache_hit"] is True for res in results)
        assert all(res["input_tokens"] == 0 and res["output_tokens"] == 0 for res in results)
