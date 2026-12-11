"""Order and customer search API endpoints."""

from __future__ import annotations

from collections.abc import Iterator
import logging
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database import db_connection
from backend.services.orders import get_delayed_shipments, search_customer_orders

logger = logging.getLogger(__name__)

MAX_QUERY_LENGTH = 64

router = APIRouter(prefix="/api/orders", tags=["orders"])


def get_db() -> Iterator[sqlite3.Connection]:
    """Yield a per-request SQLite connection, overridable in tests."""
    try:
        with db_connection() as conn:
            yield conn
    except (sqlite3.Error, OSError) as exc:
        logger.exception("Database connection error")
        raise HTTPException(
            status_code=503,
            detail="Database is currently unavailable.",
        ) from exc


@router.get("/search")
def search_orders(
    q: str = Query(..., min_length=1, max_length=128, description="Phone, order ID, or AWB"),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    """Search for a customer by exact phone, order ID, or AWB and return all their orders."""
    normalized = q.strip()
    if not normalized:
        raise HTTPException(
            status_code=422,
            detail="Search query must not be blank.",
        )
    if len(normalized) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=f"Search query must not exceed {MAX_QUERY_LENGTH} characters.",
        )

    try:
        result = search_customer_orders(conn, normalized)
    except (sqlite3.Error, OSError) as exc:
        logger.exception("Database query failed during order search")
        raise HTTPException(
            status_code=503,
            detail="Database is currently unavailable.",
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No matching customer or order found.",
        )

    return result


@router.get("/delayed")
def list_delayed_shipments(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    """Return paginated delayed shipments (shipped > 7 days before reference timestamp)."""
    try:
        return get_delayed_shipments(conn, page=page, page_size=page_size)
    except (sqlite3.Error, OSError) as exc:
        logger.exception("Database query failed during delayed shipments lookup")
        raise HTTPException(
            status_code=503,
            detail="Database is currently unavailable.",
        ) from exc
