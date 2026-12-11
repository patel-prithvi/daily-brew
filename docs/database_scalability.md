# Database Scalability & Indexing Analysis (Part C)

## Overview

This document summarizes the SQLite indexing design and local scalability benchmark for Daily Brew's Part C Support Operations backend.

> **Important Distinction:** The `1,000`-order and `100,000`-order benchmark datasets are **temporary, synthetic benchmark databases** generated in isolated temp directories by [scripts/benchmark_database.py](../scripts/benchmark_database.py). They are separate from the default application database (`data/daily_brew.db`, which holds `350` customers, `1,000` orders, and `200` tickets). Furthermore, these timings measure **raw SQLite query execution + full Python `fetchall()` materialization**, not complete HTTP/API response latency, and local measurements do not guarantee production performance.

---

## Does Search Remain Fast at 1 Lakh (100,000) Orders?

**Yes, for indexed point lookups and bounded customer history queries; no, for unpaginated bulk scans that materialize tens of thousands of rows.**

- **Point lookups** (`customer_phone`, `order_id`, `awb`) and **per-customer order history** stay at **~0.10–0.19 ms (p95)** at both `1,000` and `100,000` orders—virtually constant time as the table grows 100×.
- **Unpaginated bulk filtering** (`status = 'shipped' AND shipped_at < ?`) uses the composite index cleanly, but `fetchall()` materializes `23,230` `sqlite3.Row` objects at `100,000` orders, raising median latency from `1.41 ms` (`245` rows) to `256.53 ms` (`23,230` rows).

---

## Why Indexes Keep Lookups Fast

SQLite stores primary key, `UNIQUE`, and `CREATE INDEX` structures as **B-trees** (`O(log N)` lookup depth instead of `O(N)` full-table scans):

| Index | Columns | Purpose |
|---|---|---|
| `sqlite_autoindex_customers_1` *(PK)* | `customers(customer_phone)` | Instant customer lookup by phone |
| `sqlite_autoindex_orders_1` *(PK)* | `orders(order_id)` | Instant order lookup by order ID |
| `sqlite_autoindex_orders_2` *(UNIQUE)* | `orders(awb)` | Instant order lookup by AWB while enforcing uniqueness for non-null AWBs |
| `idx_orders_customer_created` | `orders(customer_phone, created_at DESC)` | Composite index: filters by customer and returns orders pre-sorted newest-first without a temporary sort |
| `idx_orders_status_shipped` | `orders(status, shipped_at)` | Composite index: narrows delayed-shipment queries to `status = 'shipped'` and range-scans `shipped_at < cutoff` |
| `idx_tickets_status_customer` | `tickets(status, customer_phone)` | Covering index for counting open tickets per customer (`HAVING COUNT(*) > 1`) |
| `idx_tickets_status_created` | `tickets(status, created_at DESC)` | Supports open/closed ticket queue listing sorted newest-first |

---

## Benchmark Methodology

- **Tool:** [scripts/benchmark_database.py](../scripts/benchmark_database.py) using Python's built-in `sqlite3` and `time.perf_counter()`.
- **Isolation & Cleanup:** Each dataset size (`1,000` and `100,000` orders) was created in a `tempfile.TemporaryDirectory()` using [backend/schema.sql](../backend/schema.sql) and automatically deleted after measurement.
- **Executions:** `20` warm-up queries followed by `100` measured executions per query type, cycling deterministically through valid keys from the generated dataset.
- **Timing Scope:** Includes `conn.execute(sql, params).fetchall()` so result materialization cost is captured.

---

## Measured Benchmark Results

### 1,000 Orders (Temp DB Size: `308.0 KB`)

| Query | Median (ms) | p95 (ms) | Rows Fetched | `EXPLAIN QUERY PLAN` |
|---|---:|---:|---:|---|
| Exact phone lookup | `0.1008` | `0.1195` | `1` | `SEARCH customers USING INDEX sqlite_autoindex_customers_1 (customer_phone=?)` |
| Exact order ID lookup | `0.1030` | `0.1276` | `1` | `SEARCH orders USING INDEX sqlite_autoindex_orders_1 (order_id=?)` |
| Exact AWB lookup | `0.1038` | `0.1248` | `1` | `SEARCH orders USING INDEX sqlite_autoindex_orders_2 (awb=?)` |
| Customer order history (newest first) | `0.1164` | `0.1482` | `3` | `SEARCH orders USING INDEX idx_orders_customer_created (customer_phone=?)` |
| Delayed shipment filtering | `1.4080` | `1.6215` | `245` | `SEARCH orders USING INDEX idx_orders_status_shipped (status=? AND shipped_at<?)` |

### 100,000 Orders (Temp DB Size: `25,656.0 KB`)

| Query | Median (ms) | p95 (ms) | Rows Fetched | `EXPLAIN QUERY PLAN` |
|---|---:|---:|---:|---|
| Exact phone lookup | `0.1284` | `0.1490` | `1` | `SEARCH customers USING INDEX sqlite_autoindex_customers_1 (customer_phone=?)` |
| Exact order ID lookup | `0.1049` | `0.1378` | `1` | `SEARCH orders USING INDEX sqlite_autoindex_orders_1 (order_id=?)` |
| Exact AWB lookup | `0.1071` | `0.1169` | `1` | `SEARCH orders USING INDEX sqlite_autoindex_orders_2 (awb=?)` |
| Customer order history (newest first) | `0.1172` | `0.1897` | `3..4` | `SEARCH orders USING INDEX idx_orders_customer_created (customer_phone=?)` |
| Delayed shipment filtering | `256.5261` | `279.5994` | `23,230` | `SEARCH orders USING INDEX idx_orders_status_shipped (status=? AND shipped_at<?)` |

---

## Observed Limitations & Recommendations

1. **Result-set materialization dominates bulk queries:** At `100,000` orders, fetching `23,230` rows into Python `sqlite3.Row` objects takes ~`256.5 ms` even with an index range scan.
2. **Use pagination (`LIMIT` / `OFFSET`) for delayed shipment lists:** Support UI endpoints should return bounded pages (e.g., 25–50 orders per page) rather than loading all delayed shipments at once.
3. **Use `COUNT(*)` for dashboard KPIs:** Summary counters (e.g., total delayed shipments or open tickets) should be computed in SQL via `SELECT COUNT(*)` rather than fetching full rows and calling `len()`.
4. **Scope caveats:** Single-process local SQLite reads do not reflect concurrent write contention, network overhead, FastAPI serialization, or production hardware.
