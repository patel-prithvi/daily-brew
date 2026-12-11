"""Support operations dashboard summary aggregation service."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.config import DELAY_CUTOFF_STR, REFERENCE_TIMESTAMP_STR

ORDER_STATUSES = ("packed", "shipped", "delivered", "returned")


def get_support_summary(conn: sqlite3.Connection) -> dict[str, Any]:
    """Compute support operations KPIs dynamically from SQLite aggregates."""
    total_customers = int(
        conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    )

    orders_agg = conn.execute(
        """
        SELECT
            COUNT(*) AS total_orders,
            COALESCE(SUM(total), 0) AS total_order_value
        FROM orders
        """
    ).fetchone()
    total_orders = int(orders_agg["total_orders"])
    total_order_value = int(orders_agg["total_order_value"])

    order_status_counts: dict[str, int] = {status: 0 for status in ORDER_STATUSES}
    for row in conn.execute(
        "SELECT status, COUNT(*) AS status_count FROM orders GROUP BY status"
    ).fetchall():
        status_key = str(row["status"])
        if status_key in order_status_counts:
            order_status_counts[status_key] = int(row["status_count"])

    ticket_counts = {"open": 0, "closed": 0}
    for row in conn.execute(
        "SELECT status, COUNT(*) AS status_count FROM tickets GROUP BY status"
    ).fetchall():
        status_key = str(row["status"])
        if status_key in ticket_counts:
            ticket_counts[status_key] = int(row["status_count"])
    open_tickets = ticket_counts["open"]
    closed_tickets = ticket_counts["closed"]
    total_tickets = open_tickets + closed_tickets

    delayed_shipments = int(
        conn.execute(
            """
            SELECT COUNT(*)
            FROM orders
            WHERE status = 'shipped' AND shipped_at < ?
            """,
            (DELAY_CUTOFF_STR,),
        ).fetchone()[0]
    )

    customers_with_multiple_open_tickets = int(
        conn.execute(
            """
            SELECT COUNT(*)
            FROM (
                SELECT customer_phone
                FROM tickets
                WHERE status = 'open'
                GROUP BY customer_phone
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]
    )

    return {
        "as_of": REFERENCE_TIMESTAMP_STR,
        "total_customers": total_customers,
        "total_orders": total_orders,
        "total_order_value": total_order_value,
        "currency": "INR",
        "order_status_counts": order_status_counts,
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "closed_tickets": closed_tickets,
        "delayed_shipments": delayed_shipments,
        "customers_with_multiple_open_tickets": customers_with_multiple_open_tickets,
    }
