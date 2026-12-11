"""Support operations dashboard API endpoints."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend.routes.orders import get_db
from backend.services.support import get_support_summary

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/support", tags=["support"])


@router.get("/summary")
def support_summary(
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    """Return aggregated support operations KPIs from SQLite."""
    try:
        return get_support_summary(conn)
    except (sqlite3.Error, OSError) as exc:
        logger.exception("Database query failed while computing support summary")
        raise HTTPException(
            status_code=503,
            detail="Database is currently unavailable.",
        ) from exc
