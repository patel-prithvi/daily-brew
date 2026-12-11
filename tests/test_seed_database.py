"""Automated tests for SQLite CSV seeding, idempotency, rollback, and indexes."""

from __future__ import annotations

import csv
from pathlib import Path
import sqlite3

import pytest

from backend.database import db_connection
from scripts.seed_database import collect_db_stats, seed_database

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_ORDERS_CSV = PROJECT_ROOT / "data" / "samples" / "orders.csv"
SAMPLE_TICKETS_CSV = PROJECT_ROOT / "data" / "samples" / "tickets.csv"


def test_seed_database_imports_expected_counts_and_stats(tmp_path: Path) -> None:
    db_file = tmp_path / "seeded.db"
    summary = seed_database(db_file)
    assert summary == {
        "inserted_customers": 350,
        "inserted_orders": 1000,
        "inserted_tickets": 200,
        "skipped_customers": 0,
        "skipped_orders": 0,
        "skipped_tickets": 0,
    }

    stats = collect_db_stats(db_file)
    assert stats == {
        "customers": 350,
        "orders": 1000,
        "tickets": 200,
        "open_tickets": 120,
        "closed_tickets": 80,
        "multi_open_customers": 29,
        "delayed_shipments": 111,
        "total_order_value": 943047,
        "orphaned_orders": 0,
        "orphaned_tickets": 0,
    }


def test_original_samples_preserved_and_empty_shipment_fields_are_null(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "seeded.db"
    seed_database(db_file)

    with SAMPLE_ORDERS_CSV.open("r", encoding="utf-8", newline="") as handle:
        sample_orders = list(csv.DictReader(handle))
    with SAMPLE_TICKETS_CSV.open("r", encoding="utf-8", newline="") as handle:
        sample_tickets = list(csv.DictReader(handle))

    with db_connection(db_file) as conn:
        for sample in sample_orders:
            row = conn.execute(
                """
                SELECT o.*, c.customer_name
                FROM orders o
                JOIN customers c ON c.customer_phone = o.customer_phone
                WHERE o.order_id = ?
                """,
                (sample["order_id"],),
            ).fetchone()
            assert row is not None
            assert row["customer_phone"] == sample["customer_phone"]
            assert row["customer_name"] == sample["customer_name"]
            assert row["created_at"] == sample["created_at"]
            assert row["status"] == sample["status"]
            assert row["pincode"] == sample["pincode"]
            assert row["items"] == sample["items"]
            assert row["total"] == int(sample["total"])
            if sample["status"] == "packed":
                assert row["courier"] is None
                assert row["awb"] is None
                assert row["shipped_at"] is None
            else:
                assert row["courier"] == sample["courier"]
                assert row["awb"] == sample["awb"]
                assert row["shipped_at"] is not None

        for sample in sample_tickets:
            row = conn.execute(
                "SELECT * FROM tickets WHERE ticket_id = ?",
                (sample["ticket_id"],),
            ).fetchone()
            assert row is not None
            for key, value in sample.items():
                assert row[key] == value

        bad_packed = conn.execute(
            """
            SELECT COUNT(*) FROM orders
            WHERE status = 'packed'
              AND (shipped_at IS NOT NULL OR courier IS NOT NULL OR awb IS NOT NULL)
            """
        ).fetchone()[0]
        assert bad_packed == 0


def test_idempotent_repeated_import(tmp_path: Path) -> None:
    db_file = tmp_path / "seeded.db"
    first = seed_database(db_file)
    second = seed_database(db_file)

    assert first["inserted_orders"] == 1000
    assert second == {
        "inserted_customers": 0,
        "inserted_orders": 0,
        "inserted_tickets": 0,
        "skipped_customers": 350,
        "skipped_orders": 1000,
        "skipped_tickets": 200,
    }
    assert collect_db_stats(db_file)["orders"] == 1000


def test_conflicting_record_rejection(tmp_path: Path) -> None:
    db_file = tmp_path / "seeded.db"
    orders_csv = tmp_path / "orders.csv"
    tickets_csv = tmp_path / "tickets.csv"

    orders_csv.write_text(
        "order_id,customer_phone,customer_name,created_at,status,courier,awb,pincode,items,total,shipped_at\n"
        'DB10231,9876500011,Asha R,2026-11-20T10:12:00,shipped,Delhivery,DL883201,560034,"Cold Brew 6-pack x1",540,2026-11-21T10:12:00\n',
        encoding="utf-8",
    )
    tickets_csv.write_text(
        "ticket_id,customer_phone,created_at,channel,message,status\n"
        'T501,9876500011,2026-11-26T11:00:00,whatsapp,"where is my order??",open\n',
        encoding="utf-8",
    )
    seed_database(db_file, orders_csv=orders_csv, tickets_csv=tickets_csv)

    # Modify existing order total -> must raise ValueError and not overwrite.
    orders_csv.write_text(
        "order_id,customer_phone,customer_name,created_at,status,courier,awb,pincode,items,total,shipped_at\n"
        'DB10231,9876500011,Asha R,2026-11-20T10:12:00,shipped,Delhivery,DL883201,560034,"Cold Brew 6-pack x1",999,2026-11-21T10:12:00\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Conflicting existing order"):
        seed_database(db_file, orders_csv=orders_csv, tickets_csv=tickets_csv)

    with db_connection(db_file) as conn:
        total = conn.execute(
            "SELECT total FROM orders WHERE order_id = 'DB10231'"
        ).fetchone()[0]
        assert total == 540


def test_transaction_rollback_on_invalid_ticket_data(tmp_path: Path) -> None:
    db_file = tmp_path / "rollback.db"
    orders_csv = tmp_path / "orders.csv"
    tickets_csv = tmp_path / "tickets.csv"

    orders_csv.write_text(
        "order_id,customer_phone,customer_name,created_at,status,courier,awb,pincode,items,total,shipped_at\n"
        'DB10231,9876500011,Asha R,2026-11-20T10:12:00,shipped,Delhivery,DL883201,560034,"Cold Brew 6-pack x1",540,2026-11-21T10:12:00\n',
        encoding="utf-8",
    )
    # Invalid foreign key customer_phone in tickets must roll back customers and orders too.
    tickets_csv.write_text(
        "ticket_id,customer_phone,created_at,channel,message,status\n"
        'T999,9999999999,2026-11-26T11:00:00,whatsapp,"orphan ticket",open\n',
        encoding="utf-8",
    )

    with pytest.raises(sqlite3.IntegrityError):
        seed_database(db_file, orders_csv=orders_csv, tickets_csv=tickets_csv)

    stats = collect_db_stats(db_file)
    assert stats["customers"] == 0
    assert stats["orders"] == 0
    assert stats["tickets"] == 0


def test_expected_indexes_exist(tmp_path: Path) -> None:
    db_file = tmp_path / "indexed.db"
    seed_database(db_file)

    with db_connection(db_file) as conn:
        indexes = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            ).fetchall()
        }

    expected = {
        "idx_orders_customer_created",
        "idx_orders_status_shipped",
        "idx_tickets_status_customer",
        "idx_tickets_status_created",
    }
    assert expected.issubset(indexes)
