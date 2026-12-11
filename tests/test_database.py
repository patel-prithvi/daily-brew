"""Automated tests for the SQLite database schema and constraints."""

from __future__ import annotations

from pathlib import Path
import sqlite3

import pytest

from backend.database import DEFAULT_DB_PATH, db_connection, get_connection, init_db


def _seed_customer(conn: sqlite3.Connection, phone: str = "9876500011", name: str = "Asha R") -> None:
    conn.execute(
        "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
        (phone, name),
    )


def test_default_db_path_resolves_to_project_root() -> None:
    expected = Path(__file__).resolve().parent.parent / "data" / "daily_brew.db"
    assert DEFAULT_DB_PATH == expected


def test_schema_creation_and_row_factory(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    created_path = init_db(db_file)
    assert created_path == db_file
    assert db_file.exists()

    with db_connection(db_file) as conn:
        fk_enabled = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert fk_enabled == 1

        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert {"customers", "orders", "tickets"}.issubset(tables)


def test_foreign_key_enforcement(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10233", "9999999999", "2026-11-25T09:05:00", None,
                    "packed", None, None, "560034", "Instant Coffee x3", 747,
                ),
            )

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_phone, created_at, channel, message, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("T501", "9999999999", "2026-11-26T11:00:00", "whatsapp", "where is my order?", "open"),
            )


def test_duplicate_primary_key_rejection(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)
        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "DB10231", "9876500011", "2026-11-20T10:12:00", "2026-11-21T10:12:00",
                "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540,
            ),
        )
        conn.execute(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order?", "open"),
        )

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            _seed_customer(conn)

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10231", "9876500011", "2026-11-20T10:12:00", "2026-11-21T10:12:00",
                    "shipped", "Delhivery", "DL999999", "560034", "Cold Brew 6-pack x1", 540,
                ),
            )

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_phone, created_at, channel, message, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("T501", "9876500011", "2026-11-26T11:00:00", "email", "duplicate", "open"),
            )


def test_duplicate_awb_rejection_while_allowing_multiple_null_awbs(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)
        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "DB10233", "9876500011", "2026-11-25T09:05:00", None,
                "packed", None, None, "560034", "Instant Coffee x3", 747,
            ),
        )
        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "DB10235", "9876500011", "2026-11-25T10:05:00", None,
                "packed", None, None, "560034", "Instant Coffee x1", 249,
            ),
        )
        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "DB10231", "9876500011", "2026-11-20T10:12:00", "2026-11-21T10:12:00",
                "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540,
            ),
        )

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10236", "9876500011", "2026-11-22T10:12:00", "2026-11-23T10:12:00",
                    "delivered", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540,
                ),
            )


def test_invalid_status_and_channel_rejection(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10240", "9876500011", "2026-11-20T10:12:00", "2026-11-21T10:12:00",
                    "cancelled", "Delhivery", "DL111111", "560034", "Cold Brew 6-pack x1", 540,
                ),
            )

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_phone, created_at, channel, message, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "msg", "pending"),
            )

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_phone, created_at, channel, message, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("T502", "9876500011", "2026-11-26T11:00:00", "sms", "msg", "open"),
            )


def test_negative_total_rejection(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10241", "9876500011", "2026-11-25T09:05:00", None,
                    "packed", None, None, "560034", "Instant Coffee x1", -10,
                ),
            )


def test_packed_and_non_packed_shipment_constraints(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)

    # Packed order with courier/AWB/shipped_at must fail.
    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10242", "9876500011", "2026-11-25T09:05:00", "2026-11-26T09:05:00",
                    "packed", "Delhivery", "DL222222", "560034", "Instant Coffee x1", 249,
                ),
            )

    # Non-packed order missing shipment info must fail.
    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10243", "9876500011", "2026-11-25T09:05:00", None,
                    "shipped", None, None, "560034", "Instant Coffee x1", 249,
                ),
            )


def test_invalid_shipment_timestamp_rejection(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)

    with pytest.raises(sqlite3.IntegrityError):
        with db_connection(db_file) as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, customer_phone, created_at, shipped_at,
                    status, courier, awb, pincode, items, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "DB10244", "9876500011", "2026-11-25T09:05:00", "2026-11-24T09:05:00",
                    "shipped", "Delhivery", "DL333333", "560034", "Instant Coffee x1", 249,
                ),
            )


def test_idempotent_initialization_preserves_existing_records(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        _seed_customer(conn)

    # Second init_db must not delete existing data.
    init_db(db_file)

    conn = get_connection(db_file)
    try:
        row = conn.execute(
            "SELECT customer_phone, customer_name FROM customers WHERE customer_phone = ?",
            ("9876500011",),
        ).fetchone()
        assert row is not None
        assert row["customer_name"] == "Asha R"
    finally:
        conn.close()
