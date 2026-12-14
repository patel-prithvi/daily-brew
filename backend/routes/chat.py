"""Stateless Brew Buddy chat API endpoint."""

from __future__ import annotations

import logging
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StrictStr, field_validator

from backend.services.chat import (
    ChatConfigurationError,
    ChatUpstreamError,
    ChatUpstreamUnavailableError,
    ask_brew_buddy,
)

logger = logging.getLogger(__name__)

MAX_QUESTION_LENGTH = 1000

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatHistoryItem(BaseModel):
    """Validated conversation history entry for POST /api/chat."""

    role: Literal["user", "assistant"]
    text: StrictStr
    action_meta: dict[str, Any] | None = None

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("History message text must not be blank.")
        if len(stripped) > MAX_QUESTION_LENGTH:
            raise ValueError(
                f"History message text must not exceed {MAX_QUESTION_LENGTH} characters."
            )
        return stripped


class ChatRequest(BaseModel):
    """Validated request body for POST /api/chat."""

    question: StrictStr
    history: list[ChatHistoryItem] | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Question must not be empty or whitespace-only.")
        if len(stripped) > MAX_QUESTION_LENGTH:
            raise ValueError(
                f"Question must not exceed {MAX_QUESTION_LENGTH} characters."
            )
        return stripped


def _sanitize_action_meta(raw: dict[str, Any] | None) -> dict[str, bool] | None:
    if not isinstance(raw, dict):
        return None
    return {
        "pending_support_offer": raw.get("pending_support_offer") is True,
        "support_accepted": raw.get("support_accepted") is True,
        "support_rejected": raw.get("support_rejected") is True,
    }


@router.post("")
def chat(payload: ChatRequest) -> dict[str, Any]:
    """Answer a customer question using the optimized Brew Buddy engine."""
    history_payload = (
        [
            {
                "role": item.role,
                "text": item.text,
                **(
                    {"action_meta": meta}
                    if (meta := _sanitize_action_meta(item.action_meta)) is not None
                    else {}
                ),
            }
            for item in payload.history
        ]
        if payload.history is not None
        else None
    )
    try:
        return ask_brew_buddy(payload.question, history=history_payload)
    except ChatConfigurationError as exc:
        logger.warning("Chat configuration error: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Brew Buddy AI service is not configured.",
        ) from None
    except ChatUpstreamUnavailableError as exc:
        logger.warning("Chat upstream unavailable: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Brew Buddy AI service is temporarily unavailable.",
        ) from None
    except ChatUpstreamError as exc:
        logger.warning("Chat upstream provider error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Brew Buddy AI service encountered an upstream error.",
        ) from None
    except Exception:
        logger.exception("Unexpected internal error in POST /api/chat")
        raise HTTPException(
            status_code=500,
            detail="An unexpected internal error occurred.",
        ) from None
