"""Phase 7 data integrity tests using isolated temporary SQLite databases."""

from __future__ import annotations

import csv
from pathlib import Path

from backend.database import db_connection, init_db
from scripts.seed_database import REFERENCE_DELAY_CUTOFF, seed_database

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_ORDERS_CSV = PROJECT_ROOT / "data" / "samples" / "orders.csv"
SAMPLE_TICKETS_CSV = PROJECT_ROOT / "data" / "samples" / "tickets.csv"
GENERATED_ORDERS_CSV = PROJECT_ROOT / "data" / "generated" / "orders.csv"
GENERATED_TICKETS_CSV = PROJECT_ROOT / "data" / "generated" / "tickets.csv"


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_samples_and_generated_csvs_match_sqlite_records(tmp_path: Path) -> None:
    db_file = tmp_path / "integrity.db"
    seed_database(db_file)

    sample_orders = _load_csv(SAMPLE_ORDERS_CSV)
    sample_tickets = _load_csv(SAMPLE_TICKETS_CSV)
    gen_orders = _load_csv(GENERATED_ORDERS_CSV)
    gen_tickets = _load_csv(GENERATED_TICKETS_CSV)

    with db_connection(db_file) as conn:
        # 1 & 2. Every generated order matches SQLite after type conversion.
        db_orders = {
            row["order_id"]: dict(row)
            for row in conn.execute(
                """
                SELECT o.*, c.customer_name
                FROM orders o
                JOIN customers c ON c.customer_phone = o.customer_phone
                """
            ).fetchall()
        }
        assert len(db_orders) == len(gen_orders) == 1000

        for csv_row in gen_orders:
            db_row = db_orders[csv_row["order_id"]]
            assert db_row["customer_phone"] == csv_row["customer_phone"]
            assert db_row["customer_name"] == csv_row["customer_name"]
            assert db_row["created_at"] == csv_row["created_at"]
            assert db_row["status"] == csv_row["status"]
            assert db_row["pincode"] == csv_row["pincode"]
            assert db_row["items"] == csv_row["items"]
            assert db_row["total"] == int(csv_row["total"])
            assert db_row["shipped_at"] == (csv_row["shipped_at"] or None)
            assert db_row["courier"] == (csv_row["courier"] or None)
            assert db_row["awb"] == (csv_row["awb"] or None)

        # Original sample orders preserved verbatim (excluding added shipped_at).
        for sample in sample_orders:
            db_row = db_orders[sample["order_id"]]
            for col, val in sample.items():
                if col == "total":
                    assert db_row[col] == int(val)
                elif col in {"courier", "awb"} and val == "":
                    assert db_row[col] is None
                else:
                    assert db_row[col] == val

        # Generated and original tickets match SQLite.
        db_tickets = {
            row["ticket_id"]: dict(row)
            for row in conn.execute("SELECT * FROM tickets").fetchall()
        }
        assert len(db_tickets) == len(gen_tickets) == 200
        for csv_row in gen_tickets + sample_tickets:
            assert db_tickets[csv_row["ticket_id"]] == csv_row


def test_sqlite_pragmas_referential_integrity_and_awb_uniqueness(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "pragmas.db"
    seed_database(db_file)

    with db_connection(db_file) as conn:
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        assert integrity == "ok"

        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        assert fk_violations == []

        # Customer identity consistency: each phone maps to exactly one non-empty name.
        bad_customers = conn.execute(
            "SELECT COUNT(*) FROM customers WHERE TRIM(customer_name) = ''"
        ).fetchone()[0]
        assert bad_customers == 0

        # No orphaned orders or tickets.
        orphaned_orders = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE customer_phone NOT IN (SELECT customer_phone FROM customers)"
        ).fetchone()[0]
        orphaned_tickets = conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE customer_phone NOT IN (SELECT customer_phone FROM customers)"
        ).fetchone()[0]
        assert orphaned_orders == 0
        assert orphaned_tickets == 0

        # Non-null AWBs are unique.
        dup_awbs = conn.execute(
            """
            SELECT awb, COUNT(*) AS cnt
            FROM orders
            WHERE awb IS NOT NULL
            GROUP BY awb
            HAVING cnt > 1
            """
        ).fetchall()
        assert dup_awbs == []


def test_delayed_shipment_boundary_detection(tmp_path: Path) -> None:
    db_file = tmp_path / "delay_boundaries.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        conn.execute(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            ("9876500099", "Boundary User"),
        )
        rows = [
            # Exact 7 days -> NOT delayed
            ("DB90001", "9876500099", "2026-12-04T00:00:00", "2026-12-04T08:00:00", "shipped", "Delhivery", "DL900001", "560034", "Cold Brew 6-pack x1", 540),
            # 7 days and 1 second -> DELAYED
            ("DB90002", "9876500099", "2026-12-04T00:00:00", "2026-12-04T07:59:59", "shipped", "Delhivery", "DL900002", "560034", "Cold Brew 6-pack x1", 540),
            # Less than 7 days -> NOT delayed
            ("DB90003", "9876500099", "2026-12-04T08:00:00", "2026-12-04T09:00:00", "shipped", "Delhivery", "DL900003", "560034", "Cold Brew 6-pack x1", 540),
            # Delivered > 7 days ago -> NOT flagged
            ("DB90004", "9876500099", "2026-11-20T10:00:00", "2026-11-21T10:00:00", "delivered", "BlueDart", "BD900004", "560034", "Beans 250g x1", 399),
            # Returned > 7 days ago -> NOT flagged
            ("DB90005", "9876500099", "2026-11-20T10:00:00", "2026-11-21T10:00:00", "returned", "DTDC", "DT900005", "560034", "Beans 250g x1", 399),
            # Packed > 7 days ago -> NOT flagged
            ("DB90006", "9876500099", "2026-11-20T10:00:00", None, "packed", None, None, "560034", "Instant Coffee x1", 249),
        ]
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

        delayed_ids = [
            r["order_id"]
            for r in conn.execute(
                "SELECT order_id FROM orders WHERE status = 'shipped' AND shipped_at < ?",
                (REFERENCE_DELAY_CUTOFF,),
            ).fetchall()
        ]
        assert delayed_ids == ["DB90002"]


def test_multiple_open_ticket_detection_rules(tmp_path: Path) -> None:
    db_file = tmp_path / "tickets_rules.db"
    init_db(db_file)

    with db_connection(db_file) as conn:
        conn.executemany(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            [
                ("9876500101", "Zero Open"),
                ("9876500102", "One Open Two Closed"),
                ("9876500103", "Two Open"),
            ],
        )
        conn.executemany(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ("T901", "9876500101", "2026-12-01T10:00:00", "email", "closed 1", "closed"),
                ("T902", "9876500102", "2026-12-01T10:00:00", "whatsapp", "open 1", "open"),
                ("T903", "9876500102", "2026-12-02T10:00:00", "web", "closed 1", "closed"),
                ("T904", "9876500102", "2026-12-03T10:00:00", "email", "closed 2", "closed"),
                ("T905", "9876500103", "2026-12-01T10:00:00", "whatsapp", "open 1", "open"),
                ("T906", "9876500103", "2026-12-02T10:00:00", "whatsapp", "open 2", "open"),
            ],
        )

        flagged = [
            r["customer_phone"]
            for r in conn.execute(
                """
                SELECT customer_phone
                FROM tickets
                WHERE status = 'open'
                GROUP BY customer_phone
                HAVING COUNT(*) > 1
                """
            ).fetchall()
        ]
        assert flagged == ["9876500103"]


def test_lookups_history_ordering_and_unknown_identifiers(tmp_path: Path) -> None:
    db_file = tmp_path / "lookups.db"
    seed_database(db_file)

    with db_connection(db_file) as conn:
        # Customer order history sorted newest first.
        history = [
            r["created_at"]
            for r in conn.execute(
                "SELECT created_at FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
                ("9876500011",),
            ).fetchall()
        ]
        assert len(history) >= 2
        assert history == sorted(history, reverse=True)

        # Phone, order ID, and AWB lookups resolve to Asha R (9876500011).
        by_phone = conn.execute(
            "SELECT customer_phone, customer_name FROM customers WHERE customer_phone = ?",
            ("9876500011",),
        ).fetchone()
        by_order = conn.execute(
            "SELECT customer_phone FROM orders WHERE order_id = ?",
            ("DB10231",),
        ).fetchone()
        by_awb = conn.execute(
            "SELECT customer_phone FROM orders WHERE awb = ?",
            ("DL883201",),
        ).fetchone()
        assert by_phone["customer_name"] == "Asha R"
        assert by_order["customer_phone"] == "9876500011"
        assert by_awb["customer_phone"] == "9876500011"

        # Unknown identifiers return no matching records.
        assert conn.execute(
            "SELECT * FROM customers WHERE customer_phone = ?", ("0000000000",)
        ).fetchone() is None
        assert conn.execute(
            "SELECT * FROM orders WHERE order_id = ?", ("DB999999",)
        ).fetchone() is None
        assert conn.execute(
            "SELECT * FROM orders WHERE awb = ?", ("ZZ000000",)
        ).fetchone() is None
