"""Automated tests for GET /api/tickets and GET /api/tickets/{ticket_id}."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.database import db_connection, init_db
from backend.main import app
from backend.routes.orders import get_db

EXPECTED_TICKET_KEYS = {
    "ticket_id",
    "customer_phone",
    "customer_name",
    "created_at",
    "channel",
    "message",
    "status",
    "open_ticket_count",
    "has_multiple_open_tickets",
    "latest_order",
    "suggested_reply",
}

EXPECTED_LATEST_ORDER_KEYS = {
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
    "is_delayed",
}


def _seed_tickets_test_db(db_path: Path) -> None:
    """Create and seed an isolated SQLite DB for support ticket API tests."""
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
                # Asha R: two orders with equal latest timestamp -> tie-break DB10010 < DB10020
                (
                    "DB10020",
                    "9876500011",
                    "2026-12-01T10:00:00",
                    "2026-12-01T12:00:00",
                    "shipped",
                    "Delhivery",
                    "AWB10020",
                    "560034",
                    "Cold Brew 6-pack x1",
                    540,
                ),
                (
                    "DB10010",
                    "9876500011",
                    "2026-12-01T10:00:00",
                    "2026-12-01T11:00:00",
                    "shipped",
                    "BlueDart",
                    "AWB10010",
                    "560034",
                    "Instant Coffee x2",
                    498,
                ),
                # Older order for Asha R
                (
                    "DB10001",
                    "9876500011",
                    "2026-11-15T09:00:00",
                    "2026-11-16T09:00:00",
                    "delivered",
                    "DTDC",
                    "AWB10001",
                    "560034",
                    "French Roast x1",
                    499,
                ),
                # Vikram S: latest order is NOT delayed (shipped < 7 days ago)
                (
                    "DB20001",
                    "9876500022",
                    "2026-12-08T10:00:00",
                    "2026-12-09T10:00:00",
                    "shipped",
                    "Delhivery",
                    "AWB20001",
                    "400001",
                    "Cold Brew 12-pack x1",
                    999,
                ),
                # Meera K: intentionally has NO orders
            ],
        )
        conn.executemany(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                # Asha R: 2 open tickets + 1 closed ticket -> open_ticket_count = 2
                # T501 and T502 share created_at -> tie-break T501 before T502
                (
                    "T502",
                    "9876500011",
                    "2026-12-10T10:00:00",
                    "email",
                    "Still waiting for tracking update",
                    "open",
                ),
                (
                    "T501",
                    "9876500011",
                    "2026-12-10T10:00:00",
                    "whatsapp",
                    "Where is my order?",
                    "open",
                ),
                (
                    "T500",
                    "9876500011",
                    "2026-11-20T09:00:00",
                    "web",
                    "Old resolved question",
                    "closed",
                ),
                # Vikram S: 1 open ticket + 1 closed ticket -> open_ticket_count = 1 (not multiple)
                (
                    "T503",
                    "9876500022",
                    "2026-12-09T15:00:00",
                    "whatsapp",
                    "Can I change delivery address?",
                    "open",
                ),
                (
                    "T504",
                    "9876500022",
                    "2026-12-05T11:00:00",
                    "email",
                    "Previous closed ticket",
                    "closed",
                ),
                # Meera K: 1 open ticket, 0 orders -> latest_order = None
                (
                    "T505",
                    "9876500033",
                    "2026-12-11T07:00:00",
                    "web",
                    "Do you deliver to 110001?",
                    "open",
                ),
            ],
        )


@pytest.fixture()
def tickets_client(tmp_path: Path) -> Iterator[TestClient]:
    """Provide a TestClient wired to an isolated temporary SQLite DB."""
    db_file = tmp_path / "tickets_test.db"
    _seed_tickets_test_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_default_open_tickets_sorting_enrichment_and_flags(
    tickets_client: TestClient,
) -> None:
    res = tickets_client.get("/api/tickets")
    assert res.status_code == 200
    data = res.json()

    assert data["as_of"] == "2026-12-11T08:00:00"
    assert data["status"] == "open"
    assert data["total_tickets"] == 4
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1

    # Sorted by created_at DESC, ticket_id ASC
    assert [t["ticket_id"] for t in data["tickets"]] == ["T505", "T501", "T502", "T503"]

    for ticket in data["tickets"]:
        assert set(ticket.keys()) == EXPECTED_TICKET_KEYS
        assert ticket["status"] == "open"

    meera, asha_1, asha_2, vikram = data["tickets"]

    # Customer without orders
    assert meera["customer_name"] == "Meera K"
    assert meera["open_ticket_count"] == 1
    assert meera["has_multiple_open_tickets"] is False
    assert meera["latest_order"] is None

    # Customer with 2 open + 1 closed -> open_ticket_count=2, latest_order tie-broken & delayed
    for t in (asha_1, asha_2):
        assert t["customer_name"] == "Asha R"
        assert t["open_ticket_count"] == 2
        assert t["has_multiple_open_tickets"] is True
        assert t["latest_order"] is not None
        assert set(t["latest_order"].keys()) == EXPECTED_LATEST_ORDER_KEYS
        assert t["latest_order"]["order_id"] == "DB10010"
        assert t["latest_order"]["is_delayed"] is True

    # Customer with 1 open + 1 closed -> closed excluded from open_ticket_count
    assert vikram["customer_name"] == "Vikram S"
    assert vikram["open_ticket_count"] == 1
    assert vikram["has_multiple_open_tickets"] is False
    assert vikram["latest_order"]["order_id"] == "DB20001"
    assert vikram["latest_order"]["is_delayed"] is False


def test_status_filters_closed_and_all(tickets_client: TestClient) -> None:
    closed_res = tickets_client.get("/api/tickets", params={"status": "closed"})
    assert closed_res.status_code == 200
    closed_data = closed_res.json()
    assert closed_data["status"] == "closed"
    assert closed_data["total_tickets"] == 2
    assert [t["ticket_id"] for t in closed_data["tickets"]] == ["T504", "T500"]
    # Customer-level open_ticket_count remains consistent even when viewing closed tickets
    t504, t500 = closed_data["tickets"]
    assert t504["open_ticket_count"] == 1
    assert t504["has_multiple_open_tickets"] is False
    assert t500["open_ticket_count"] == 2
    assert t500["has_multiple_open_tickets"] is True

    all_res = tickets_client.get("/api/tickets", params={"status": "all"})
    assert all_res.status_code == 200
    all_data = all_res.json()
    assert all_data["status"] == "all"
    assert all_data["total_tickets"] == 6
    assert [t["ticket_id"] for t in all_data["tickets"]] == [
        "T505",
        "T501",
        "T502",
        "T503",
        "T504",
        "T500",
    ]


def test_tickets_pagination(tickets_client: TestClient) -> None:
    p1 = tickets_client.get("/api/tickets", params={"page": 1, "page_size": 2}).json()
    p2 = tickets_client.get("/api/tickets", params={"page": 2, "page_size": 2}).json()
    p3 = tickets_client.get("/api/tickets", params={"page": 3, "page_size": 2}).json()

    assert p1["total_tickets"] == 4
    assert p1["total_pages"] == 2
    assert [t["ticket_id"] for t in p1["tickets"]] == ["T505", "T501"]
    assert [t["ticket_id"] for t in p2["tickets"]] == ["T502", "T503"]
    assert p3["tickets"] == []


def test_ticket_detail_lookup_and_normalization(tickets_client: TestClient) -> None:
    res = tickets_client.get("/api/tickets/  t501  ")
    assert res.status_code == 200
    ticket = res.json()
    assert set(ticket.keys()) == EXPECTED_TICKET_KEYS
    assert ticket["ticket_id"] == "T501"
    assert ticket["customer_name"] == "Asha R"
    assert ticket["open_ticket_count"] == 2
    assert ticket["has_multiple_open_tickets"] is True
    assert ticket["latest_order"]["order_id"] == "DB10010"
    assert ticket["latest_order"]["is_delayed"] is True


def test_unknown_ticket_id_returns_404(tickets_client: TestClient) -> None:
    res = tickets_client.get("/api/tickets/T99999")
    assert res.status_code == 404
    assert res.json() == {"detail": "Ticket not found."}


@pytest.mark.parametrize(
    "params",
    [
        {"status": "pending"},
        {"page": 0},
        {"page": -1},
        {"page_size": 0},
        {"page_size": 101},
        {"page": "abc"},
    ],
)
def test_invalid_list_query_parameters_return_422(
    tickets_client: TestClient,
    params: dict[str, object],
) -> None:
    res = tickets_client.get("/api/tickets", params=params)
    assert res.status_code == 422


@pytest.mark.parametrize("bad_id", ["%20%20%20", "T" * 65])
def test_invalid_or_long_ticket_id_returns_422(
    tickets_client: TestClient,
    bad_id: str,
) -> None:
    res = tickets_client.get(f"/api/tickets/{bad_id}")
    assert res.status_code == 422


def test_empty_tickets_result(tmp_path: Path) -> None:
    db_file = tmp_path / "empty_tickets.db"
    init_db(db_file)

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/tickets")
            assert res.status_code == 200
            assert res.json() == {
                "as_of": "2026-12-11T08:00:00",
                "status": "open",
                "total_tickets": 0,
                "page": 1,
                "page_size": 20,
                "total_pages": 0,
                "tickets": [],
            }
    finally:
        app.dependency_overrides.clear()


def test_sql_injection_ticket_id_is_safe(tickets_client: TestClient) -> None:
    res = tickets_client.get("/api/tickets/' OR '1'='1'; DROP TABLE tickets; --")
    assert res.status_code == 404

    follow_up = tickets_client.get("/api/tickets")
    assert follow_up.status_code == 200
    assert follow_up.json()["total_tickets"] == 4


def test_tickets_database_error_returns_503_without_leaking_details(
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
            for url in ("/api/tickets", "/api/tickets/T501"):
                res = client.get(url)
                assert res.status_code == 503
                body = res.json()
                assert body == {"detail": "Database is currently unavailable."}
                detail_lower = body["detail"].lower()
                assert "sqlite" not in detail_lower
                assert "select" not in detail_lower
                assert str(empty_db).lower() not in detail_lower
    finally:
        app.dependency_overrides.clear()
