"""Support ticket service using parameterized, batched SQLite queries."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

from backend.config import DELAY_CUTOFF_STR, REFERENCE_TIMESTAMP_STR
from backend.services.replies import generate_suggested_reply

VALID_TICKET_STATUSES = ("open", "closed", "all")

ORDER_COLUMNS = (
    "order_id, customer_phone, created_at, shipped_at, "
    "status, courier, awb, pincode, items, total"
)


def _is_order_delayed(row: sqlite3.Row) -> bool:
    """Return True if the order is shipped and older than the 7-day cutoff."""
    return (
        row["status"] == "shipped"
        and row["shipped_at"] is not None
        and row["shipped_at"] < DELAY_CUTOFF_STR
    )


def _row_to_latest_order(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """Convert an order row into a latest_order payload with is_delayed."""
    if row is None:
        return None
    return {
        "order_id": row["order_id"],
        "customer_phone": row["customer_phone"],
        "created_at": row["created_at"],
        "shipped_at": row["shipped_at"],
        "status": row["status"],
        "courier": row["courier"],
        "awb": row["awb"],
        "pincode": row["pincode"],
        "items": row["items"],
        "total": row["total"],
        "is_delayed": _is_order_delayed(row),
    }


def _build_ticket_payload(
    row: sqlite3.Row,
    open_ticket_count: int,
    latest_order: dict[str, Any] | None,
) -> dict[str, Any]:
    """Assemble the consistent ticket JSON structure."""
    return {
        "ticket_id": row["ticket_id"],
        "customer_phone": row["customer_phone"],
        "customer_name": row["customer_name"],
        "created_at": row["created_at"],
        "channel": row["channel"],
        "message": row["message"],
        "status": row["status"],
        "open_ticket_count": open_ticket_count,
        "has_multiple_open_tickets": open_ticket_count > 1,
        "latest_order": latest_order,
        "suggested_reply": generate_suggested_reply(
            customer_name=row["customer_name"],
            ticket_message=row["message"],
            latest_order=latest_order,
        ),
    }


def _fetch_open_ticket_counts(
    conn: sqlite3.Connection,
    customer_phones: list[str],
) -> dict[str, int]:
    """Batch-fetch open ticket counts for the given customer phones."""
    if not customer_phones:
        return {}
    placeholders = ", ".join("?" for _ in customer_phones)
    rows = conn.execute(
        f"""
        SELECT customer_phone, COUNT(*) AS open_count
        FROM tickets
        WHERE status = 'open' AND customer_phone IN ({placeholders})
        GROUP BY customer_phone
        """,
        customer_phones,
    ).fetchall()
    return {row["customer_phone"]: int(row["open_count"]) for row in rows}


def _fetch_latest_orders(
    conn: sqlite3.Connection,
    customer_phones: list[str],
) -> dict[str, dict[str, Any]]:
    """Batch-fetch the latest order (created_at DESC, order_id ASC) per customer."""
    if not customer_phones:
        return {}
    placeholders = ", ".join("?" for _ in customer_phones)
    rows = conn.execute(
        f"""
        SELECT {ORDER_COLUMNS}
        FROM (
            SELECT
                {ORDER_COLUMNS},
                ROW_NUMBER() OVER (
                    PARTITION BY customer_phone
                    ORDER BY created_at DESC, order_id ASC
                ) AS rn
            FROM orders
            WHERE customer_phone IN ({placeholders})
        )
        WHERE rn = 1
        """,
        customer_phones,
    ).fetchall()
    return {
        row["customer_phone"]: order_dict
        for row in rows
        if (order_dict := _row_to_latest_order(row)) is not None
    }


def list_tickets(
    conn: sqlite3.Connection,
    status: str = "open",
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    """List paginated support tickets enriched with customer, open count, and latest order."""
    if status not in VALID_TICKET_STATUSES:
        raise ValueError(f"Invalid ticket status: {status!r}")
    if page < 1:
        raise ValueError("page must be a positive integer.")
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be between 1 and 100.")

    if status == "all":
        total_tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    else:
        total_tickets = conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE status = ?",
            (status,),
        ).fetchone()[0]

    total_pages = math.ceil(total_tickets / page_size) if total_tickets > 0 else 0
    offset = (page - 1) * page_size

    if status == "all":
        ticket_rows = conn.execute(
            """
            SELECT
                t.ticket_id,
                t.customer_phone,
                c.customer_name,
                t.created_at,
                t.channel,
                t.message,
                t.status
            FROM tickets AS t
            JOIN customers AS c ON c.customer_phone = t.customer_phone
            ORDER BY t.created_at DESC, t.ticket_id ASC
            LIMIT ? OFFSET ?
            """,
            (page_size, offset),
        ).fetchall()
    else:
        ticket_rows = conn.execute(
            """
            SELECT
                t.ticket_id,
                t.customer_phone,
                c.customer_name,
                t.created_at,
                t.channel,
                t.message,
                t.status
            FROM tickets AS t
            JOIN customers AS c ON c.customer_phone = t.customer_phone
            WHERE t.status = ?
            ORDER BY t.created_at DESC, t.ticket_id ASC
            LIMIT ? OFFSET ?
            """,
            (status, page_size, offset),
        ).fetchall()

    customer_phones = list(dict.fromkeys(row["customer_phone"] for row in ticket_rows))
    open_counts = _fetch_open_ticket_counts(conn, customer_phones)
    latest_orders = _fetch_latest_orders(conn, customer_phones)

    tickets = [
        _build_ticket_payload(
            row=row,
            open_ticket_count=open_counts.get(row["customer_phone"], 0),
            latest_order=latest_orders.get(row["customer_phone"]),
        )
        for row in ticket_rows
    ]

    return {
        "as_of": REFERENCE_TIMESTAMP_STR,
        "status": status,
        "total_tickets": total_tickets,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "tickets": tickets,
    }


def get_ticket_detail(
    conn: sqlite3.Connection,
    ticket_id: str,
) -> dict[str, Any] | None:
    """Fetch a single support ticket by normalized ID with open count and latest order."""
    normalized = ticket_id.strip().upper()
    if not normalized:
        raise ValueError("ticket_id must not be blank.")

    row = conn.execute(
        """
        SELECT
            t.ticket_id,
            t.customer_phone,
            c.customer_name,
            t.created_at,
            t.channel,
            t.message,
            t.status
        FROM tickets AS t
        JOIN customers AS c ON c.customer_phone = t.customer_phone
        WHERE t.ticket_id = ?
        """,
        (normalized,),
    ).fetchone()

    if row is None:
        return None

    customer_phone = row["customer_phone"]
    open_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE status = 'open' AND customer_phone = ?
        """,
        (customer_phone,),
    ).fetchone()[0]

    latest_order_row = conn.execute(
        f"""
        SELECT {ORDER_COLUMNS}
        FROM orders
        WHERE customer_phone = ?
        ORDER BY created_at DESC, order_id ASC
        LIMIT 1
        """,
        (customer_phone,),
    ).fetchone()

    return _build_ticket_payload(
        row=row,
        open_ticket_count=int(open_count),
        latest_order=_row_to_latest_order(latest_order_row),
    )
