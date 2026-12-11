"""Automated tests for GET /api/orders/delayed using isolated temporary SQLite DBs."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.database import db_connection, init_db
from backend.main import app
from backend.routes.orders import get_db

EXPECTED_DELAYED_ORDER_KEYS = {
    "order_id",
    "customer_phone",
    "customer_name",
    "created_at",
    "shipped_at",
    "status",
    "courier",
    "awb",
    "pincode",
    "items",
    "total",
    "days_since_shipment",
    "days_overdue",
}


def _seed_delayed_test_db(db_path: Path) -> None:
    """Create and seed an isolated SQLite DB testing boundary and status rules."""
    init_db(db_path)
    with db_connection(db_path) as conn:
        conn.executemany(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            [
                ("9876500011", "Asha R"),
                ("9876500022", "Vikram S"),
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
                # 1. Older than 7 days (10 days) - tie timestamp A
                (
                    "DB10002",
                    "9876500011",
                    "2026-11-30T10:00:00",
                    "2026-12-01T08:00:00",
                    "shipped",
                    "Delhivery",
                    "AWB10002",
                    "560034",
                    "Cold Brew 6-pack x1",
                    540,
                ),
                # 2. Older than 7 days (10 days) - tie timestamp A, smaller order_id
                (
                    "DB10001",
                    "9876500022",
                    "2026-11-30T09:00:00",
                    "2026-12-01T08:00:00",
                    "shipped",
                    "BlueDart",
                    "AWB10001",
                    "400001",
                    "Instant Coffee x2",
                    498,
                ),
                # 3. 7 days and 1 second before 2026-12-11T08:00:00 -> DELAYED
                (
                    "DB10003",
                    "9876500011",
                    "2026-12-03T12:00:00",
                    "2026-12-04T07:59:59",
                    "shipped",
                    "DTDC",
                    "AWB10003",
                    "560034",
                    "French Roast x1",
                    499,
                ),
                # 4. Exactly 7 days before 2026-12-11T08:00:00 -> NOT DELAYED
                (
                    "DB10004",
                    "9876500011",
                    "2026-12-03T12:00:00",
                    "2026-12-04T08:00:00",
                    "shipped",
                    "Delhivery",
                    "AWB10004",
                    "560034",
                    "Cold Brew 12-pack x1",
                    999,
                ),
                # 5. Younger than 7 days (6 days) -> NOT DELAYED
                (
                    "DB10005",
                    "9876500022",
                    "2026-12-04T10:00:00",
                    "2026-12-05T08:00:00",
                    "shipped",
                    "BlueDart",
                    "AWB10005",
                    "400001",
                    "Instant Coffee x1",
                    249,
                ),
                # 6. Delivered > 7 days ago -> EXCLUDED
                (
                    "DB10006",
                    "9876500011",
                    "2026-11-25T10:00:00",
                    "2026-11-26T10:00:00",
                    "delivered",
                    "Delhivery",
                    "AWB10006",
                    "560034",
                    "Cold Brew 6-pack x1",
                    540,
                ),
                # 7. Returned > 7 days ago -> EXCLUDED
                (
                    "DB10007",
                    "9876500022",
                    "2026-11-25T10:00:00",
                    "2026-11-26T10:00:00",
                    "returned",
                    "DTDC",
                    "AWB10007",
                    "400001",
                    "French Roast x1",
                    499,
                ),
                # 8. Packed (never shipped) -> EXCLUDED
                (
                    "DB10008",
                    "9876500011",
                    "2026-11-20T10:00:00",
                    None,
                    "packed",
                    None,
                    None,
                    "560034",
                    "Instant Coffee x3",
                    747,
                ),
            ],
        )


@pytest.fixture()
def delayed_client(tmp_path: Path) -> Iterator[TestClient]:
    """Provide a TestClient wired to an isolated temporary SQLite DB."""
    db_file = tmp_path / "delayed_test.db"
    _seed_delayed_test_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_delayed_shipments_boundary_ordering_and_elapsed_days(
    delayed_client: TestClient,
) -> None:
    res = delayed_client.get("/api/orders/delayed")
    assert res.status_code == 200
    data = res.json()

    assert data["as_of"] == "2026-12-11T08:00:00"
    assert data["delay_threshold_days"] == 7
    assert data["total_delayed"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1

    # Oldest shipment first, then order_id ASC tie-breaker.
    # Excludes exactly 7 days (DB10004), <7 days (DB10005), delivered/returned/packed.
    order_ids = [o["order_id"] for o in data["orders"]]
    assert order_ids == ["DB10001", "DB10002", "DB10003"]

    for order in data["orders"]:
        assert set(order.keys()) == EXPECTED_DELAYED_ORDER_KEYS
        assert order["status"] == "shipped"

    first, second, third = data["orders"]
    assert first["customer_name"] == "Vikram S"
    assert first["days_since_shipment"] == 10
    assert first["days_overdue"] == 3

    assert second["customer_name"] == "Asha R"
    assert second["days_since_shipment"] == 10
    assert second["days_overdue"] == 3

    # 7 days and 1 second -> 7 completed days since shipment, 0 completed days overdue.
    assert third["customer_name"] == "Asha R"
    assert third["days_since_shipment"] == 7
    assert third["days_overdue"] == 0


def test_custom_pagination_and_page_beyond_results(delayed_client: TestClient) -> None:
    page1 = delayed_client.get("/api/orders/delayed", params={"page": 1, "page_size": 2})
    assert page1.status_code == 200
    p1 = page1.json()
    assert p1["total_delayed"] == 3
    assert p1["page"] == 1
    assert p1["page_size"] == 2
    assert p1["total_pages"] == 2
    assert [o["order_id"] for o in p1["orders"]] == ["DB10001", "DB10002"]

    page2 = delayed_client.get("/api/orders/delayed", params={"page": 2, "page_size": 2})
    assert page2.status_code == 200
    p2 = page2.json()
    assert p2["total_delayed"] == 3
    assert p2["page"] == 2
    assert p2["page_size"] == 2
    assert p2["total_pages"] == 2
    assert [o["order_id"] for o in p2["orders"]] == ["DB10003"]

    page3 = delayed_client.get("/api/orders/delayed", params={"page": 3, "page_size": 2})
    assert page3.status_code == 200
    p3 = page3.json()
    assert p3["total_delayed"] == 3
    assert p3["page"] == 3
    assert p3["page_size"] == 2
    assert p3["total_pages"] == 2
    assert p3["orders"] == []


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page_size": 0},
        {"page_size": -5},
        {"page_size": 101},
        {"page": "abc"},
        {"page_size": "xyz"},
    ],
)
def test_invalid_pagination_returns_422(
    delayed_client: TestClient,
    params: dict[str, object],
) -> None:
    res = delayed_client.get("/api/orders/delayed", params=params)
    assert res.status_code == 422


def test_empty_delayed_results(tmp_path: Path) -> None:
    db_file = tmp_path / "empty_delayed.db"
    init_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/orders/delayed")
            assert res.status_code == 200
            data = res.json()
            assert data == {
                "as_of": "2026-12-11T08:00:00",
                "delay_threshold_days": 7,
                "total_delayed": 0,
                "page": 1,
                "page_size": 20,
                "total_pages": 0,
                "orders": [],
            }
    finally:
        app.dependency_overrides.clear()


def test_delayed_database_error_returns_503_without_leaking_details(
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
            res = client.get("/api/orders/delayed")
            assert res.status_code == 503
            body = res.json()
            assert body == {"detail": "Database is currently unavailable."}
            detail_lower = body["detail"].lower()
            assert "sqlite" not in detail_lower
            assert "select" not in detail_lower
            assert str(empty_db).lower() not in detail_lower
    finally:
        app.dependency_overrides.clear()
