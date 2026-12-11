"""Automated tests for GET /api/orders/search using isolated temporary SQLite DBs."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.database import db_connection, init_db
from backend.main import app
from backend.routes.orders import get_db

EXPECTED_ORDER_KEYS = {
    "order_id",
    "customer_phone",
    "created_at",
    "shipped_at",
    "status",
    "courier",
    "awb",
    "pincode",
    "items",
    "total",
}


def _seed_test_db(db_path: Path) -> None:
    """Create and seed an isolated SQLite database for order search tests."""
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
                (
                    "DB10231",
                    "9876500011",
                    "2026-11-20T10:12:00",
                    "2026-11-21T10:12:00",
                    "shipped",
                    "Delhivery",
                    "DL883201",
                    "560034",
                    "Cold Brew 6-pack x1",
                    540,
                ),
                (
                    "DB10232",
                    "9876500011",
                    "2026-11-25T09:05:00",
                    None,
                    "packed",
                    None,
                    None,
                    "560034",
                    "Instant Coffee x3",
                    747,
                ),
                (
                    "DB10230",
                    "9876500011",
                    "2026-11-25T09:05:00",
                    "2026-11-25T14:00:00",
                    "delivered",
                    "BlueDart",
                    "BD771100",
                    "560034",
                    "French Roast 250g x1",
                    499,
                ),
                (
                    "DB20001",
                    "9876500022",
                    "2026-11-22T12:00:00",
                    "2026-11-23T09:00:00",
                    "delivered",
                    "Delhivery",
                    "DL990011",
                    "400001",
                    "Cold Brew 12-pack x1",
                    999,
                ),
            ],
        )


@pytest.fixture()
def orders_client(tmp_path: Path) -> Iterator[TestClient]:
    """Provide a TestClient wired to an isolated temporary SQLite database."""
    db_file = tmp_path / "orders_test.db"
    _seed_test_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_search_by_phone_returns_full_sorted_history_and_null_fields(
    orders_client: TestClient,
) -> None:
    response = orders_client.get("/api/orders/search", params={"q": "9876500011"})
    assert response.status_code == 200
    payload = response.json()

    assert payload["query"] == "9876500011"
    assert payload["matched_by"] == "phone"
    assert payload["customer"] == {
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
    }
    assert payload["total_orders"] == 3

    order_ids = [order["order_id"] for order in payload["orders"]]
    # Newest first (2026-11-25T09:05:00 before 2026-11-20T10:12:00),
    # with order_id ascending tie-breaker (DB10230 before DB10232).
    assert order_ids == ["DB10230", "DB10232", "DB10231"]

    for order in payload["orders"]:
        assert set(order.keys()) == EXPECTED_ORDER_KEYS

    packed_order = payload["orders"][1]
    assert packed_order["order_id"] == "DB10232"
    assert packed_order["status"] == "packed"
    assert packed_order["shipped_at"] is None
    assert packed_order["courier"] is None
    assert packed_order["awb"] is None


def test_search_by_phone_order_id_and_awb_resolve_to_same_customer_and_orders(
    orders_client: TestClient,
) -> None:
    phone_res = orders_client.get("/api/orders/search", params={"q": "9876500011"})
    order_res = orders_client.get("/api/orders/search", params={"q": "DB10231"})
    awb_res = orders_client.get("/api/orders/search", params={"q": "DL883201"})

    assert phone_res.status_code == 200
    assert order_res.status_code == 200
    assert awb_res.status_code == 200

    phone_data = phone_res.json()
    order_data = order_res.json()
    awb_data = awb_res.json()

    assert order_data["matched_by"] == "order_id"
    assert awb_data["matched_by"] == "awb"

    assert phone_data["customer"] == order_data["customer"] == awb_data["customer"]
    assert phone_data["total_orders"] == order_data["total_orders"] == awb_data["total_orders"] == 3
    assert phone_data["orders"] == order_data["orders"] == awb_data["orders"]


def test_whitespace_and_lowercase_normalization(orders_client: TestClient) -> None:
    order_res = orders_client.get("/api/orders/search", params={"q": "  db10231 \t"})
    awb_res = orders_client.get("/api/orders/search", params={"q": "  dl883201  "})

    assert order_res.status_code == 200
    assert order_res.json()["query"] == "db10231"
    assert order_res.json()["matched_by"] == "order_id"
    assert order_res.json()["customer"]["customer_phone"] == "9876500011"

    assert awb_res.status_code == 200
    assert awb_res.json()["query"] == "dl883201"
    assert awb_res.json()["matched_by"] == "awb"
    assert awb_res.json()["customer"]["customer_phone"] == "9876500011"


def test_deterministic_precedence_when_identifier_matches_multiple_types(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "precedence.db"
    init_db(db_file)
    with db_connection(db_file) as conn:
        conn.executemany(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            [
                ("1234567890", "Phone Owner"),
                ("9999999999", "Order Owner"),
            ],
        )
        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "1234567890",
                "9999999999",
                "2026-11-20T10:00:00",
                None,
                "packed",
                None,
                None,
                "560034",
                "Cold Brew x1",
                200,
            ),
        )

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/orders/search", params={"q": "1234567890"})
            assert res.status_code == 200
            data = res.json()
            assert data["matched_by"] == "phone"
            assert data["customer"]["customer_name"] == "Phone Owner"
    finally:
        app.dependency_overrides.clear()


def test_unknown_identifier_returns_404(orders_client: TestClient) -> None:
    res = orders_client.get("/api/orders/search", params={"q": "DB99999"})
    assert res.status_code == 404
    assert res.json() == {"detail": "No matching customer or order found."}


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"q": ""},
        {"q": "   \t\n  "},
        {"q": "A" * 65},
        {"q": "A" * 200},
    ],
)
def test_missing_blank_and_excessively_long_queries_return_422(
    orders_client: TestClient,
    params: dict[str, str],
) -> None:
    res = orders_client.get("/api/orders/search", params=params)
    assert res.status_code == 422


def test_sql_injection_input_is_safe_and_returns_404(orders_client: TestClient) -> None:
    res = orders_client.get(
        "/api/orders/search",
        params={"q": "' OR '1'='1'; DROP TABLE orders; --"},
    )
    assert res.status_code == 404

    # Verify database remains intact after injection attempt.
    follow_up = orders_client.get("/api/orders/search", params={"q": "9876500011"})
    assert follow_up.status_code == 200
    assert follow_up.json()["total_orders"] == 3


def test_database_error_returns_503_without_leaking_details(tmp_path: Path) -> None:
    # Uninitialized database (missing tables) triggers sqlite3.OperationalError on query.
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
            res = client.get("/api/orders/search", params={"q": "9876500011"})
            assert res.status_code == 503
            body = res.json()
            assert body == {"detail": "Database is currently unavailable."}
            detail_lower = body["detail"].lower()
            assert "sqlite" not in detail_lower
            assert "select" not in detail_lower
            assert str(empty_db).lower() not in detail_lower
    finally:
        app.dependency_overrides.clear()
