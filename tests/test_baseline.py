"""Unit tests for baseline.py using mocked Gemini API responses."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

import baseline


def _mock_response(
    text: str | None = "Once opened, finish within 7 days.",
    prompt_tokens: int | None = 1017,
    candidate_tokens: int | None = 27,
    thoughts_tokens: int | None = None,
    include_usage: bool = True,
    include_thoughts_attr: bool = True,
) -> SimpleNamespace:
    """Build a minimal mocked Gemini generate_content response."""
    if include_usage:
        usage_kwargs: dict[str, int | None] = {
            "prompt_token_count": prompt_tokens,
            "candidates_token_count": candidate_tokens,
        }
        if include_thoughts_attr:
            usage_kwargs["thoughts_token_count"] = thoughts_tokens
        usage = SimpleNamespace(**usage_kwargs)
    else:
        usage = None
    return SimpleNamespace(text=text, usage_metadata=usage)


def test_load_kb_includes_all_20_entries() -> None:
    """Verify load_kb() loads all 20 knowledge base entries."""
    kb_text = baseline.load_kb()

    for idx in range(1, 21):
        assert f"id: kb-{idx:03d}" in kb_text


def test_call_llm_returns_answer_and_token_counts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify call_llm() returns response text and mocked usage token counts."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = _mock_response(
        text="Test answer",
        prompt_tokens=950,
        candidate_tokens=18,
    )

    with patch("baseline.genai.Client", return_value=mock_client) as client_cls:
        answer_text, tok_in, tok_out = baseline.call_llm("sys prompt", "user q")

    client_cls.assert_called_once_with(api_key="fake-test-key")
    mock_client.models.generate_content.assert_called_once()
    call_kwargs = mock_client.models.generate_content.call_args.kwargs
    assert call_kwargs["model"] == "gemini-3.5-flash-lite"
    assert call_kwargs["contents"] == "user q"
    assert call_kwargs["config"].system_instruction == "sys prompt"

    assert answer_text == "Test answer"
    assert tok_in == 950
    assert tok_out == 18


def test_answer_returns_five_required_fields_and_full_kb_in_system_instruction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify answer() returns all 5 fields and sends all 20 KB entries."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = _mock_response(
        text="Finish within 7 days.",
        prompt_tokens=1017,
        candidate_tokens=12,
    )

    with patch("baseline.genai.Client", return_value=mock_client):
        result = baseline.answer("How long does cold brew last after opening?")

    assert set(result.keys()) == {
        "question",
        "answer",
        "input_tokens",
        "output_tokens",
        "latency_s",
    }
    assert result["question"] == "How long does cold brew last after opening?"
    assert result["answer"] == "Finish within 7 days."
    assert result["input_tokens"] == 1017
    assert result["output_tokens"] == 12
    assert isinstance(result["latency_s"], float)

    call_kwargs = mock_client.models.generate_content.call_args.kwargs
    system_instruction = call_kwargs["config"].system_instruction
    for idx in range(1, 21):
        assert f"id: kb-{idx:03d}" in system_instruction


def test_missing_api_credentials_raises_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify missing GEMINI_API_KEY raises RuntimeError without calling API."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with patch("baseline.genai.Client") as client_cls:
        with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
            baseline.call_llm("sys", "question")

    client_cls.assert_not_called()


@pytest.mark.parametrize(
    "response",
    [
        _mock_response(include_usage=False),
        _mock_response(prompt_tokens=None, candidate_tokens=10),
        _mock_response(prompt_tokens=100, candidate_tokens=None),
    ],
)
def test_missing_usage_metadata_or_tokens_raises_error(
    monkeypatch: pytest.MonkeyPatch,
    response: SimpleNamespace,
) -> None:
    """Verify missing usage_metadata or token counts raise instead of defaulting to 0."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = response

    with patch("baseline.genai.Client", return_value=mock_client):
        with pytest.raises(RuntimeError, match="usage_metadata"):
            baseline.call_llm("sys", "question")


def test_api_error_does_not_expose_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify API errors redact the API key from the raised exception."""
    secret_key = "super-secret-gemini-key-xyz"
    monkeypatch.setenv("GEMINI_API_KEY", secret_key)

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = RuntimeError(
        f"Request failed with key={secret_key}"
    )

    with patch("baseline.genai.Client", return_value=mock_client):
        with pytest.raises(RuntimeError) as exc_info:
            baseline.call_llm("sys", "question")

    message = str(exc_info.value)
    assert secret_key not in message
    assert "[REDACTED]" in message


@pytest.mark.parametrize(
    ("candidate_tokens", "thoughts_tokens", "include_thoughts_attr", "expected_out"),
    [
        (18, 7, True, 25),
        (18, None, True, 18),
        (18, None, False, 18),
        (18, 0, True, 18),
    ],
)
def test_call_llm_output_tokens_include_thoughts_when_present(
    monkeypatch: pytest.MonkeyPatch,
    candidate_tokens: int,
    thoughts_tokens: int | None,
    include_thoughts_attr: bool,
    expected_out: int,
) -> None:
    """Verify output_tokens equals candidates_token_count + thoughts_token_count (or 0 if absent/None)."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = _mock_response(
        text="Test answer",
        prompt_tokens=950,
        candidate_tokens=candidate_tokens,
        thoughts_tokens=thoughts_tokens,
        include_thoughts_attr=include_thoughts_attr,
    )

    with patch("baseline.genai.Client", return_value=mock_client):
        _, tok_in, tok_out = baseline.call_llm("sys prompt", "user q")

    assert tok_in == 950
    assert tok_out == expected_out


class _FakeApiError(Exception):
    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code


def test_call_llm_retries_503_with_bounded_backoff_and_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify temporary 503 errors retry up to 3 times with 5, 10, 20s backoff."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    err_503 = _FakeApiError("503 UNAVAILABLE: high demand", code=503)
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [
        err_503,
        err_503,
        err_503,
        _mock_response(text="Recovered", prompt_tokens=100, candidate_tokens=5),
    ]

    with (
        patch("baseline.genai.Client", return_value=mock_client),
        patch("baseline.time.sleep") as mock_sleep,
    ):
        text, tok_in, tok_out = baseline.call_llm("sys", "q")

    assert text == "Recovered"
    assert (tok_in, tok_out) == (100, 5)
    assert mock_client.models.generate_content.call_count == 4
    assert [c.args[0] for c in mock_sleep.call_args_list] == [5, 10, 20]


def test_call_llm_stops_after_three_503_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify 503 errors fail after 1 initial attempt + 3 retries."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    err_503 = _FakeApiError("503 UNAVAILABLE", code=503)
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = err_503

    with (
        patch("baseline.genai.Client", return_value=mock_client),
        patch("baseline.time.sleep") as mock_sleep,
        pytest.raises(RuntimeError, match="503 UNAVAILABLE"),
    ):
        baseline.call_llm("sys", "q")

    assert mock_client.models.generate_content.call_count == 4
    assert [c.args[0] for c in mock_sleep.call_args_list] == [5, 10, 20]


@pytest.mark.parametrize(
    "exc",
    [
        _FakeApiError("401 UNAUTHENTICATED", code=401),
        _FakeApiError("400 INVALID_ARGUMENT", code=400),
        _FakeApiError("429 RESOURCE_EXHAUSTED", code=429),
    ],
)
def test_call_llm_does_not_retry_permanent_errors(
    monkeypatch: pytest.MonkeyPatch,
    exc: Exception,
) -> None:
    """Verify auth, invalid request, and permanent quota errors are never retried."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = exc

    with (
        patch("baseline.genai.Client", return_value=mock_client),
        patch("baseline.time.sleep") as mock_sleep,
        pytest.raises(RuntimeError, match="Gemini API request failed"),
    ):
        baseline.call_llm("sys", "q")

    assert mock_client.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()


def test_answer_latency_includes_retry_wait_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify measured latency includes backoff sleep time during retries."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    clock = [100.0]

    def fake_time() -> float:
        return clock[0]

    def fake_sleep(seconds: float) -> None:
        clock[0] += seconds

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [
        _FakeApiError("503 UNAVAILABLE", code=503),
        _mock_response(text="OK", prompt_tokens=100, candidate_tokens=5),
    ]

    with (
        patch("baseline.genai.Client", return_value=mock_client),
        patch("baseline.time.time", side_effect=fake_time),
        patch("baseline.time.sleep", side_effect=fake_sleep),
    ):
        result = baseline.answer("Test question?")

    assert result["latency_s"] == 5.0


def test_run_benchmark_checkpoints_and_resumes_only_when_config_matches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify incremental partial checkpoints, resume, and config mismatch reset."""
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    q_file = tmp_path / "questions.txt"
    q_file.write_text("Q1?\nQ2?\nQ3?\n", encoding="utf-8")
    out_file = tmp_path / "results.json"
    partial_file = tmp_path / "results.partial.json"

    calls: list[str] = []

    def fake_answer_interrupt(q: str) -> dict:
        calls.append(q)
        if q == "Q2?":
            raise RuntimeError("Simulated interruption")
        return {
            "question": q,
            "answer": f"A:{q}",
            "input_tokens": 1000,
            "output_tokens": 10,
            "latency_s": 0.5,
        }

    with (
        patch("baseline.answer", side_effect=fake_answer_interrupt),
        pytest.raises(RuntimeError, match="Simulated interruption"),
    ):
        baseline.run_benchmark(str(q_file), str(out_file), str(partial_file))

    assert calls == ["Q1?", "Q2?"]
    assert partial_file.exists()
    assert not out_file.exists()

    # Resume from valid checkpoint: only Q2? and Q3? should run
    calls.clear()

    def fake_answer_ok(q: str) -> dict:
        calls.append(q)
        return {
            "question": q,
            "answer": f"A:{q}",
            "input_tokens": 1000,
            "output_tokens": 10,
            "latency_s": 0.5,
        }

    with patch("baseline.answer", side_effect=fake_answer_ok):
        results = baseline.run_benchmark(str(q_file), str(out_file), str(partial_file))

    assert calls == ["Q2?", "Q3?"]
    assert len(results) == 3
    assert out_file.exists()
    assert len(json.loads(out_file.read_text(encoding="utf-8"))) == 3

    # Mismatched model invalidates checkpoint and reruns all questions
    calls.clear()
    out_file.unlink()
    monkeypatch.setenv("GEMINI_MODEL", "other-model")
    with patch("baseline.answer", side_effect=fake_answer_ok):
        results = baseline.run_benchmark(str(q_file), str(out_file), str(partial_file))

    assert calls == ["Q1?", "Q2?", "Q3?"]
    assert len(results) == 3
