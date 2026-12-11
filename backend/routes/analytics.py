"""AI performance analytics API endpoint."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend.services.analytics import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_OPTIMIZED_PATH,
    DEFAULT_QUESTIONS_PATH,
    AnalyticsDataError,
    get_analytics,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def get_analytics_paths() -> tuple[Path, Path, Path]:
    """Return benchmark file paths (overridable in automated tests)."""
    return DEFAULT_BASELINE_PATH, DEFAULT_OPTIMIZED_PATH, DEFAULT_QUESTIONS_PATH


@router.get("")
def read_analytics(
    paths: tuple[Path, Path, Path] = Depends(get_analytics_paths),
) -> dict[str, Any]:
    """Return benchmark AI performance metrics, cost estimates, and per-question comparisons."""
    baseline_path, optimized_path, questions_path = paths
    try:
        return get_analytics(
            baseline_path=baseline_path,
            optimized_path=optimized_path,
            questions_path=questions_path,
        )
    except AnalyticsDataError as exc:
        logger.warning("Analytics data validation/load failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Benchmark analytics data is currently unavailable.",
        ) from None
    except Exception:
        logger.exception("Unexpected error loading analytics")
        raise HTTPException(
            status_code=503,
            detail="Benchmark analytics data is currently unavailable.",
        ) from None
