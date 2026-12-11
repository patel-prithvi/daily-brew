"""Lightweight SQLite scalability benchmark on temporary 1K and 100K order DBs.

Measures raw SQLite query execution + full result fetching (``fetchall()``)
using ``time.perf_counter()``. Database query latency is distinct from full
HTTP/API response latency, and local measurements do not guarantee production
performance.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import math
from pathlib import Path
import random
import sys
import tempfile
import time

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import db_connection, init_db  # noqa: E402

WARMUP_RUNS = 20
MEASURED_RUNS = 100
REFERENCE_DATE = datetime(2026, 12, 11, 8, 0, 0)
DELAY_CUTOFF = "2026-12-04T08:00:00"
COURIERS = ("Delhivery", "BlueDart", "DTDC", "Ecom Express")
COURIER_PREFIX = {
    "Delhivery": "DL",
    "BlueDart": "BD",
    "DTDC": "DT",
    "Ecom Express": "EE",
}


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Compute linear-interpolated percentile from sorted latency samples."""
    if not sorted_values:
        return 0.0
    idx = (len(sorted_values) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (idx - lo)


def _populate_benchmark_db(db_path: Path, order_count: int) -> dict[str, list[str]]:
    """Populate a temporary SQLite DB with realistic synthetic customers and orders."""
    init_db(db_path)
    rng = random.Random(42)
    customer_count = max(350, order_count // 3)

    customers = [
        (f"98000{idx:05d}", f"Customer {idx}")
        for idx in range(customer_count)
    ]

    sample_phones: list[str] = []
    sample_order_ids: list[str] = []
    sample_awbs: list[str] = []

    orders_batch: list[tuple[object, ...]] = []
    for i in range(order_count):
        order_id = f"DB{100000 + i}"
        phone = customers[i % customer_count][0]
        r = rng.random()
        if r < 0.60:
            status = "delivered"
        elif r < 0.85:
            status = "shipped"
        elif r < 0.95:
            status = "packed"
        else:
            status = "returned"

        days_ago = rng.uniform(0.5, 89.0)
        created_dt = (REFERENCE_DATE - timedelta(days=days_ago)).replace(microsecond=0)
        created_at = created_dt.isoformat(timespec="seconds")

        if status == "packed":
            shipped_at = None
            courier = None
            awb = None
        else:
            shipped_dt = min(created_dt + timedelta(hours=12), REFERENCE_DATE)
            shipped_at = shipped_dt.isoformat(timespec="seconds")
            courier = COURIERS[i % len(COURIERS)]
            awb = f"{COURIER_PREFIX[courier]}{1000000 + i}"

        orders_batch.append(
            (
                order_id,
                phone,
                created_at,
                shipped_at,
                status,
                courier,
                awb,
                "560034",
                "Cold Brew 6-pack x1",
                540,
            )
        )

        if len(sample_phones) < 200:
            sample_phones.append(phone)
        if len(sample_order_ids) < 200:
            sample_order_ids.append(order_id)
        if awb is not None and len(sample_awbs) < 200:
            sample_awbs.append(awb)

    with db_connection(db_path) as conn:
        conn.executemany(
            "INSERT INTO customers (customer_phone, customer_name) VALUES (?, ?)",
            customers,
        )
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, customer_phone, created_at, shipped_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            orders_batch,
        )

    return {
        "phones": sample_phones,
        "order_ids": sample_order_ids,
        "awbs": sample_awbs,
    }


def _benchmark_query(
    conn,
    sql: str,
    params_list: list[tuple[object, ...]],
) -> dict[str, object]:
    for i in range(WARMUP_RUNS):
        conn.execute(sql, params_list[i % len(params_list)]).fetchall()

    latencies_ms: list[float] = []
    row_counts: list[int] = []
    for i in range(MEASURED_RUNS):
        params = params_list[i % len(params_list)]
        t0 = time.perf_counter()
        rows = conn.execute(sql, params).fetchall()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)
        row_counts.append(len(rows))

    latencies_ms.sort()
    plan = [
        r[3] for r in conn.execute(f"EXPLAIN QUERY PLAN {sql}", params_list[0]).fetchall()
    ]
    return {
        "median_ms": round(_percentile(latencies_ms, 50.0), 4),
        "p95_ms": round(_percentile(latencies_ms, 95.0), 4),
        "min_rows": min(row_counts),
        "max_rows": max(row_counts),
        "plan": plan,
    }


def run_benchmark() -> None:
    print("SQLite Scalability Benchmark (raw DB query + fetchall latency, not API latency)")
    for size in (1000, 100000):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / f"bench_{size}.db"
            t_setup0 = time.perf_counter()
            samples = _populate_benchmark_db(db_path, size)
            setup_s = time.perf_counter() - t_setup0
            db_size_kb = db_path.stat().st_size / 1024.0

            print(f"\n=== Dataset: {size:,} orders (DB size: {db_size_kb:.1f} KB, setup: {setup_s:.2f}s) ===")
            with db_connection(db_path) as conn:
                benchmarks = [
                    (
                        "Exact phone lookup",
                        "SELECT * FROM customers WHERE customer_phone = ?",
                        [(p,) for p in samples["phones"]],
                    ),
                    (
                        "Exact order ID lookup",
                        "SELECT * FROM orders WHERE order_id = ?",
                        [(oid,) for oid in samples["order_ids"]],
                    ),
                    (
                        "Exact AWB lookup",
                        "SELECT * FROM orders WHERE awb = ?",
                        [(awb,) for awb in samples["awbs"]],
                    ),
                    (
                        "Customer order history (newest first)",
                        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
                        [(p,) for p in samples["phones"]],
                    ),
                    (
                        "Delayed shipment filtering",
                        "SELECT * FROM orders WHERE status = 'shipped' AND shipped_at < ?",
                        [(DELAY_CUTOFF,)],
                    ),
                ]
                for label, sql, params_list in benchmarks:
                    res = _benchmark_query(conn, sql, params_list)
                    print(
                        f"  {label}: median={res['median_ms']:.4f} ms, "
                        f"p95={res['p95_ms']:.4f} ms, "
                        f"rows={res['min_rows']}..{res['max_rows']}, "
                        f"plan={res['plan']}"
                    )


if __name__ == "__main__":
    run_benchmark()
