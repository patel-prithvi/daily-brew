"""Idempotent CSV-to-SQLite seed script for Daily Brew Part C."""

from __future__ import annotations

import csv
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import db_connection, init_db  # noqa: E402

DEFAULT_ORDERS_CSV = PROJECT_ROOT / "data" / "generated" / "orders.csv"
DEFAULT_TICKETS_CSV = PROJECT_ROOT / "data" / "generated" / "tickets.csv"
REFERENCE_DELAY_CUTOFF = "2026-12-04T08:00:00"  # 2026-12-11T08:00:00 minus 7 days


def _nullable_str(value: str) -> str | None:
    """Convert empty CSV strings to SQL NULL (None)."""
    return None if value == "" else value


def _load_orders_csv(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows: list[dict[str, object]] = []
        for raw in csv.DictReader(handle):
            rows.append(
                {
                    "order_id": str(raw["order_id"]),
                    "customer_phone": str(raw["customer_phone"]),
                    "customer_name": str(raw["customer_name"]),
                    "created_at": str(raw["created_at"]),
                    "shipped_at": _nullable_str(str(raw["shipped_at"])),
                    "status": str(raw["status"]),
                    "courier": _nullable_str(str(raw["courier"])),
                    "awb": _nullable_str(str(raw["awb"])),
                    "pincode": str(raw["pincode"]),
                    "items": str(raw["items"]),
                    "total": int(raw["total"]),
                }
            )
        return rows


def _load_tickets_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [
            {
                "ticket_id": str(raw["ticket_id"]),
                "customer_phone": str(raw["customer_phone"]),
                "created_at": str(raw["created_at"]),
                "channel": str(raw["channel"]),
                "message": str(raw["message"]),
                "status": str(raw["status"]),
            }
            for raw in csv.DictReader(handle)
        ]


def seed_database(
    db_path: str | Path | None = None,
    orders_csv: Path = DEFAULT_ORDERS_CSV,
    tickets_csv: Path = DEFAULT_TICKETS_CSV,
) -> dict[str, int]:
    """Import orders and tickets CSVs into SQLite within a single transaction.

    Skips identical existing records and raises ValueError on conflicts.
    """
    target_db = init_db(db_path)
    orders = _load_orders_csv(orders_csv)
    tickets = _load_tickets_csv(tickets_csv)

    # Deduplicate customers and validate consistent names across orders.
    customers_by_phone: dict[str, str] = {}
    for order in orders:
        phone = str(order["customer_phone"])
        name = str(order["customer_name"])
        if phone in customers_by_phone and customers_by_phone[phone] != name:
            raise ValueError(
                f"Conflicting customer_name in orders CSV for {phone}: "
                f"{customers_by_phone[phone]!r} vs {name!r}"
            )
        customers_by_phone[phone] = name

    inserted_counts = {"customers": 0, "orders": 0, "tickets": 0}
    skipped_counts = {"customers": 0, "orders": 0, "tickets": 0}

    with db_connection(target_db) as conn:
        # 1. Customers
        existing_customers = {
            row["customer_phone"]: row["customer_name"]
            for row in conn.execute(
                "SELECT customer_phone, customer_name FROM customers"
            ).fetchall()
        }
        new_customers: list[tuple[str, str]] = []
        for phone, name in customers_by_phone.items():
            if phone in existing_customers:
                if existing_customers[phone] != name:
                    raise ValueError(
                        f"Conflicting existing customer for {phone}: "
                        f"DB={existing_customers[phone]!r}, CSV={name!r}"
                    )
                skipped_counts["customers"] += 1
            else:
                new_customers.append((phone, name))

        if new_customers:
            conn.executemany(
                "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
                new_customers,
            )
            inserted_counts["customers"] = len(new_customers)

        # 2. Orders
        existing_orders = {
            row["order_id"]: tuple(row)
            for row in conn.execute(
                """
                SELECT order_id, customer_phone, created_at, shipped_at,
                       status, courier, awb, pincode, items, total
                FROM orders
                """
            ).fetchall()
        }
        new_orders: list[tuple[object, ...]] = []
        for order in orders:
            record = (
                order["order_id"],
                order["customer_phone"],
                order["created_at"],
                order["shipped_at"],
                order["status"],
                order["courier"],
                order["awb"],
                order["pincode"],
                order["items"],
                order["total"],
            )
            order_id = str(order["order_id"])
            if order_id in existing_orders:
                if existing_orders[order_id] != record:
                    raise ValueError(
                        f"Conflicting existing order for {order_id}: "
                        f"DB={existing_orders[order_id]!r}, CSV={record!r}"
                    )
                skipped_counts["orders"] += 1
            else:
                new_orders.append(record)

        if new_orders:
            conn.executemany(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                new_orders,
            )
            inserted_counts["orders"] = len(new_orders)

        # 3. Tickets
        existing_tickets = {
            row["ticket_id"]: tuple(row)
            for row in conn.execute(
                """
                SELECT ticket_id, customer_phone, created_at, channel, message, status
                FROM tickets
                """
            ).fetchall()
        }
        new_tickets: list[tuple[str, ...]] = []
        for ticket in tickets:
            record = (
                ticket["ticket_id"],
                ticket["customer_phone"],
                ticket["created_at"],
                ticket["channel"],
                ticket["message"],
                ticket["status"],
            )
            ticket_id = ticket["ticket_id"]
            if ticket_id in existing_tickets:
                if existing_tickets[ticket_id] != record:
                    raise ValueError(
                        f"Conflicting existing ticket for {ticket_id}: "
                        f"DB={existing_tickets[ticket_id]!r}, CSV={record!r}"
                    )
                skipped_counts["tickets"] += 1
            else:
                new_tickets.append(record)

        if new_tickets:
            conn.executemany(
                """
                INSERT INTO tickets (
                    ticket_id, customer_phone, created_at, channel, message, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                new_tickets,
            )
            inserted_counts["tickets"] = len(new_tickets)

    return {
        "inserted_customers": inserted_counts["customers"],
        "inserted_orders": inserted_counts["orders"],
        "inserted_tickets": inserted_counts["tickets"],
        "skipped_customers": skipped_counts["customers"],
        "skipped_orders": skipped_counts["orders"],
        "skipped_tickets": skipped_counts["tickets"],
    }


def collect_db_stats(db_path: str | Path | None = None) -> dict[str, int]:
    """Query verification counts and integrity metrics from the database."""
    with db_connection(db_path) as conn:
        customers_count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        orders_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        tickets_count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        open_tickets = conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE status = 'open'"
        ).fetchone()[0]
        closed_tickets = conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE status = 'closed'"
        ).fetchone()[0]
        multi_open_customers = conn.execute(
            """
            SELECT COUNT(*) FROM (
                SELECT customer_phone
                FROM tickets
                WHERE status = 'open'
                GROUP BY customer_phone
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]
        delayed_shipments = conn.execute(
            """
            SELECT COUNT(*) FROM orders
            WHERE status = 'shipped' AND shipped_at < ?
            """,
            (REFERENCE_DELAY_CUTOFF,),
        ).fetchone()[0]
        total_order_value = conn.execute(
            "SELECT COALESCE(SUM(total), 0) FROM orders"
        ).fetchone()[0]
        orphaned_orders = conn.execute(
            """
            SELECT COUNT(*) FROM orders o
            LEFT JOIN customers c ON c.customer_phone = o.customer_phone
            WHERE c.customer_phone IS NULL
            """
        ).fetchone()[0]
        orphaned_tickets = conn.execute(
            """
            SELECT COUNT(*) FROM tickets t
            LEFT JOIN customers c ON c.customer_phone = t.customer_phone
            WHERE c.customer_phone IS NULL
            """
        ).fetchone()[0]

    return {
        "customers": customers_count,
        "orders": orders_count,
        "tickets": tickets_count,
        "open_tickets": open_tickets,
        "closed_tickets": closed_tickets,
        "multi_open_customers": multi_open_customers,
        "delayed_shipments": delayed_shipments,
        "total_order_value": total_order_value,
        "orphaned_orders": orphaned_orders,
        "orphaned_tickets": orphaned_tickets,
    }


def main() -> None:
    summary = seed_database()
    stats = collect_db_stats()
    print("Seed summary:", summary)
    print("Database stats:", stats)


if __name__ == "__main__":
    main()
