"""Automated tests for deterministic suggested reply generation and ticket API integration."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.database import db_connection, init_db
from backend.main import app
from backend.routes.orders import get_db
from backend.services.replies import generate_suggested_reply


def _make_order(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "order_id": "DB10231",
        "customer_phone": "9876500011",
        "created_at": "2026-12-01T10:00:00",
        "shipped_at": "2026-12-02T10:00:00",
        "status": "shipped",
        "courier": "Delhivery",
        "awb": "DL883201",
        "pincode": "560034",
        "items": "Cold Brew 6-pack x1",
        "total": 540,
        "is_delayed": False,
    }
    base.update(overrides)
    return base


def test_packed_order_reply() -> None:
    order = _make_order(status="packed", shipped_at=None, courier=None, awb=None)
    reply = generate_suggested_reply("Asha R", "Where is my order?", order)

    assert "Asha R" in reply
    assert "DB10231" in reply
    assert "packed" in reply.lower()
    assert "awaiting shipment" in reply.lower()
    assert "None" not in reply
    assert "null" not in reply.lower()


def test_shipped_order_reply() -> None:
    order = _make_order(status="shipped", is_delayed=False)
    reply = generate_suggested_reply("Asha R", "Can I get tracking details?", order)

    assert "Asha R" in reply
    assert "DB10231" in reply
    assert "Delhivery" in reply
    assert "DL883201" in reply
    assert "http" not in reply.lower()


def test_delayed_shipment_reply() -> None:
    order = _make_order(status="shipped", is_delayed=True)
    reply = generate_suggested_reply("Asha R", "Why is my parcel taking so long?", order)

    lower = reply.lower()
    assert "delay" in lower
    assert "apologize" in lower
    assert "DB10231" in reply
    assert "Delhivery" in reply
    assert "DL883201" in reply
    assert "investigate" in lower
    assert "compensation" not in lower
    assert "escalated" not in lower


def test_delivered_order_reply() -> None:
    order = _make_order(status="delivered", is_delayed=False)
    reply = generate_suggested_reply("Vikram S", "Order status check", order)

    assert "Vikram S" in reply
    assert "DB10231" in reply
    assert "delivered" in reply.lower()


def test_delivered_but_not_received_complaint() -> None:
    order = _make_order(status="delivered", is_delayed=False)
    reply = generate_suggested_reply(
        "Vikram S",
        "It shows delivered but I have not received my package!",
        order,
    )

    lower = reply.lower()
    assert "apologize" in lower
    assert "delivered" in lower
    assert "investigate" in lower
    assert "Vikram S" in reply


def test_returned_order_reply() -> None:
    order = _make_order(status="returned", is_delayed=False)
    reply = generate_suggested_reply("Meera K", "My order was returned", order)

    lower = reply.lower()
    assert "Meera K" in reply
    assert "DB10231" in reply
    assert "returned" in lower
    assert "next steps" in lower
    assert "approved" not in lower
    assert "guaranteed" not in lower


def test_customer_without_orders_reply() -> None:
    reply = generate_suggested_reply("Meera K", "Do you deliver to 110001?", None)

    assert "Meera K" in reply
    assert "order id" in reply.lower()
    assert "None" not in reply
    assert "null" not in reply.lower()


def test_missing_optional_shipment_information_never_shows_none() -> None:
    order = _make_order(status="shipped", courier=None, awb=None, is_delayed=False)
    reply = generate_suggested_reply("Asha R", "Tracking?", order)

    assert "DB10231" in reply
    assert "None" not in reply
    assert "null" not in reply.lower()


def test_angry_customer_complaint_has_empathy() -> None:
    order = _make_order(status="shipped", is_delayed=False)
    reply = generate_suggested_reply(
        "Asha R",
        "This is ridiculous and unacceptable, worst service ever!",
        order,
    )

    assert "apologize" in reply.lower()


def test_refund_request_without_unsupported_promises() -> None:
    order = _make_order(status="delivered", is_delayed=False)
    reply = generate_suggested_reply(
        "Asha R",
        "Please issue my refund immediately.",
        order,
    )

    lower = reply.lower()
    assert "refund" in lower
    assert "review" in lower
    assert "approved" not in lower
    assert "processed" not in lower
    assert "guaranteed" not in lower


def test_damaged_product_complaint() -> None:
    order = _make_order(status="delivered", is_delayed=False)
    reply = generate_suggested_reply(
        "Asha R",
        "The bottle arrived damaged and leaking everywhere.",
        order,
    )

    lower = reply.lower()
    assert "apologize" in lower
    assert "photos" in lower
    assert "review" in lower


def test_explicitly_referenced_different_order_id() -> None:
    latest = _make_order(order_id="DB10233", status="packed", shipped_at=None, courier=None, awb=None)
    reply = generate_suggested_reply(
        "Asha R",
        "My older order DB10231 has not arrived yet.",
        latest,
    )

    assert "DB10231" in reply
    assert "DB10233" not in reply
    assert "confirm" in reply.lower() or "review" in reply.lower()


def test_deterministic_output() -> None:
    order = _make_order(status="shipped", is_delayed=True)
    first = generate_suggested_reply("Asha R", "Where is my order?", order)
    second = generate_suggested_reply("Asha R", "Where is my order?", order)
    assert first == second


def test_suggested_reply_included_in_ticket_list_and_detail_endpoints(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "replies_api.db"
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
            (
                "DB10233",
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
        )
        conn.execute(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "T501",
                "9876500011",
                "2026-11-26T11:00:00",
                "whatsapp",
                "Where is my order?",
                "open",
            ),
        )

    def override_get_db() -> Iterator[sqlite3.Connection]:
        with db_connection(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            list_res = client.get("/api/tickets").json()
            detail_res = client.get("/api/tickets/T501").json()

            assert len(list_res["tickets"]) == 1
            listed_reply = list_res["tickets"][0]["suggested_reply"]
            detail_reply = detail_res["suggested_reply"]

            assert isinstance(listed_reply, str) and len(listed_reply) > 0
            assert listed_reply == detail_reply
            assert "Asha R" in detail_reply
            assert "DB10233" in detail_reply
            assert "packed" in detail_reply.lower()
    finally:
        app.dependency_overrides.clear()
