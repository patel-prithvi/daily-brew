"""Automated tests for GET /api/support/summary using isolated temporary SQLite DBs."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.database import db_connection, init_db
from backend.main import app
from backend.routes.orders import get_db


def _seed_support_test_db(db_path: Path) -> None:
    """Seed an isolated SQLite DB covering all summary KPIs and boundary cases."""
    init_db(db_path)
    with db_connection(db_path) as conn:
        conn.executemany(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            [
                ("9876500011", "Asha R"),
                ("9876500022", "Vikram S"),
                ("9876500033", "Meera K"),
            ],
        )
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                # Packed
                ("DB1", "9876500011", "2026-12-10T10:00:00", None, "packed", None, None, "560034", "Item 1", 200),
                # Shipped: 7 days + 1s ago -> DELAYED
                ("DB2", "9876500011", "2026-12-03T10:00:00", "2026-12-04T07:59:59", "shipped", "Delhivery", "AWB2", "560034", "Item 2", 300),
                # Shipped: exactly 7 days ago -> NOT DELAYED
                ("DB3", "9876500022", "2026-12-03T10:00:00", "2026-12-04T08:00:00", "shipped", "BlueDart", "AWB3", "400001", "Item 3", 400),
                # Delivered (> 7 days ago, still NOT DELAYED)
                ("DB4", "9876500022", "2026-11-25T10:00:00", "2026-11-26T10:00:00", "delivered", "DTDC", "AWB4", "400001", "Item 4", 500),
                # Returned (> 7 days ago, still NOT DELAYED)
                ("DB5", "9876500033", "2026-11-25T10:00:00", "2026-11-26T10:00:00", "returned", "Delhivery", "AWB5", "110001", "Item 5", 150),
            ],
        )
        conn.executemany(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                # Asha R: 3 open tickets (counts as 1 customer with multiple open tickets)
                ("T1", "9876500011", "2026-12-10T09:00:00", "whatsapp", "Msg 1", "open"),
                ("T2", "9876500011", "2026-12-10T10:00:00", "email", "Msg 2", "open"),
                ("T3", "9876500011", "2026-12-10T11:00:00", "web", "Msg 3", "open"),
                # Vikram S: 1 open + 2 closed -> NOT multiple open tickets
                ("T4", "9876500022", "2026-12-09T10:00:00", "whatsapp", "Msg 4", "open"),
                ("T5", "9876500022", "2026-12-08T10:00:00", "email", "Msg 5", "closed"),
                ("T6", "9876500022", "2026-12-07T10:00:00", "web", "Msg 6", "closed"),
            ],
        )


def test_support_summary_aggregates_and_updates_dynamically(tmp_path: Path) -> None:
    db_file = tmp_path / "support_test.db"
    _seed_support_test_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/support/summary")
            assert res.status_code == 200
            assert res.json() == {
                "as_of": "2026-12-11T08:00:00",
                "total_customers": 3,
                "total_orders": 5,
                "total_order_value": 1550,
                "currency": "INR",
                "order_status_counts": {
                    "packed": 1,
                    "shipped": 2,
                    "delivered": 1,
                    "returned": 1,
                },
                "total_tickets": 6,
                "open_tickets": 4,
                "closed_tickets": 2,
                "delayed_shipments": 1,
                "customers_with_multiple_open_tickets": 1,
            }

            # Mutate the isolated DB and verify statistics update dynamically.
            with db_connection(db_file) as conn:
                conn.execute(
                    """
                    INSERT INTO orders (
                        order_id, customer_phone, created_at, shipped_at,
                        status, courier, awb, pincode, items, total
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    ("DB6", "9876500033", "2026-12-01T10:00:00", "2026-12-02T10:00:00", "shipped", "DTDC", "AWB6", "110001", "Item 6", 450),
                )
                conn.executemany(
                    """
                    INSERT INTO tickets (
                        ticket_id, customer_phone, created_at, channel, message, status
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    [
                        ("T7", "9876500033", "2026-12-10T12:00:00", "web", "Msg 7", "open"),
                        ("T8", "9876500033", "2026-12-10T13:00:00", "web", "Msg 8", "open"),
                    ],
                )

            updated = client.get("/api/support/summary")
            assert updated.status_code == 200
            assert updated.json() == {
                "as_of": "2026-12-11T08:00:00",
                "total_customers": 3,
                "total_orders": 6,
                "total_order_value": 2000,
                "currency": "INR",
                "order_status_counts": {
                    "packed": 1,
                    "shipped": 3,
                    "delivered": 1,
                    "returned": 1,
                },
                "total_tickets": 8,
                "open_tickets": 6,
                "closed_tickets": 2,
                "delayed_shipments": 2,
                "customers_with_multiple_open_tickets": 2,
            }
    finally:
        app.dependency_overrides.clear()


def test_support_summary_empty_database_returns_zeros(tmp_path: Path) -> None:
    db_file = tmp_path / "empty_support.db"
    init_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/support/summary")
            assert res.status_code == 200
            assert res.json() == {
                "as_of": "2026-12-11T08:00:00",
                "total_customers": 0,
                "total_orders": 0,
                "total_order_value": 0,
                "currency": "INR",
                "order_status_counts": {
                    "packed": 0,
                    "shipped": 0,
                    "delivered": 0,
                    "returned": 0,
                },
                "total_tickets": 0,
                "open_tickets": 0,
                "closed_tickets": 0,
                "delayed_shipments": 0,
                "customers_with_multiple_open_tickets": 0,
            }
    finally:
        app.dependency_overrides.clear()


def test_support_summary_missing_order_statuses_default_to_zero(tmp_path: Path) -> None:
    db_file = tmp_path / "partial_statuses.db"
    init_db(db_file)
    with db_connection(db_file) as conn:
        conn.execute(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            ("9876500011", "Asha R"),
        )
        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("DB1", "9876500011", "2026-12-10T10:00:00", None, "packed", None, None, "560034", "Item 1", 250),
        )

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/support/summary")
            assert res.status_code == 200
            data = res.json()
            assert data["order_status_counts"] == {
                "packed": 1,
                "shipped": 0,
                "delivered": 0,
                "returned": 0,
            }
    finally:
        app.dependency_overrides.clear()


def test_support_summary_database_error_returns_503_without_leaking_details(
    tmp_path: Path,
) -> None:
    empty_db = tmp_path / "uninitialized.db"
    empty_db.touch()

    def override_broken_db() -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(empty_db)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = override_broken_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/support/summary")
            assert res.status_code == 503
            body = res.json()
            assert body == {"detail": "Database is currently unavailable."}
            detail_lower = body["detail"].lower()
            assert "sqlite" not in detail_lower
            assert "select" not in detail_lower
            assert str(empty_db).lower() not in detail_lower
    finally:
        app.dependency_overrides.clear()
