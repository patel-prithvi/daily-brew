"""Order and customer search service using parameterized SQLite queries."""

from __future__ import annotations

from datetime import datetime
import math
import sqlite3
from typing import Any

from backend.config import (
    DELAY_CUTOFF_STR,
    DELAY_THRESHOLD_DAYS,
    REFERENCE_TIMESTAMP,
    REFERENCE_TIMESTAMP_STR,
)

ORDER_COLUMNS = (
    "order_id, customer_phone, created_at, shipped_at, "
    "status, courier, awb, pincode, items, total"
)


def _row_to_order(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite order row into a JSON-serializable dictionary."""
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
    }


def _resolve_customer(
    conn: sqlite3.Connection,
    normalized_query: str,
) -> tuple[str, sqlite3.Row] | None:
    """Resolve customer and match type deterministically: phone -> order_id -> awb."""
    customer = conn.execute(
        """
        SELECT customer_phone, customer_name
        FROM customers
        WHERE customer_phone = ?
        """,
        (normalized_query,),
    ).fetchone()
    if customer is not None:
        return "phone", customer

    upper_query = normalized_query.upper()

    customer = conn.execute(
        """
        SELECT c.customer_phone, c.customer_name
        FROM orders AS o
        JOIN customers AS c ON c.customer_phone = o.customer_phone
        WHERE o.order_id = ?
        """,
        (upper_query,),
    ).fetchone()
    if customer is not None:
        return "order_id", customer

    customer = conn.execute(
        """
        SELECT c.customer_phone, c.customer_name
        FROM orders AS o
        JOIN customers AS c ON c.customer_phone = o.customer_phone
        WHERE o.awb = ?
        """,
        (upper_query,),
    ).fetchone()
    if customer is not None:
        return "awb", customer

    return None


def search_customer_orders(
    conn: sqlite3.Connection,
    query: str,
) -> dict[str, Any] | None:
    """Search by exact phone, order_id, or awb and return full customer order history."""
    normalized = query.strip()
    if not normalized:
        raise ValueError("Search query must not be blank.")

    resolved = _resolve_customer(conn, normalized)
    if resolved is None:
        return None

    matched_by, customer_row = resolved
    customer_phone = customer_row["customer_phone"]

    order_rows = conn.execute(
        f"""
        SELECT {ORDER_COLUMNS}
        FROM orders
        WHERE customer_phone = ?
        ORDER BY created_at DESC, order_id ASC
        """,
        (customer_phone,),
    ).fetchall()

    orders = [_row_to_order(row) for row in order_rows]

    return {
        "query": normalized,
        "matched_by": matched_by,
        "customer": {
            "customer_phone": customer_phone,
            "customer_name": customer_row["customer_name"],
        },
        "total_orders": len(orders),
        "orders": orders,
    }


def _row_to_delayed_order(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a delayed-shipment row into a dict with completed elapsed days.

    ``days_since_shipment`` and ``days_overdue`` represent completed (floor)
    whole days relative to ``REFERENCE_TIMESTAMP``.
    """
    shipped_dt = datetime.fromisoformat(row["shipped_at"])
    days_since_shipment = (REFERENCE_TIMESTAMP - shipped_dt).days
    days_overdue = days_since_shipment - DELAY_THRESHOLD_DAYS

    return {
        "order_id": row["order_id"],
        "customer_phone": row["customer_phone"],
        "customer_name": row["customer_name"],
        "created_at": row["created_at"],
        "shipped_at": row["shipped_at"],
        "status": row["status"],
        "courier": row["courier"],
        "awb": row["awb"],
        "pincode": row["pincode"],
        "items": row["items"],
        "total": row["total"],
        "days_since_shipment": days_since_shipment,
        "days_overdue": days_overdue,
    }


def get_delayed_shipments(
    conn: sqlite3.Connection,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    """Return paginated shipped orders older than the 7-day delay threshold."""
    if page < 1:
        raise ValueError("page must be a positive integer.")
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be between 1 and 100.")

    total_delayed = conn.execute(
        """
        SELECT COUNT(*)
        FROM orders
        WHERE status = 'shipped' AND shipped_at < ?
        """,
        (DELAY_CUTOFF_STR,),
    ).fetchone()[0]

    total_pages = math.ceil(total_delayed / page_size) if total_delayed > 0 else 0
    offset = (page - 1) * page_size

    rows = conn.execute(
        """
        SELECT
            o.order_id,
            o.customer_phone,
            c.customer_name,
            o.created_at,
            o.shipped_at,
            o.status,
            o.courier,
            o.awb,
            o.pincode,
            o.items,
            o.total
        FROM orders AS o
        JOIN customers AS c ON c.customer_phone = o.customer_phone
        WHERE o.status = 'shipped' AND o.shipped_at < ?
        ORDER BY o.shipped_at ASC, o.order_id ASC
        LIMIT ? OFFSET ?
        """,
        (DELAY_CUTOFF_STR, page_size, offset),
    ).fetchall()

    return {
        "as_of": REFERENCE_TIMESTAMP_STR,
        "delay_threshold_days": DELAY_THRESHOLD_DAYS,
        "total_delayed": total_delayed,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "orders": [_row_to_delayed_order(row) for row in rows],
    }
