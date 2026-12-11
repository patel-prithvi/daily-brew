"""Stateless Brew Buddy chat API endpoint."""

from __future__ import annotations

import logging
from typing import Any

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


class ChatRequest(BaseModel):
    """Validated request body for POST /api/chat."""

    question: StrictStr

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


@router.post("")
def chat(payload: ChatRequest) -> dict[str, Any]:
    """Answer a customer question using the optimized Brew Buddy engine."""
    try:
        return ask_brew_buddy(payload.question)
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
