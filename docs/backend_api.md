# Daily Brew Backend API Reference (Phase 8)

> **Interactive Swagger UI:** `http://localhost:8000/docs` (OpenAPI JSON at `http://localhost:8000/openapi.json`)
> **Base URL (local dev):** `http://localhost:8000/api`

This document describes the eight FastAPI endpoints implemented in Phase 8 for **Brew Buddy** (`/brew-buddy`) and the **Support Operations Dashboard** (`/support`, `/support/orders`, `/support/tickets`, `/support/analytics`).

---

## 1. Endpoints Overview

| Method | Path | Purpose | Service Module |
|---|---|---|---|
| `GET` | `/api/health` | Service health check | `backend/main.py` |
| `GET` | `/api/orders/search` | Search customer by exact phone, order ID, or AWB and return full order history | [backend/services/orders.py](../backend/services/orders.py) |
| `GET` | `/api/orders/delayed` | Paginated list of shipped orders older than 7 days | [backend/services/orders.py](../backend/services/orders.py) |
| `GET` | `/api/tickets` | Paginated support tickets with customer, open-ticket count, latest order, and suggested reply | [backend/services/tickets.py](../backend/services/tickets.py) |
| `GET` | `/api/tickets/{ticket_id}` | Single enriched support ticket by ID | [backend/services/tickets.py](../backend/services/tickets.py) |
| `GET` | `/api/support/summary` | Aggregated support operations KPIs | [backend/services/support.py](../backend/services/support.py) |
| `POST` | `/api/chat` | Stateless Brew Buddy AI assistant using `optimized.answer()` | [backend/services/chat.py](../backend/services/chat.py) |
| `GET` | `/api/analytics` | Official 15-question benchmark metrics, costs, and per-question comparisons | [backend/services/analytics.py](../backend/services/analytics.py) |

---

## 2. Detailed API Contracts

### 2.1 `GET /api/health`

- **Response (`200 OK`):**
  ```json
  {
    "status": "ok",
    "service": "daily-brew-api"
  }
  ```

---

### 2.2 `GET /api/orders/search?q=SEARCH_VALUE`

- **Query Parameters:**
  - `q` (`string`, required): Non-blank after stripping whitespace, max `64` characters.
- **Matching & Normalization:**
  - Strips leading/trailing whitespace.
  - Uppercases input in Python before `order_id = ?` and `awb = ?` lookups so SQLite uses primary/unique indexes directly without `LOWER()` or `LIKE` scans.
  - Deterministic precedence: `phone` → `order_id` → `awb`.
  - Returns **all** orders for the resolved customer sorted by `created_at DESC, order_id ASC`, preserving nullable `shipped_at`, `courier`, and `awb` as JSON `null`.
- **Response (`200 OK`):**
  ```json
  {
    "query": "9876500011",
    "matched_by": "phone",
    "customer": {
      "customer_phone": "9876500011",
      "customer_name": "Asha R"
    },
    "total_orders": 3,
    "orders": [
      {
        "order_id": "DB10233",
        "customer_phone": "9876500011",
        "created_at": "2026-11-25T09:05:00",
        "shipped_at": null,
        "status": "packed",
        "courier": null,
        "awb": null,
        "pincode": "560034",
        "items": "Instant Coffee x3",
        "total": 747
      }
    ]
  }
  ```
- **Errors:** `422` (missing, blank, or `>64` chars), `404` (no matching customer/order), `503` (database unavailable).

---

### 2.3 `GET /api/orders/delayed?page=1&page_size=20`

- **Query Parameters:**
  - `page` (`int`, default `1`, `>= 1`)
  - `page_size` (`int`, default `20`, `1`–`100`)
- **Delay Rule:**
  - Centralized reference timestamp in [backend/config.py](../backend/config.py): `2026-12-11T08:00:00` (IST).
  - An order is delayed only when `status = 'shipped'` and `shipped_at < '2026-12-04T08:00:00'` (strictly earlier than 7 days; exactly 7 days is not flagged).
  - Sorted by `shipped_at ASC, order_id ASC` (oldest delayed shipments first).
  - `days_since_shipment` and `days_overdue` represent **completed (floor) whole days** relative to `2026-12-11T08:00:00`.
- **Response (`200 OK`):**
  ```json
  {
    "as_of": "2026-12-11T08:00:00",
    "delay_threshold_days": 7,
    "total_delayed": 111,
    "page": 1,
    "page_size": 20,
    "total_pages": 6,
    "orders": [
      {
        "order_id": "DB10240",
        "customer_phone": "9876500123",
        "customer_name": "Rohan D",
        "created_at": "2026-11-10T09:00:00",
        "shipped_at": "2026-11-11T09:00:00",
        "status": "shipped",
        "courier": "Delhivery",
        "awb": "DL123456",
        "pincode": "560001",
        "items": "Cold Brew 6-pack x1",
        "total": 540,
        "days_since_shipment": 29,
        "days_overdue": 22
      }
    ]
  }
  ```
- **Errors:** `422` (invalid pagination), `503` (database unavailable). Valid pages past `total_pages` return `200` with `orders: []`.

---

### 2.4 `GET /api/tickets?page=1&page_size=20&status=open`

- **Query Parameters:**
  - `page` (`int`, default `1`, `>= 1`)
  - `page_size` (`int`, default `20`, `1`–`100`)
  - `status` (`"open" | "closed" | "all"`, default `"open"`)
- **Enrichment:**
  - Sorted by `created_at DESC, ticket_id ASC`.
  - `open_ticket_count`: count of `open` tickets for that customer (closed tickets excluded).
  - `has_multiple_open_tickets`: `open_ticket_count > 1`.
  - `latest_order`: customer's newest order (`created_at DESC, order_id ASC`), including `is_delayed`, or `null` if none.
  - `suggested_reply`: dynamically generated deterministic draft reply (never persisted in SQLite, zero LLM calls).
- **Response (`200 OK`):**
  ```json
  {
    "as_of": "2026-12-11T08:00:00",
    "status": "open",
    "total_tickets": 120,
    "page": 1,
    "page_size": 20,
    "total_pages": 6,
    "tickets": [
      {
        "ticket_id": "T501",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-26T11:00:00",
        "channel": "whatsapp",
        "message": "where is my order?",
        "status": "open",
        "open_ticket_count": 2,
        "has_multiple_open_tickets": true,
        "latest_order": {
          "order_id": "DB10233",
          "customer_phone": "9876500011",
          "created_at": "2026-11-25T09:05:00",
          "shipped_at": null,
          "status": "packed",
          "courier": null,
          "awb": null,
          "pincode": "560034",
          "items": "Instant Coffee x3",
          "total": 747,
          "is_delayed": false
        },
        "suggested_reply": "Hi Asha R, thank you for reaching out to Daily Brew Support. Your latest order DB10233 is currently packed and awaiting shipment."
      }
    ]
  }
  ```
- **Errors:** `422` (invalid `status` or pagination), `503` (database unavailable).

---

### 2.5 `GET /api/tickets/{ticket_id}`

- **Path Parameter:** `ticket_id` (whitespace stripped, uppercased, max `64` chars).
- **Response (`200 OK`):** Single ticket object matching the item structure in `GET /api/tickets`.
- **Errors:** `422` (blank or `>64` chars), `404` (ticket not found), `503` (database unavailable).

---

### 2.6 `GET /api/support/summary`

- **Response (`200 OK`):**
  ```json
  {
    "as_of": "2026-12-11T08:00:00",
    "total_customers": 350,
    "total_orders": 1000,
    "total_order_value": 943047,
    "currency": "INR",
    "order_status_counts": {
      "packed": 100,
      "shipped": 250,
      "delivered": 600,
      "returned": 50
    },
    "total_tickets": 200,
    "open_tickets": 120,
    "closed_tickets": 80,
    "delayed_shipments": 111,
    "customers_with_multiple_open_tickets": 29
  }
  ```
- **Errors:** `503` (database unavailable).

---

### 2.7 `POST /api/chat`

- **Request Body:**
  ```json
  {
    "question": "How long does cold brew last after opening?"
  }
  ```
  - Validated with Pydantic `StrictStr`: must be a string, stripped of leading/trailing whitespace, non-empty, `<= 1000` characters.
- **Response (`200 OK`):**
  ```json
  {
    "question": "How long does cold brew last after opening?",
    "answer": "Hey there! Once opened, you should finish your Daily Brew cold brew within 7 days. Just make sure to keep it refrigerated at 2–6°C!",
    "input_tokens": 264,
    "output_tokens": 34,
    "latency_s": 1.38,
    "route": "bm25_llm",
    "retrieved_ids": ["kb-001", "kb-007", "kb-006"],
    "cache_hit": false
  }
  ```
- **Errors:**
  - `422`: Invalid, missing, blank, non-string, or `>1000`-char `question`.
  - `503`: Missing `GEMINI_API_KEY`/`GEMINI_MODEL` configuration or temporary `503 UNAVAILABLE` from Gemini.
  - `502`: Other upstream Gemini provider error.
  - `500`: Unexpected internal error.
  - No API keys, stack traces, file paths, or raw provider errors are returned.

---

### 2.8 `GET /api/analytics`

- **Response (`200 OK`):** Returns `pricing_assumptions`, `baseline`, `optimized`, `comparison`, `route_distribution`, `per_question` (15 items), and `metadata` (including benchmark limitations).
- **Errors:** `503` if benchmark JSON files or `eval/questions.txt` are missing, malformed, or inconsistent.

---

## 3. Architecture & Technical Design

- **Per-Request Database Lifecycle:** [backend/routes/orders.py](../backend/routes/orders.py) defines `get_db()`, which yields a fresh `db_connection()` per request (`sqlite3.Row`, `PRAGMA foreign_keys = ON;`, commit/rollback/close) and is overridable in tests via `app.dependency_overrides[get_db]`.
- **Parameterized SQL & Index Usage:** All queries use `?` placeholders. Verified via `EXPLAIN QUERY PLAN`:
  - Order search uses `sqlite_autoindex_customers_1`, `sqlite_autoindex_orders_1`, `sqlite_autoindex_orders_2`, and `idx_orders_customer_created`.
  - Delayed shipments uses `idx_orders_status_shipped` as a covering index for `COUNT(*)` and primary index for paginated `SELECT`.
  - Ticket listing uses `idx_tickets_status_created` and `idx_tickets_status_customer`.
- **Batched Ticket Enrichment (No N+1 Queries):** `list_tickets()` executes a constant 4 queries per page regardless of `page_size`: (1) `COUNT(*)`, (2) paginated `tickets` joined with `customers`, (3) batched `open_ticket_count` for distinct `customer_phone`s on the page, and (4) batched `latest_order` using `ROW_NUMBER() OVER (PARTITION BY customer_phone ORDER BY created_at DESC, order_id ASC)`.
- **Deterministic Suggested Replies:** [backend/services/replies.py](../backend/services/replies.py) generates zero-LLM, null-safe replies grounded in `latest_order`, keyword-detected complaint signals (frustration, refund, damage, non-delivery), and an explicit different-order-ID guard (`\bDB\d{4,}\b`).
- **Cache Concurrency Strategy:** [backend/services/chat.py](../backend/services/chat.py) wraps a shared `ResponseCache` in `ThreadSafeResponseCache` using `threading.Lock()`. Only fast in-memory `get()`/`set()`/`clear()`/`stats()` calls acquire the lock; blocking Gemini HTTP requests in `optimized.answer()` execute outside any lock on FastAPI's synchronous worker threadpool.
- **Analytics Validation & Precision:** [backend/services/analytics.py](../backend/services/analytics.py) resolves paths from `PROJECT_ROOT`, validates 15 aligned questions and non-negative numeric fields, and uses `Decimal` (`ROUND_HALF_UP`) with zero-denominator guards.

---

## 4. Phase 8 Live Integration & Regression Results

### 4.1 Live Gemini Smoke Test (`POST /api/chat`)

> **Note:** Executed live against `gemini-3.5-flash-lite` with a fresh `ThreadSafeResponseCache` (3 logical LLM calls, 3 API-free responses). These results are **separate** from the official 15-question benchmark and mocked unit tests.

| # | Question | Route | Cache Hit | Input Tokens | Output Tokens | Latency | Actual Answer |
|---|---|---|---|---:|---:|---:|---|
| 1 | `How long does cold brew last after opening?` | `bm25_llm` | `false` | 264 | 34 | 1.38 s | Hey there! Once opened, you should finish your Daily Brew cold brew within 7 days. Just make sure to keep it refrigerated at 2–6°C! |
| 2 | `How long does cold brew last after opening?` | `cache_hit` | `true` | 0 | 0 | 0.00 s | Hey there! Once opened, you should finish your Daily Brew cold brew within 7 days. Just make sure to keep it refrigerated at 2–6°C! |
| 3 | `Where is my order?` | `order_status` | `false` | 0 | 0 | 0.00 s | I would be happy to help with your order status! Please share your order number, and I can offer a handoff to our support team to check it for you. |
| 4 | `Is cold brew safe during pregnancy?` | `bm25_llm` | `false` | 254 | 33 | 1.08 s | Daily Brew products are food, not medicine. For pregnancy, heart conditions, or medication questions, we advise you to consult your doctor. We never give medical advice. |
| 5 | `Instant coffee kaise banaye?` | `bm25_llm` | `false` | 257 | 51 | 1.05 s | Daily Brew instant coffee banane ke liye, ek teaspoon instant coffee ko 150–200 ml garam paani ya doodh mein milayein. Acche se stir karein aur apne taste ke hisaab se adjust karein! |
| 6 | `Who is the president of France?` | `no_context` | `false` | 0 | 0 | 0.01 s | I am not sure about that based on our current knowledge base. Would you like me to connect you with our support team for help? |

### 4.2 Regression & Runtime Verification

- **Automated Test Suite:** `.\.venv\Scripts\python.exe -m pytest` → **212 passed in 4.14s** (0 failures, 0 skipped).
- **Uvicorn Startup & Docs:** Verified `GET /api/health` (`200 OK`), `GET /docs` (`200 OK`), and `GET /openapi.json` (`200 OK`, all 8 `/api/*` paths registered).
- **Cross-Endpoint Consistency:** Verified against `data/daily_brew.db` and isolated temporary DBs (`delayed_shipments=111`, `open_tickets=120`, `closed_tickets=80`, `total_tickets=200`, `customers_with_multiple_open_tickets=29`).
- **Initial Integration Verification Script Issue:** During Phase 8 verification, the first ad-hoc route-inspection one-liner accessed `r.path` on `app.routes` without guarding for `_IncludedRouter` objects, raising `AttributeError: '_IncludedRouter' object has no attribute 'path'`. It was fixed immediately using `getattr(r, 'path', '')` and `/openapi.json`.

---

## 5. Known Demo Limitations

1. **No authentication or RBAC:** Endpoints are unauthenticated for local demo/assignment use; production deployment requires auth, authorization, and rate limiting.
2. **Synthetic data only:** All customers, orders, and tickets in `data/daily_brew.db` are synthetic.
3. **Read-only support operations:** No ticket closing, message sending, or reply persistence is implemented.
4. **Suggested replies are drafts:** `suggested_reply` is generated dynamically for support agents to review, edit, and copy—not sent automatically.
5. **Latest order vs. complaint subject:** A customer's `latest_order` may not be the order referenced in their ticket; `replies.py` detects explicit `DB\d{4,}` IDs to avoid false assumptions.
6. **Process-local, non-persistent cache:** `ThreadSafeResponseCache` is in-memory per Python process and resets on restart.
7. **Concurrent identical cache misses:** Because the lock is not held during external Gemini calls, two simultaneous identical cache-miss requests can trigger separate LLM calls before either populates the cache.
8. **Fixed demo reference timestamp:** Delayed-shipment and summary calculations use `2026-12-11T08:00:00` (IST) from `backend/config.py`.
9. **Completed-day rounding:** `days_since_shipment` and `days_overdue` use completed (floor) whole days.
10. **Total order value is not realized revenue:** `total_order_value` (`₹943,047`) sums all order totals regardless of status (including `returned` orders).
11. **Historical benchmark analytics:** `GET /api/analytics` reports the static 15-question benchmark, not live `/api/chat` telemetry.
12. **Production readiness:** Production deployment would additionally require authentication, rate limiting, persistent distributed caching, and PII access auditing.
