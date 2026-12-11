"""Support ticket API endpoints."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.routes.orders import get_db
from backend.services.tickets import get_ticket_detail, list_tickets

logger = logging.getLogger(__name__)

MAX_TICKET_ID_LENGTH = 64

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.get("")
def get_tickets(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    status: Literal["open", "closed", "all"] = Query(
        "open", description="Filter by ticket status: open, closed, or all"
    ),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    """Return paginated support tickets enriched with customer and latest-order info."""
    try:
        return list_tickets(conn, status=status, page=page, page_size=page_size)
    except (sqlite3.Error, OSError) as exc:
        logger.exception("Database query failed while listing tickets")
        raise HTTPException(
            status_code=503,
            detail="Database is currently unavailable.",
        ) from exc


@router.get("/{ticket_id}")
def get_ticket(
    ticket_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    """Return a single support ticket by ID."""
    normalized = ticket_id.strip()
    if not normalized:
        raise HTTPException(
            status_code=422,
            detail="Ticket ID must not be blank.",
        )
    if len(normalized) > MAX_TICKET_ID_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=f"Ticket ID must not exceed {MAX_TICKET_ID_LENGTH} characters.",
        )

    try:
        ticket = get_ticket_detail(conn, normalized)
    except (sqlite3.Error, OSError) as exc:
        logger.exception("Database query failed while fetching ticket detail")
        raise HTTPException(
            status_code=503,
            detail="Database is currently unavailable.",
        ) from exc

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found.",
        )

    return ticket
