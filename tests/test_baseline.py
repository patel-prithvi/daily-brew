"""Unit tests for baseline.py using mocked Gemini API responses."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

import baseline


def _mock_response(
    text: str | None = "Once opened, finish within 7 days.",
    prompt_tokens: int | None = 1017,
    candidate_tokens: int | None = 27,
    include_usage: bool = True,
) -> SimpleNamespace:
    """Build a minimal mocked Gemini generate_content response."""
    usage = (
        SimpleNamespace(
            prompt_token_count=prompt_tokens,
            candidates_token_count=candidate_tokens,
        )
        if include_usage
        else None
    )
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
