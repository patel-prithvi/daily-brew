"""AI performance analytics service backed by official benchmark JSON files."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import json
import math
from pathlib import Path
from statistics import median
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_BASELINE_PATH = PROJECT_ROOT / "results_baseline.json"
DEFAULT_OPTIMIZED_PATH = PROJECT_ROOT / "results_optimized.json"
DEFAULT_QUESTIONS_PATH = PROJECT_ROOT / "eval" / "questions.txt"

EXPECTED_QUESTION_COUNT = 15
VALID_OPTIMIZED_ROUTES = ("bm25_llm", "order_status", "cache_hit", "no_context")
BASELINE_REQUIRED_KEYS = {"question", "answer", "input_tokens", "output_tokens", "latency_s"}
OPTIMIZED_REQUIRED_KEYS = BASELINE_REQUIRED_KEYS | {"route", "retrieved_ids", "cache_hit"}

# Pricing assumptions documented in eval/cost_analysis.md (verified Dec 11, 2026).
BENCHMARK_MODEL = "gemini-3.5-flash-lite"
INPUT_PRICE_PER_MILLION_USD = Decimal("0.30")
OUTPUT_PRICE_PER_MILLION_USD = Decimal("2.50")
USD_TO_INR_RATE = Decimal("90")
ONE_MILLION = Decimal("1000000")
ONE_THOUSAND = Decimal("1000")

# Manual binary rubric scores derived from eval/baseline_review.md and eval/optimized_review.md.
# Q8 scored 0 in baseline for omitting an empathetic opening for an upset customer.
BASELINE_QUALITY_SCORES: tuple[int, ...] = (1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1)
OPTIMIZED_QUALITY_SCORES: tuple[int, ...] = (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)


class AnalyticsDataError(Exception):
    """Raised when benchmark or evaluation files are missing, malformed, or inconsistent."""


def _round_decimal(value: Decimal, places: int = 2) -> float:
    quantum = Decimal("1") if places == 0 else Decimal(f"1.{'0' * places}")
    return float(value.quantize(quantum, rounding=ROUND_HALF_UP))


def _pct_reduction(baseline_val: Decimal, optimized_val: Decimal) -> float:
    if baseline_val == 0:
        return 0.0
    pct = ((baseline_val - optimized_val) / baseline_val) * Decimal("100")
    return _round_decimal(pct, 2)


def _is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_non_negative_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and float(value) >= 0.0
    )


def _load_json_list(path: Path) -> list[dict[str, Any]]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AnalyticsDataError("Benchmark result file could not be read.") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AnalyticsDataError("Benchmark result file contains malformed JSON.") from exc

    if not isinstance(data, list):
        raise AnalyticsDataError("Benchmark result file must contain a JSON array.")
    return data


def _load_questions(path: Path) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise AnalyticsDataError("Evaluation questions file could not be read.") from exc

    questions = [line.strip() for line in lines if line.strip()]
    if len(questions) != EXPECTED_QUESTION_COUNT:
        raise AnalyticsDataError("Evaluation questions file has an unexpected question count.")
    return questions


def _validate_dataset(
    records: list[dict[str, Any]],
    expected_questions: list[str],
    required_keys: set[str],
    is_optimized: bool,
) -> None:
    if len(records) != EXPECTED_QUESTION_COUNT:
        raise AnalyticsDataError("Benchmark dataset has an unexpected question count.")

    for idx, item in enumerate(records):
        if not isinstance(item, dict) or not required_keys.issubset(item.keys()):
            raise AnalyticsDataError("Benchmark record is missing required fields.")
        if item["question"] != expected_questions[idx]:
            raise AnalyticsDataError("Benchmark question order does not match evaluation dataset.")
        if not isinstance(item["answer"], str):
            raise AnalyticsDataError("Benchmark answer must be a string.")
        if not _is_non_negative_int(item["input_tokens"]) or not _is_non_negative_int(
            item["output_tokens"]
        ):
            raise AnalyticsDataError("Benchmark token counts must be non-negative integers.")
        if not _is_non_negative_number(item["latency_s"]):
            raise AnalyticsDataError("Benchmark latency must be a non-negative finite number.")
        if is_optimized:
            if item["route"] not in VALID_OPTIMIZED_ROUTES:
                raise AnalyticsDataError("Benchmark record contains an invalid route.")
            if not isinstance(item["retrieved_ids"], list):
                raise AnalyticsDataError("Benchmark retrieved_ids must be a list.")
            if not isinstance(item["cache_hit"], bool):
                raise AnalyticsDataError("Benchmark cache_hit must be a boolean.")


def _compute_cost_usd(total_input_tokens: int, total_output_tokens: int) -> Decimal:
    input_cost = (
        Decimal(total_input_tokens) / ONE_MILLION
    ) * INPUT_PRICE_PER_MILLION_USD
    output_cost = (
        Decimal(total_output_tokens) / ONE_MILLION
    ) * OUTPUT_PRICE_PER_MILLION_USD
    return input_cost + output_cost


def _summarize_run(
    records: list[dict[str, Any]],
    quality_scores: tuple[int, ...],
    is_optimized: bool,
) -> tuple[dict[str, Any], Decimal, Decimal, Decimal]:
    question_count = len(records)
    total_input = sum(int(r["input_tokens"]) for r in records)
    total_output = sum(int(r["output_tokens"]) for r in records)
    total_tokens = total_input + total_output

    latencies = [Decimal(str(r["latency_s"])) for r in records]
    avg_latency = sum(latencies) / Decimal(question_count)
    med_latency = Decimal(str(median(float(x) for x in latencies)))

    if is_optimized:
        logical_llm_calls = sum(1 for r in records if r["route"] == "bm25_llm")
    else:
        logical_llm_calls = question_count
    api_free_responses = question_count - logical_llm_calls

    total_cost_usd = _compute_cost_usd(total_input, total_output)
    cost_per_1000_usd = (total_cost_usd / Decimal(question_count)) * ONE_THOUSAND
    cost_per_1000_inr = cost_per_1000_usd * USD_TO_INR_RATE

    good_answers = sum(quality_scores)
    quality_pct = (Decimal(good_answers) / Decimal(question_count)) * Decimal("100")

    summary = {
        "question_count": question_count,
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_tokens": total_tokens,
        "average_input_tokens": _round_decimal(
            Decimal(total_input) / Decimal(question_count), 2
        ),
        "average_output_tokens": _round_decimal(
            Decimal(total_output) / Decimal(question_count), 2
        ),
        "average_latency_s": _round_decimal(avg_latency, 2),
        "median_latency_s": _round_decimal(med_latency, 2),
        "logical_llm_calls": logical_llm_calls,
        "api_free_responses": api_free_responses,
        "estimated_cost_per_1000_usd": _round_decimal(cost_per_1000_usd, 6),
        "estimated_cost_per_1000_inr": _round_decimal(cost_per_1000_inr, 2),
        "good_answers": good_answers,
        "quality_percentage": _round_decimal(quality_pct, 2),
    }
    return summary, total_cost_usd, avg_latency, med_latency


def get_analytics(
    baseline_path: Path = DEFAULT_BASELINE_PATH,
    optimized_path: Path = DEFAULT_OPTIMIZED_PATH,
    questions_path: Path = DEFAULT_QUESTIONS_PATH,
    baseline_scores: tuple[int, ...] = BASELINE_QUALITY_SCORES,
    optimized_scores: tuple[int, ...] = OPTIMIZED_QUALITY_SCORES,
) -> dict[str, Any]:
    """Load, validate, and compute AI performance analytics from benchmark files."""
    expected_questions = _load_questions(questions_path)
    baseline_records = _load_json_list(baseline_path)
    optimized_records = _load_json_list(optimized_path)

    _validate_dataset(baseline_records, expected_questions, BASELINE_REQUIRED_KEYS, False)
    _validate_dataset(optimized_records, expected_questions, OPTIMIZED_REQUIRED_KEYS, True)

    if len(baseline_scores) != EXPECTED_QUESTION_COUNT or len(optimized_scores) != EXPECTED_QUESTION_COUNT:
        raise AnalyticsDataError("Quality score metadata length mismatch.")

    baseline_metrics, base_cost_usd, base_avg_lat, base_med_lat = _summarize_run(
        baseline_records, baseline_scores, is_optimized=False
    )
    optimized_metrics, opt_cost_usd, opt_avg_lat, opt_med_lat = _summarize_run(
        optimized_records, optimized_scores, is_optimized=True
    )

    comparison = {
        "input_token_reduction_percentage": _pct_reduction(
            Decimal(baseline_metrics["total_input_tokens"]),
            Decimal(optimized_metrics["total_input_tokens"]),
        ),
        "output_token_reduction_percentage": _pct_reduction(
            Decimal(baseline_metrics["total_output_tokens"]),
            Decimal(optimized_metrics["total_output_tokens"]),
        ),
        "total_token_reduction_percentage": _pct_reduction(
            Decimal(baseline_metrics["total_tokens"]),
            Decimal(optimized_metrics["total_tokens"]),
        ),
        "average_latency_reduction_percentage": _pct_reduction(base_avg_lat, opt_avg_lat),
        "median_latency_reduction_percentage": _pct_reduction(base_med_lat, opt_med_lat),
        "estimated_cost_reduction_percentage": _pct_reduction(base_cost_usd, opt_cost_usd),
        "logical_llm_call_reduction_percentage": _pct_reduction(
            Decimal(baseline_metrics["logical_llm_calls"]),
            Decimal(optimized_metrics["logical_llm_calls"]),
        ),
        "quality_improvement_percentage_points": _round_decimal(
            Decimal(str(optimized_metrics["quality_percentage"]))
            - Decimal(str(baseline_metrics["quality_percentage"])),
            2,
        ),
    }

    route_distribution = {route: 0 for route in VALID_OPTIMIZED_ROUTES}
    for record in optimized_records:
        route_distribution[record["route"]] += 1

    per_question = [
        {
            "question": base["question"],
            "baseline_answer": base["answer"],
            "optimized_answer": opt["answer"],
            "baseline_input_tokens": int(base["input_tokens"]),
            "optimized_input_tokens": int(opt["input_tokens"]),
            "baseline_output_tokens": int(base["output_tokens"]),
            "optimized_output_tokens": int(opt["output_tokens"]),
            "baseline_latency_s": float(base["latency_s"]),
            "optimized_latency_s": float(opt["latency_s"]),
            "optimized_route": opt["route"],
            "baseline_quality_score": baseline_scores[idx],
            "optimized_quality_score": optimized_scores[idx],
        }
        for idx, (base, opt) in enumerate(zip(baseline_records, optimized_records))
    ]

    return {
        "pricing_assumptions": {
            "model": BENCHMARK_MODEL,
            "input_usd_per_million_tokens": float(INPUT_PRICE_PER_MILLION_USD),
            "output_usd_per_million_tokens": float(OUTPUT_PRICE_PER_MILLION_USD),
            "usd_to_inr_rate": float(USD_TO_INR_RATE),
            "is_live_pricing": False,
            "note": (
                "Illustrative benchmark pricing assumptions from eval/cost_analysis.md "
                "(Standard paid tier as of 2026-12-11), not live pricing or actual invoices."
            ),
        },
        "baseline": baseline_metrics,
        "optimized": optimized_metrics,
        "comparison": comparison,
        "route_distribution": route_distribution,
        "per_question": per_question,
        "metadata": {
            "benchmark_type": "official_15_question_benchmark",
            "question_count": EXPECTED_QUESTION_COUNT,
            "model": BENCHMARK_MODEL,
            "evaluation_method": "manual_binary_rubric",
            "is_live_monitoring": False,
            "limitations": [
                "Historical 15-question benchmark results, not live application monitoring.",
                "Both implementations were evaluated on the same Gemini model (gemini-3.5-flash-lite).",
                "Answer quality scores were manually evaluated against eval/expected.md.",
                "Baseline latency includes bounded 503 retry backoff waits on transient API errors.",
                "Optimized benchmark had 0 cache hits because all 15 evaluation questions are unique.",
                "Estimated API inference costs exclude infrastructure, taxes, and other operational charges.",
            ],
        },
    }
