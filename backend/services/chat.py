"""Stateless Brew Buddy chat service wrapping optimized.answer()."""

from __future__ import annotations

import threading
from typing import Any

import optimized
from response_cache import ResponseCache
from small_talk import compute_action_meta_for_result, resolve_support_handoff


class ThreadSafeResponseCache:
    """Thread-safe wrapper around ResponseCache for concurrent FastAPI requests.

    Only short in-memory cache operations acquire the lock; external LLM calls
    in optimized.answer() execute completely outside the lock.
    """

    def __init__(
        self,
        max_size: int = optimized.CACHE_MAX_SIZE,
        ttl_seconds: float = optimized.CACHE_TTL_SECONDS,
    ) -> None:
        self._cache = ResponseCache(max_size=max_size, ttl_seconds=ttl_seconds)
        self._lock = threading.Lock()

    def get(
        self,
        question: str,
        model: str,
        kb_hash: str,
        prompt_version: str,
    ) -> str | None:
        """Thread-safe cache lookup."""
        with self._lock:
            return self._cache.get(question, model, kb_hash, prompt_version)

    def set(
        self,
        question: str,
        answer: str,
        model: str,
        kb_hash: str,
        prompt_version: str,
    ) -> bool:
        """Thread-safe cache insertion."""
        with self._lock:
            return self._cache.set(question, answer, model, kb_hash, prompt_version)

    def clear(self) -> None:
        """Thread-safe cache reset."""
        with self._lock:
            self._cache.clear()

    def stats(self) -> dict[str, int]:
        """Thread-safe cache statistics."""
        with self._lock:
            return self._cache.stats()


class ChatConfigurationError(Exception):
    """Raised when required LLM configuration is missing."""


class ChatUpstreamUnavailableError(Exception):
    """Raised when the upstream LLM provider is temporarily unavailable (503)."""


class ChatUpstreamError(Exception):
    """Raised when the upstream LLM provider returns a non-retryable error."""


_SHARED_CHAT_CACHE = ThreadSafeResponseCache()


def get_shared_chat_cache() -> ThreadSafeResponseCache:
    """Return the shared API-level thread-safe ResponseCache instance."""
    return _SHARED_CHAT_CACHE


def _classify_runtime_error(exc: RuntimeError) -> Exception:
    """Map baseline/optimized RuntimeError messages to safe domain exceptions."""
    msg = str(exc)
    upper = msg.upper()
    if "GEMINI_API_KEY" in upper or "GEMINI_MODEL" in upper or "NOT SET IN THE ENVIRONMENT" in upper:
        return ChatConfigurationError("Brew Buddy AI service is not configured.")
    if "503" in upper or "UNAVAILABLE" in upper:
        return ChatUpstreamUnavailableError(
            "Brew Buddy AI service is temporarily unavailable."
        )
    if "GEMINI API" in upper:
        return ChatUpstreamError("Brew Buddy AI service encountered an upstream error.")
    return exc


def ask_brew_buddy(
    question: str,
    cache: ThreadSafeResponseCache | None = None,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run optimized.answer() using the shared thread-safe cache and safe error mapping."""
    active_cache = cache if cache is not None else _SHARED_CHAT_CACHE
    try:
        result = optimized.answer(question, cache=active_cache, history=history)
    except RuntimeError as exc:
        mapped = _classify_runtime_error(exc)
        if mapped is exc:
            raise
        raise mapped from None

    if result.get("route") == "support_handoff":
        handoff = resolve_support_handoff(question, history)
        if handoff and handoff.action_meta is not None:
            result = {**result, "action_meta": handoff.action_meta}
    else:
        action_meta = compute_action_meta_for_result(result)
        if action_meta is not None:
            result = {**result, "action_meta": action_meta}

    return result
