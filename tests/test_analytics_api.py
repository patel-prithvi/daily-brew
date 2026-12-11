"""Automated tests for GET /api/analytics using official files and isolated fixtures."""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.routes.analytics import get_analytics_paths
from backend.services.analytics import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_OPTIMIZED_PATH,
    DEFAULT_QUESTIONS_PATH,
    _pct_reduction,
)

client = TestClient(app)


def _write_valid_fixtures(tmp_path: Path) -> tuple[Path, Path, Path]:
    questions = [f"Question {i}?" for i in range(1, 16)]
    q_path = tmp_path / "questions.txt"
    q_path.write_text("\n".join(questions) + "\n", encoding="utf-8")

    baseline = [
        {
            "question": q,
            "answer": f"Baseline answer {i}",
            "input_tokens": 1000,
            "output_tokens": 100,
            "latency_s": 2.0,
        }
        for i, q in enumerate(questions, 1)
    ]
    optimized = [
        {
            "question": q,
            "answer": f"Optimized answer {i}",
            "input_tokens": 200 if i <= 13 else 0,
            "output_tokens": 50 if i <= 13 else 0,
            "latency_s": 1.0 if i <= 13 else 0.0,
            "route": "bm25_llm" if i <= 13 else ("order_status" if i == 14 else "no_context"),
            "retrieved_ids": ["kb-001"] if i <= 13 else [],
            "cache_hit": False,
        }
        for i, q in enumerate(questions, 1)
    ]
    b_path = tmp_path / "baseline.json"
    o_path = tmp_path / "optimized.json"
    b_path.write_text(json.dumps(baseline), encoding="utf-8")
    o_path.write_text(json.dumps(optimized), encoding="utf-8")
    return b_path, o_path, q_path


@pytest.fixture()
def override_paths():
    """Helper fixture to temporarily override analytics file paths."""
    def _apply(paths: tuple[Path, Path, Path]) -> None:
        app.dependency_overrides[get_analytics_paths] = lambda: paths

    yield _apply
    app.dependency_overrides.clear()


def test_official_analytics_metrics_costs_routes_and_per_question() -> None:
    res = client.get("/api/analytics")
    assert res.status_code == 200
    data = res.json()

    # Pricing assumptions
    pricing = data["pricing_assumptions"]
    assert pricing["model"] == "gemini-3.5-flash-lite"
    assert pricing["input_usd_per_million_tokens"] == 0.30
    assert pricing["output_usd_per_million_tokens"] == 2.50
    assert pricing["usd_to_inr_rate"] == 90.0
    assert pricing["is_live_pricing"] is False

    # Baseline metrics
    b = data["baseline"]
    assert b["question_count"] == 15
    assert b["total_input_tokens"] == 15284
    assert b["total_output_tokens"] == 498
    assert b["total_tokens"] == 15782
    assert b["logical_llm_calls"] == 15
    assert b["api_free_responses"] == 0
    assert b["good_answers"] == 14
    assert b["quality_percentage"] == 93.33
    assert b["estimated_cost_per_1000_inr"] == 34.98

    # Optimized metrics
    o = data["optimized"]
    assert o["question_count"] == 15
    assert o["total_input_tokens"] == 3295
    assert o["total_output_tokens"] == 467
    assert o["total_tokens"] == 3762
    assert o["logical_llm_calls"] == 13
    assert o["api_free_responses"] == 2
    assert o["good_answers"] == 15
    assert o["quality_percentage"] == 100.0
    assert o["estimated_cost_per_1000_inr"] == 12.94

    # Comparison percentages
    comp = data["comparison"]
    assert comp["input_token_reduction_percentage"] == 78.44
    assert comp["output_token_reduction_percentage"] == 6.22
    assert comp["total_token_reduction_percentage"] == 76.16
    assert comp["average_latency_reduction_percentage"] == 79.62
    assert comp["median_latency_reduction_percentage"] == 42.86
    assert comp["estimated_cost_reduction_percentage"] == 63.02
    assert comp["logical_llm_call_reduction_percentage"] == 13.33
    assert comp["quality_improvement_percentage_points"] == 6.67

    # Route distribution
    assert data["route_distribution"] == {
        "bm25_llm": 13,
        "order_status": 1,
        "cache_hit": 0,
        "no_context": 1,
    }

    # Per-question comparison
    assert len(data["per_question"]) == 15
    assert data["per_question"][7]["baseline_quality_score"] == 0
    assert data["per_question"][7]["optimized_quality_score"] == 1

    # Metadata & limitations
    assert data["metadata"]["is_live_monitoring"] is False
    assert len(data["metadata"]["limitations"]) >= 5


def test_missing_benchmark_file_returns_503_safely(
    tmp_path: Path,
    override_paths,
) -> None:
    missing = tmp_path / "does_not_exist.json"
    override_paths((missing, DEFAULT_OPTIMIZED_PATH, DEFAULT_QUESTIONS_PATH))

    res = client.get("/api/analytics")
    assert res.status_code == 503
    body = res.json()
    assert body == {"detail": "Benchmark analytics data is currently unavailable."}
    assert str(tmp_path) not in body["detail"]


def test_malformed_json_returns_503_safely(
    tmp_path: Path,
    override_paths,
) -> None:
    b_path, o_path, q_path = _write_valid_fixtures(tmp_path)
    b_path.write_text("{not valid json", encoding="utf-8")
    override_paths((b_path, o_path, q_path))

    res = client.get("/api/analytics")
    assert res.status_code == 503
    assert res.json() == {"detail": "Benchmark analytics data is currently unavailable."}


def test_mismatched_question_order_returns_503(
    tmp_path: Path,
    override_paths,
) -> None:
    b_path, o_path, q_path = _write_valid_fixtures(tmp_path)
    data = json.loads(o_path.read_text(encoding="utf-8"))
    data[0]["question"], data[1]["question"] = data[1]["question"], data[0]["question"]
    o_path.write_text(json.dumps(data), encoding="utf-8")
    override_paths((b_path, o_path, q_path))

    res = client.get("/api/analytics")
    assert res.status_code == 503


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("input_tokens", -1),
        ("input_tokens", True),
        ("output_tokens", "10"),
        ("latency_s", -0.1),
        ("latency_s", False),
    ],
)
def test_invalid_token_or_latency_values_return_503(
    tmp_path: Path,
    override_paths,
    field: str,
    bad_value: object,
) -> None:
    b_path, o_path, q_path = _write_valid_fixtures(tmp_path)
    data = json.loads(b_path.read_text(encoding="utf-8"))
    data[0][field] = bad_value
    b_path.write_text(json.dumps(data), encoding="utf-8")
    override_paths((b_path, o_path, q_path))

    res = client.get("/api/analytics")
    assert res.status_code == 503


def test_incorrect_question_count_returns_503(
    tmp_path: Path,
    override_paths,
) -> None:
    b_path, o_path, q_path = _write_valid_fixtures(tmp_path)
    data = json.loads(b_path.read_text(encoding="utf-8"))
    b_path.write_text(json.dumps(data[:14]), encoding="utf-8")
    override_paths((b_path, o_path, q_path))

    res = client.get("/api/analytics")
    assert res.status_code == 503


def test_zero_denominator_handling(tmp_path: Path, override_paths) -> None:
    assert _pct_reduction(Decimal("0"), Decimal("0")) == 0.0
    assert _pct_reduction(Decimal("0"), Decimal("10")) == 0.0

    b_path, o_path, q_path = _write_valid_fixtures(tmp_path)
    b_data = json.loads(b_path.read_text(encoding="utf-8"))
    for item in b_data:
        item["input_tokens"] = 0
        item["output_tokens"] = 0
        item["latency_s"] = 0.0
    b_path.write_text(json.dumps(b_data), encoding="utf-8")
    override_paths((b_path, o_path, q_path))

    res = client.get("/api/analytics")
    assert res.status_code == 200
    comp = res.json()["comparison"]
    assert comp["input_token_reduction_percentage"] == 0.0
    assert comp["output_token_reduction_percentage"] == 0.0
    assert comp["total_token_reduction_percentage"] == 0.0
    assert comp["average_latency_reduction_percentage"] == 0.0
    assert comp["median_latency_reduction_percentage"] == 0.0
    assert comp["estimated_cost_reduction_percentage"] == 0.0
