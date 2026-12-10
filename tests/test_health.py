"""Tests for the Daily Brew API health endpoint."""

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_check_returns_ok() -> None:
    """Verify GET /api/health returns HTTP 200 and expected payload."""
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "daily-brew-api",
    }
