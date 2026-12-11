"""Cross-endpoint backend integration and regression tests for Phase 8."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from backend.database import db_connection, init_db
from backend.main import app
from backend.routes.orders import get_db
from backend.services.chat import get_shared_chat_cache


def _seed_integration_db(db_path: Path) -> None:
    """Seed an isolated SQLite DB to test cross-endpoint consistency."""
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
                # Asha R: latest order is delayed (shipped 10 days before 2026-12-11T08:00:00)
                (
                    "DB10233",
                    "9876500011",
                    "2026-12-01T09:00:00",
                    "2026-12-01T12:00:00",
                    "shipped",
                    "Delhivery",
                    "DL883202",
                    "560034",
                    "Instant Coffee x3",
                    747,
                ),
                (
                    "DB10231",
                    "9876500011",
                    "2026-11-20T10:12:00",
                    "2026-11-21T10:12:00",
                    "delivered",
                    "Delhivery",
                    "DL883201",
                    "560034",
                    "Cold Brew 6-pack x1",
                    540,
                ),
                # Vikram S: latest order is packed (not delayed)
                (
                    "DB20001",
                    "9876500022",
                    "2026-12-10T10:00:00",
                    None,
                    "packed",
                    None,
                    None,
                    "400001",
                    "Cold Brew 12-pack x1",
                    999,
                ),
            ],
        )
        conn.executemany(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ("T501", "9876500011", "2026-12-10T11:00:00", "whatsapp", "Where is my order?", "open"),
                ("T502", "9876500011", "2026-12-10T12:00:00", "email", "Still waiting", "open"),
                ("T503", "9876500022", "2026-12-09T10:00:00", "web", "Order packed?", "closed"),
            ],
        )


@pytest.fixture()
def integration_client(tmp_path: Path) -> Iterator[TestClient]:
    """Provide a TestClient wired to an isolated temporary DB and clean chat cache."""
    db_file = tmp_path / "integration.db"
    _seed_integration_db(db_file)
    get_shared_chat_cache().clear()

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        get_shared_chat_cache().clear()


def test_cross_endpoint_consistency_across_orders_tickets_and_summary(
    integration_client: TestClient,
) -> None:
    summary = integration_client.get("/api/support/summary").json()
    delayed = integration_client.get("/api/orders/delayed").json()
    open_tickets = integration_client.get("/api/tickets", params={"status": "open"}).json()
    closed_tickets = integration_client.get("/api/tickets", params={"status": "closed"}).json()
    all_tickets = integration_client.get("/api/tickets", params={"status": "all"}).json()

    assert summary["delayed_shipments"] == delayed["total_delayed"] == 1
    assert summary["open_tickets"] == open_tickets["total_tickets"] == 2
    assert summary["closed_tickets"] == closed_tickets["total_tickets"] == 1
    assert summary["total_tickets"] == all_tickets["total_tickets"] == 3

    multi_open_customers = {
        t["customer_phone"]
        for t in all_tickets["tickets"]
        if t["has_multiple_open_tickets"]
    }
    assert summary["customers_with_multiple_open_tickets"] == len(multi_open_customers) == 1

    # Ticket detail latest_order matches order search newest order and delayed flag
    t501 = integration_client.get("/api/tickets/T501").json()
    search_asha = integration_client.get("/api/orders/search", params={"q": "9876500011"}).json()
    assert t501["latest_order"]["order_id"] == search_asha["orders"][0]["order_id"] == "DB10233"
    assert t501["latest_order"]["is_delayed"] is True
    assert delayed["orders"][0]["order_id"] == "DB10233"
    assert "DB10233" in t501["suggested_reply"]
    assert "Delhivery" in t501["suggested_reply"]


def test_openapi_registers_all_eight_endpoints_and_cors_supports_frontend(
    integration_client: TestClient,
) -> None:
    docs_res = integration_client.get("/docs")
    assert docs_res.status_code == 200

    schema = integration_client.get("/openapi.json").json()
    paths = set(schema["paths"].keys())
    expected_paths = {
        "/api/health",
        "/api/orders/search",
        "/api/orders/delayed",
        "/api/tickets",
        "/api/tickets/{ticket_id}",
        "/api/support/summary",
        "/api/chat",
        "/api/analytics",
    }
    assert expected_paths.issubset(paths)

    cors_res = integration_client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors_res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_chat_endpoint_never_passes_customer_db_data_to_llm(
    integration_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    captured: dict[str, str] = {}

    def fake_call_llm(system: str, user: str) -> tuple[str, int, int]:
        captured["system"] = system
        captured["user"] = user
        return "Store cold brew at 2-6°C for up to 7 days.", 180, 12

    with patch("optimized.call_llm", side_effect=fake_call_llm):
        res = integration_client.post(
            "/api/chat",
            json={"question": "How long does cold brew last after opening?"},
        )

    assert res.status_code == 200
    assert "9876500011" not in captured["system"]
    assert "Asha R" not in captured["system"]
    assert "DB10233" not in captured["system"]
