"""Regression tests for SQLite per-request thread safety under FastAPI."""

from __future__ import annotations

from collections.abc import Iterator
import concurrent.futures
import json
import socket
import sqlite3
import threading
import time
import urllib.error
import urllib.request

from fastapi.testclient import TestClient
import uvicorn

from backend.main import app
from backend.routes.orders import get_db


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _start_test_server() -> tuple[uvicorn.Server, threading.Thread, str]:
    port = _find_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{base_url}/api/health", timeout=1) as resp:
                if resp.status == 200:
                    return server, thread, base_url
        except Exception:
            time.sleep(0.05)
    raise RuntimeError("Test Uvicorn server did not start in time.")


def _fetch_status_and_json(url: str) -> tuple[int, dict]:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def test_repeated_support_summary_requests() -> None:
    """At least 30 sequential requests to /api/support/summary should all return 200."""
    client = TestClient(app)
    for _ in range(30):
        resp = client.get("/api/support/summary")
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["total_orders"] == 1000
        assert payload["total_tickets"] == 200


def test_concurrent_support_summary_against_uvicorn() -> None:
    """30 concurrent requests to /api/support/summary must not trigger SQLite thread errors."""
    server, thread, base_url = _start_test_server()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            results = list(
                pool.map(
                    lambda _: _fetch_status_and_json(f"{base_url}/api/support/summary"),
                    range(30),
                )
            )
        assert len(results) == 30
        for status, payload in results:
            assert status == 200
            assert payload["total_orders"] == 1000
    finally:
        server.should_exit = True
        thread.join(timeout=3)


def test_concurrent_mixed_support_endpoints_against_uvicorn() -> None:
    """Concurrent requests across summary, orders, and tickets must all succeed."""
    server, thread, base_url = _start_test_server()
    endpoints = [
        "/api/support/summary",
        "/api/orders/search?q=9876500011",
        "/api/orders/delayed?page=1&page_size=20",
        "/api/tickets?status=open&page=1&page_size=20",
        "/api/tickets/T501",
    ]
    urls = [f"{base_url}{endpoints[i % len(endpoints)]}" for i in range(30)]
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            results = list(pool.map(_fetch_status_and_json, urls))
        assert len(results) == 30
        assert all(status == 200 for status, _ in results)
    finally:
        server.should_exit = True
        thread.join(timeout=3)


def test_genuine_database_unavailable_returns_safe_503() -> None:
    """Genuine sqlite3.OperationalError still returns 503 without leaking details."""
    class _BrokenConnection:
        def execute(self, *_args: object, **_kwargs: object) -> object:
            raise sqlite3.OperationalError("simulated disk I/O failure at /secret/path.db")

    def override_broken_db() -> Iterator[_BrokenConnection]:
        yield _BrokenConnection()

    app.dependency_overrides[get_db] = override_broken_db
    try:
        client = TestClient(app)
        resp = client.get("/api/support/summary")
        assert resp.status_code == 503
        body = resp.json()
        assert body["detail"] == "Database is currently unavailable."
        assert "simulated disk I/O" not in resp.text
        assert "/secret/path.db" not in resp.text
    finally:
        app.dependency_overrides.clear()
