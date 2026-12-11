# Daily Brew — AI & Customer Support Platform

> **Status:** Phases 1–8 are complete. The knowledge base, optimized Brew Buddy chatbot, SQLite database, and all eight FastAPI backend endpoints are implemented and tested; Phase 9 frontend dashboard integration is next.

## Purpose

Daily Brew is an AI & Customer Support Platform that pairs a customer-facing AI assistant (**Brew Buddy**) with an internal support operations dashboard for order management, support tickets, and AI performance analytics.

## Assignment Scope

- **Part B:** Customer-facing AI assistant (`/brew-buddy`) with retrieval-augmented support
- **Part C:** Internal support operations dashboard (`/support`, `/support/orders`, `/support/tickets`, `/support/analytics`)

## Technology Stack

- **Frontend:** React.js, Vite, Tailwind CSS, React Router DOM, Lucide React
- **Backend:** Python, FastAPI, Uvicorn, python-dotenv
- **Database:** SQLite (`data/daily_brew.db`, built-in `sqlite3`)
- **Retrieval:** BM25 retrieval (`rank-bm25`)
- **AI / LLM:** Google Gemini API (`gemini-3.5-flash-lite`) via the official `google-genai` Python SDK and environment variables
- **Testing & Linting:** Pytest, FastAPI `TestClient` (`httpx`), ESLint

## Current Project Structure

```text
daily-brew/
├── AGENTS.md
├── AI_NOTES.md
├── README.md
├── .env.example
├── .gitignore
├── baseline.py
├── optimized.py
├── requirements.txt
├── response_cache.py
├── results_baseline.json
├── results_optimized.json
├── retrieval.py
├── routing.py
├── ai-logs/
│   ├── .gitkeep
│   ├── phase-01-initialization.md
│   ├── phase-02-knowledge-base.md
│   ├── phase-03-baseline-chatbot.md
│   ├── phase-04-evaluation-dataset.md
│   ├── phase-05-chatbot-optimization.md
│   ├── phase-06-performance-benchmark.md
│   ├── phase-07-database-and-synthetic-data.md
│   ├── phase-08-backend-api-development.md
│   └── raw/
│       ├── phase-01-full-transcript.md
│       ├── phase-02-full-transcript.md
│       ├── phase-03-full-transcript.md
│       ├── phase-04-full-transcript.md
│       ├── phase-05-full-transcript.md
│       ├── phase-06-full-transcript.md
│       ├── phase-07-full-transcript.md
│       └── phase-08-full-transcript.md
├── eval/
│   ├── baseline_review.md
│   ├── cost_analysis.md
│   ├── expected.md
│   ├── optimized_review.md
│   ├── performance_comparison.md
│   └── questions.txt
├── kb/
│   ├── kb-001.txt
│   ├── ...
│   └── kb-020.txt
├── backend/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── schema.sql
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── analytics.py
│   │   ├── chat.py
│   │   ├── orders.py
│   │   ├── support.py
│   │   └── tickets.py
│   └── services/
│       ├── __init__.py
│       ├── analytics.py
│       ├── chat.py
│       ├── orders.py
│       ├── replies.py
│       ├── support.py
│       └── tickets.py
├── config/
│   └── markets.json
├── data/
│   ├── generated/
│   │   ├── orders.csv
│   │   └── tickets.csv
│   └── samples/
│       ├── orders.csv
│       └── tickets.csv
├── docs/
│   ├── backend_api.md
│   ├── database_scalability.md
│   └── dubai_localization.md
├── scripts/
│   ├── benchmark_database.py
│   ├── generate_orders.py
│   ├── generate_tickets.py
│   └── seed_database.py
├── frontend/
│   ├── .env.example
│   ├── .gitignore
│   ├── eslint.config.js
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── index.css
│       ├── main.jsx
│       ├── pages/
│       │   ├── AIPerformancePage.jsx
│       │   ├── BrewBuddyPage.jsx
│       │   ├── HomePage.jsx
│       │   ├── NotFoundPage.jsx
│       │   ├── OrderManagementPage.jsx
│       │   ├── SupportDashboardPage.jsx
│       │   └── SupportTicketsPage.jsx
│       └── services/
│           └── api.js
└── tests/
    ├── test_analytics_api.py
    ├── test_backend_integration.py
    ├── test_baseline.py
    ├── test_chat_api.py
    ├── test_data_integrity.py
    ├── test_database.py
    ├── test_delayed_shipments_api.py
    ├── test_health.py
    ├── test_knowledge_base.py
    ├── test_markets_config.py
    ├── test_optimized.py
    ├── test_orders_api.py
    ├── test_response_cache.py
    ├── test_retrieval.py
    ├── test_routing.py
    ├── test_seed_database.py
    ├── test_suggested_replies.py
    ├── test_support_api.py
    └── test_tickets_api.py
```

## Knowledge Base (`kb/`)

The `kb/` directory contains 20 individual UTF-8 text files (`kb-001.txt` through `kb-020.txt`) formatted with `id`, `topic`, and `text` fields for future BM25 retrieval:

- **Original assignment entries (`kb-001.txt` – `kb-005.txt`):** Core Daily Brew knowledge base entries covering `storage`, `brewing`, `health-safety`, `orders`, and `caffeine`.
- **Additional fictional entries (`kb-006.txt` – `kb-020.txt`):** Expanded fictional Daily Brew business policies and product details across `brewing`, `storage`, `caffeine`, `products`, `offers`, and `orders`.

## Official Benchmark Results

Both the naive baseline ([baseline.py](baseline.py)) and optimized chatbot ([optimized.py](optimized.py)) were evaluated on the frozen 15-question dataset ([eval/questions.txt](eval/questions.txt)) using `gemini-3.5-flash-lite` and the same binary rubric ([eval/expected.md](eval/expected.md)).

### Key Highlights

- **78.44% input token reduction** (`15,284` → `3,295` total input tokens)
- **76.16% combined token reduction** (`15,782` → `3,762` total tokens)
- **63.02% estimated API cost reduction** (`$0.0058302` → `$0.0021560` across 15 questions)
- **4.91x observed mean response speedup** (`7.03 s` → `1.43 s`; median `1.96 s` → `1.12 s`)

### Baseline vs. Optimized Comparison

| Metric | Baseline | Optimized | Change / Improvement |
|---|---:|---:|---:|
| Average input tokens / question | `1,018.93` | `219.67` | **-78.44%** |
| Average output tokens / question | `33.20` | `31.13` | **-6.22%** |
| Estimated INR cost / 1,000 questions *(assumed)* | `₹34.98` | `₹12.94` | **-63.02%** (`-₹22.05`) |
| Average latency *(observed)* | `7.03 s` | `1.43 s` | **4.91x faster** (`-79.62%`) |
| Median latency *(observed)* | `1.96 s` | `1.12 s` | **1.75x faster** (`-42.86%`) |
| Good answers (manual rubric) | `14 / 15` (`93.33%`) | `15 / 15` (`100.00%`) | **+6.67 pp** |
| Logical LLM calls | `15` | `13` | **-13.33%** (`-2` calls) |

### Optimization Contributions

- **BM25 Retrieval ([retrieval.py](retrieval.py)):** Primary driver of token savings, sending only the `top_k=3` relevant KB entries per query (`253.46` avg input tokens/LLM call vs. `1,018.93` baseline) while preserving medical safety priority (`kb-003`).
- **Deterministic Order-Status Routing ([routing.py](routing.py)):** Handled Q7 without an LLM call (`0` tokens, `0.00 s`).
- **No-Context Fallback ([optimized.py](optimized.py)):** Handled off-topic Q14 without an LLM call (`0` tokens, `0.01 s`).
- **Response Caching ([response_cache.py](response_cache.py)):** Contributed `0` hits in this single-pass 15-question benchmark because all 15 questions are unique; cache hits were verified separately in the 8-question live smoke test below.

### Pricing Formula & Assumptions

- **Source & Model:** Google Gemini Developer API Standard paid tier for `gemini-3.5-flash-lite` (`$0.30 / 1M` input tokens, `$2.50 / 1M` output tokens including thinking tokens), verified December 11, 2026 at https://ai.google.dev/gemini-api/docs/pricing.
- **Formulas:**
  - `Cost USD = (input tokens / 1,000,000 × 0.30) + (billable output tokens / 1,000,000 × 2.50)`
  - `Cost per 1,000 questions INR = (total benchmark cost USD / 15) × 1000 × 90`
- **Exchange Rate Assumption:** `1 USD = 90 INR` *(illustrative conversion assumption, not a verified market rate)*.

### Measured vs. Estimated & Benchmark Limitations

- **Measured vs. Estimated:** Token counts, latencies, and manual quality scores are directly measured from the 15-question runs; USD/INR costs are estimated paid-tier inference costs (excluding taxes/infrastructure; free-tier usage may incur zero charges).
- **Latency Caveat:** Baseline mean latency (`7.03 s`) was inflated by probable transient `503 UNAVAILABLE` retry backoff waits (`5.96 s`–`33.54 s`), so the `4.91x` mean speedup cannot be attributed entirely to optimization.
- **Quality & Dataset Caveats:** Q8's accuracy improvement (`0` → `1`) is associated with explicit empathy instructions in `OPTIMIZED_SYSTEM_PROMPT`, and the 15-question evaluation is a small, fixed test set.

### Benchmark Artifacts & Reports

- Raw outputs: [results_baseline.json](results_baseline.json) | [results_optimized.json](results_optimized.json)
- Manual evaluations: [eval/baseline_review.md](eval/baseline_review.md) | [eval/optimized_review.md](eval/optimized_review.md)
- Detailed analysis: [eval/performance_comparison.md](eval/performance_comparison.md) | [eval/cost_analysis.md](eval/cost_analysis.md)

## Baseline Chatbot (`baseline.py`)

[baseline.py](baseline.py) implements the naive baseline Brew Buddy chatbot for Part B of the assignment:

- **How it works:**
  - `load_kb()` reads all 20 files from `kb/` (`kb-001.txt` – `kb-020.txt`) and concatenates them into a single text block.
  - `answer(question)` formats `SYSTEM_PROMPT` with the full knowledge base, measures end-to-end latency, and calls `call_llm(system, user)`.
  - `call_llm(system, user)` loads `GEMINI_API_KEY` and `GEMINI_MODEL` via `python-dotenv`, sends `system` as `system_instruction` and `user` as `contents` using the official `google-genai` SDK (`gemini-3.5-flash-lite`), and returns `(answer_text, input_tokens, output_tokens)` from `usage_metadata`.
  - **Token accounting convention:** `input_tokens` uses `prompt_token_count`, and `output_tokens` is calculated as `candidates_token_count + thoughts_token_count` (treating an absent or `None` `thoughts_token_count` as `0`, while never defaulting missing `prompt_token_count` or `candidates_token_count` to `0`). Both the baseline and optimized chatbots use this same billable output token convention.
  - When run directly (`__main__`), it reads questions from `eval/questions.txt`, saves completed results incrementally to `results_baseline.partial.json` (resuming only if `model`, `kb_hash`, and `questions` match), and writes `results_baseline.json` once all questions succeed.
  - **Reliability & latency convention:** `call_llm()` retries temporary `503 UNAVAILABLE` errors with bounded exponential backoff (up to 3 retries after the initial attempt: 5 s, 10 s, 20 s) without retrying permanent auth, invalid-request, or quota errors. Measured `latency_s` includes any retry wait time. Both the baseline and optimized benchmarks use these same reliability and latency conventions.
- **Why it sends the full 20-entry KB:** Sending the entire knowledge base on every request intentionally avoids retrieval, caching, or model routing so that token usage, latency, and answer quality serve as a fair baseline for future BM25 retrieval comparisons.

### Preliminary Smoke-Test Results

> **Note:** These are **preliminary smoke-test results** on 3 sample questions using `gemini-3.5-flash-lite`, not final evaluation results.

| Question type | Input tokens | Output tokens | Latency |
|---|---:|---:|---:|
| Storage | 1017 | 27 | 7.32 s |
| Medical | 1017 | 27 | 0.93 s |
| Off-topic | 1013 | 19 | 0.93 s |

- **Prompt & KB adherence:** All three smoke-test answers followed the knowledge base and system prompt (citing the 7-day post-opening storage limit, advising to consult a doctor without giving medical advice, and declining to answer the off-topic IPL question while offering support handoff).
- **Thinking tokens:** `thoughts_token_count` was not reported (`None`) during these requests; if a model emits thinking tokens during formal evaluation, they are billed at the output token rate and must be accounted for alongside `candidates_token_count`.

### Official Baseline Benchmark Results (15 Questions)

> **Note:** These are the **official Phase 4 baseline results** on [eval/questions.txt](eval/questions.txt) using `gemini-3.5-flash-lite` and the full 20-entry KB (distinct from the 3-question preliminary smoke test above). Full per-question scoring and justifications are in [eval/baseline_review.md](eval/baseline_review.md) and raw outputs in [results_baseline.json](results_baseline.json).

| Metric | Official Baseline Value |
|---|---:|
| Completed questions | 15 / 15 |
| Manual accuracy score | 14 / 15 (93.33%) |
| Total input tokens | 15,284 |
| Total billable output tokens | 498 |
| Average input tokens / question | 1,018.93 |
| Average output tokens / question | 33.20 |
| Average latency | 7.03 s |
| Minimum / Maximum latency | 1.10 s / 33.54 s |

- **Latency note:** `latency_s` includes bounded `503` retry waiting time (`5 s`, `10 s`, `20 s`); exact retry counts were not logged during the run.
- **Only missed point (Q8):** Correctly stated the 48-hour damaged-product policy (`kb-018`) but omitted an empathetic response for an upset customer.

## Optimized Chatbot (`optimized.py`)

[optimized.py](optimized.py) integrates BM25 retrieval, deterministic order-status routing, and safe in-memory caching while reusing `baseline.call_llm()` for identical Gemini model configuration, `503` retry backoff, and billable token accounting (`prompt_token_count` and `candidates_token_count + thoughts_token_count`).

### Architecture & Optimization Components

1. **BM25 Retrieval & Query Expansion ([retrieval.py](retrieval.py)):**
   - `load_documents()` loads all 20 `kb/*.txt` entries (`id`, `topic`, `text`) and `build_index()` constructs a reusable `BM25Okapi` index over `topic` + `text`, automatically rebuilding if `get_kb_hash()` detects KB changes.
   - `tokenize()` lowercases text, preserves words and numbers (`[a-z0-9]+`), and strips common English stopwords.
   - `expand_query()` preserves original meaningful tokens and numbers while adding lightweight English and Hinglish phrase/token synonyms (e.g., `banaye`/`banana`, `keemat`, `rakhna`, `paisa wapas`, `kab tak`, `delivery charge`, `promo code`) without duplicates.
   - `retrieve(question, top_k=3)` returns up to 3 positive-score documents sorted deterministically by `(-score, id)`.

2. **Medical Safety-Aware Retrieval (`is_medical_query` in [retrieval.py](retrieval.py)):**
   - Detects English and Roman Hindi medical/health concerns (pregnancy, breastfeeding, heart conditions, blood pressure, diabetes, medications, allergies, side effects, medically safe consumption) while avoiding false positives on ordinary caffeine information queries.
   - Always includes and prioritizes `kb-003` first within `top_k`, and ensures mixed medical + order-status queries also include an order-status policy entry (`kb-004` or `kb-019`) when `top_k >= 2`.

3. **Deterministic Order-Status Routing ([routing.py](routing.py)):**
   - `is_order_status_query()` matches unambiguous standalone English/Hinglish order-tracking queries (`Where is my package?`, `Mera parcel kab aayega?`, etc.) while prioritizing `is_medical_query()` and excluding refunds, cancellations, damaged/leaking items, delivery charges, general shipping policy questions, and multi-clause/mixed-intent queries.
   - `get_order_status_reply()` returns a deterministic English or Hinglish reply asking for the order number and offering a support handoff without claiming to have checked an order or persisting personal details.

4. **Zero-Context Fallback (`no_context`):**
   - When BM25 returns zero positive-score documents (e.g., off-topic queries), `optimized.answer()` returns a friendly uncertainty response offering support without calling the LLM (`0` tokens).

5. **LRU & TTL Response Caching ([response_cache.py](response_cache.py)):**
   - `ResponseCache` (standard library only, default `max_size=256`, `ttl_seconds=3600`) caches only eligible answer strings (never token counts) keyed on SHA-256 of `[normalize_question(question), model, kb_hash, prompt_version]`.
   - Excludes medical queries, order-status queries, personal phrasing, emails, phone numbers, order IDs, refunds/complaints, offers/pricing/delivery charges, multi-question inputs, and empty or uncertain responses.

### Execution Flow (`optimized.answer`)

1. Validate non-empty string input and start end-to-end latency timer.
2. Check `is_medical_query(question)` before any bypass or cache lookup.
3. If non-medical and `is_order_status_query(question)` is `True`, return `route="order_status"` (`0` tokens).
4. Check `ResponseCache.get(...)`; on hit, return `route="cache_hit"`, `cache_hit=True` (`0` tokens).
5. Run `retrieve(question, top_k=3)`; if empty, return `route="no_context"` (`0` tokens).
6. Call `baseline.call_llm()` with `OPTIMIZED_SYSTEM_PROMPT` and only the retrieved `CONTEXT`, cache eligible responses, and return `route="bm25_llm"`.

### Running `optimized.py`

Run the official 15-question optimized benchmark (writes `results_optimized.json` with incremental checkpointing to `results_optimized.partial.json`):

```powershell
.\.venv\Scripts\python.exe optimized.py
```

### Preliminary 8-Question Live Smoke-Test Results

> **Note:** These are **preliminary smoke-test results** on 8 representative questions using `gemini-3.5-flash-lite` and a fresh `ResponseCache`, **not** the official 15-question benchmark results.

| Metric | Preliminary Smoke-Test Value |
|---|---:|
| Appropriate & grounded responses | 8 / 8 |
| Logical LLM calls (`bm25_llm`) | 5 |
| API-free responses (`order_status`, `no_context`, `cache_hit`) | 3 (1 each) |
| Total input tokens | 1,292 |
| Total billable output tokens | 199 |
| Average input tokens / LLM call | 258.40 |
| Average input tokens across all 8 questions | 161.50 |
| Cache hits | 1 (repeated Q8) |
| Reported cache stats (original live run) | `{'size': 2, 'hits': 1, 'misses': 6}` |
| Post-fix cache stats (mocked workload) | `{'size': 2, 'hits': 1, 'misses': 4}` |

### Known Limitations & Engineering Trade-Offs

- **Cache miss counting fix:** In the original live smoke test, `ResponseCache.get()` incremented `misses` before checking `is_cache_eligible(question)`, causing Q3 (medical) and Q7 (complaint) to be counted as misses (`misses: 6`). Both [optimized.py](optimized.py) and [response_cache.py](response_cache.py) now enforce `not medical and is_cache_eligible(question)` before incrementing stats or performing a lookup; reproducing the same 8-question workload with mocked LLM responses records `{'size': 2, 'hits': 1, 'misses': 4}` while preserving the original live smoke-test measurements above.
- **Keyword-based routing & eligibility:** `is_order_status_query()` and `is_cache_eligible()` use conservative lexical rules rather than an ML intent classifier, trading occasional LLM fallbacks on unusual phrasings for zero false-positive bypasses or unsafe caching.
- **Unanswerable in-domain queries:** Queries that share generic terms like `"coffee"` (e.g., decaffeinated coffee) still retrieve low-scoring KB entries (`bm25_llm`) rather than `no_context`, relying on `OPTIMIZED_SYSTEM_PROMPT` to refuse fabrication.
- **Single-pass benchmark caching:** `run_benchmark()` starts with an empty cache, so a single pass over 15 distinct questions in `eval/questions.txt` will not register cache hits.

## Dubai Localization Bonus

To prepare Brew Buddy for future expansion into Dubai (UAE) without altering existing India chatbot behavior:

- **Market Configuration ([config/markets.json](config/markets.json)):** Defines India (`IN`, default: `INR`, `₹`, `Asia/Kolkata`, `kb`) and UAE (`AE`: `AED`, `Asia/Dubai`, `en`/`ar`, `kb/ae`, Emirate/Makani address terminology) with configuration validation in [tests/test_markets_config.py](tests/test_markets_config.py).
- **Architecture & Roadmap ([docs/dubai_localization.md](docs/dubai_localization.md)):** Documents English/Arabic language support, RTL (`dir="rtl"`) UI rendering, Arabic BM25 tokenization, per-market cache isolation, consistent medical safety rules, and which commercial details (AED pricing, delivery SLAs, VAT/tax policy, UAE support contacts) require business approval before implementation.

## Part C — SQLite Database & Synthetic Data (Phase 7)

Phase 7 establishes the persistent SQLite database and reproducible synthetic datasets for the Support Operations Dashboard (`/support`).

### Original Samples & Synthetic Generation

- **Original Assignment Samples:** Preserved verbatim in [data/samples/orders.csv](data/samples/orders.csv) (4 orders: `DB10231`–`DB10234`) and [data/samples/tickets.csv](data/samples/tickets.csv) (2 tickets: `T501`–`T502`).
- **Reproducible Generators:** Both [scripts/generate_orders.py](scripts/generate_orders.py) and [scripts/generate_tickets.py](scripts/generate_tickets.py) use Python's standard library with `random.Random(42)` and a fixed reference timestamp of `2026-12-11T08:00:00` (Indian local time, IST).
- **Synthetic `shipped_at` Assumption:** The original sample `orders.csv` has no `shipped_at` column. In [data/generated/orders.csv](data/generated/orders.csv), non-packed original orders (`DB10231`, `DB10232`, `DB10234`) receive a documented synthetic `shipped_at` (`+24 hours` from `created_at`) while `DB10233` (`packed`) has an empty `shipped_at`, leaving all original sample columns untouched.

Regenerate both synthetic CSV datasets:

```powershell
.\.venv\Scripts\python.exe scripts/generate_orders.py
.\.venv\Scripts\python.exe scripts/generate_tickets.py
```

### SQLite Schema, Indexes & Idempotent Seeding

- **Connection & Initialization ([backend/database.py](backend/database.py)):** Resolves the default database to `data/daily_brew.db` relative to the project root, enables `PRAGMA foreign_keys = ON;`, uses `sqlite3.Row`, and initializes idempotently via `init_db()`.
- **Normalized Schema ([backend/schema.sql](backend/schema.sql)):**
  - `customers` (`customer_phone` PK, `customer_name`)
  - `orders` (`order_id` PK, `customer_phone` FK, `created_at`, `shipped_at`, `status`, `courier`, `awb` UNIQUE, `pincode`, `items`, `total`) with `CHECK` constraints for valid statuses, non-negative totals, `shipped_at >= created_at`, and `NULL` vs. non-null shipment fields for `packed` vs. non-packed orders.
  - `tickets` (`ticket_id` PK, `customer_phone` FK, `created_at`, `channel`, `message`, `status`) with `CHECK` constraints for `channel` and `status`.
- **Performance Indexes:**
  - `idx_orders_customer_created` on `orders(customer_phone, created_at DESC)` — customer order history sorted newest-first
  - `idx_orders_status_shipped` on `orders(status, shipped_at)` — delayed shipment filtering
  - `idx_tickets_status_customer` on `tickets(status, customer_phone)` — multiple open-ticket detection
  - `idx_tickets_status_created` on `tickets(status, created_at DESC)` — ticket queue sorting
- **Transactional & Idempotent Import ([scripts/seed_database.py](scripts/seed_database.py)):** Imports customers → orders → tickets in a single transaction, converts empty shipment fields to SQL `NULL`, skips identical existing rows on re-run, and raises `ValueError` on conflicting records without overwriting data.

Initialize and seed the SQLite database:

```powershell
.\.venv\Scripts\python.exe scripts/seed_database.py
```

### Verified Default Database Statistics

- **Customers:** `350`
- **Orders:** `1,000` (`delivered: 600`, `shipped: 250`, `packed: 100`, `returned: 50`)
- **Support Tickets:** `200` (`120` open, `80` closed)
- **Customers with Multiple Open Tickets:** `29`
- **Delayed Shipments (`shipped` &gt; 7 days at `2026-12-11T08:00:00`):** `111`
- **Total Order Value:** `₹943,047`
- **Orphaned Orders / Tickets:** `0`
- **Database File Size (`data/daily_brew.db`):** `360,448` bytes

### Database Validation & Scalability

- **Automated Tests:** Covered by [tests/test_database.py](tests/test_database.py), [tests/test_seed_database.py](tests/test_seed_database.py), and [tests/test_data_integrity.py](tests/test_data_integrity.py) using isolated temporary databases.
- **Scalability Analysis ([docs/database_scalability.md](docs/database_scalability.md)):** Benchmarks temporary `1,000`-order and `100,000`-order SQLite databases via [scripts/benchmark_database.py](scripts/benchmark_database.py).

## Backend API (Phase 8)

Phase 8 implements eight modular FastAPI endpoints across `backend/routes/` and `backend/services/`, with interactive Swagger documentation available at `http://localhost:8000/docs`. Full contracts, validation rules, query plans, and frontend integration notes are documented in [docs/backend_api.md](docs/backend_api.md).

### Endpoints Summary

| Method | Endpoint | Purpose | Parameters / Body |
|---|---|---|---|
| `GET` | `/api/health` | Service health check | — |
| `GET` | `/api/orders/search` | Customer lookup by exact phone, order ID, or AWB (`phone` → `order_id` → `awb`) returning complete order history | `q` (required, 1–64 chars) |
| `GET` | `/api/orders/delayed` | Paginated delayed shipments (`status='shipped'` and `shipped_at < 2026-12-04T08:00:00`) | `page` (`>=1`), `page_size` (`1`–`100`, default `20`) |
| `GET` | `/api/tickets` | Paginated tickets with customer info, open-ticket counts, `latest_order`, and deterministic `suggested_reply` | `page`, `page_size`, `status` (`open`/`closed`/`all`) |
| `GET` | `/api/tickets/{ticket_id}` | Single enriched ticket lookup with `suggested_reply` | `ticket_id` path param (1–64 chars) |
| `GET` | `/api/support/summary` | Dynamic SQLite dashboard KPIs (customers, orders, order value, status counts, delayed shipments, multi-open customers) | — |
| `POST` | `/api/chat` | Stateless Brew Buddy AI endpoint wrapping `optimized.answer()` with thread-safe shared `ResponseCache` | JSON `{"question": "..."}` (1–1000 chars) |
| `GET` | `/api/analytics` | Historical 15-question benchmark metrics, `Decimal` cost estimates, route distribution, and per-question comparisons | — |

### Example Requests & Responses

- **Customer & Order Search (`GET /api/orders/search?q=9876500011`):**
  ```json
  {
    "query": "9876500011",
    "matched_by": "phone",
    "customer": {"customer_phone": "9876500011", "customer_name": "Asha R"},
    "total_orders": 3,
    "orders": [{"order_id": "DB10233", "status": "packed", "shipped_at": null, "courier": null, "awb": null, "total": 747}]
  }
  ```
- **Brew Buddy Chat (`POST /api/chat`):**
  ```json
  {"question": "Where is my order?"}
  ```
  Returns:
  ```json
  {
    "question": "Where is my order?",
    "answer": "I would be happy to help with your order status! Please share your order number, and I can offer a handoff to our support team to check it for you.",
    "input_tokens": 0,
    "output_tokens": 0,
    "latency_s": 0.0,
    "route": "order_status",
    "retrieved_ids": [],
    "cache_hit": false
  }
  ```
- **Common HTTP Error Codes:** `422` (validation errors: missing/blank/oversized parameters), `404` (unknown customer/order/ticket), `502` (upstream Gemini provider error), `503` (SQLite unavailable, missing Gemini config, temporary Gemini `503`, or invalid benchmark files), `500` (unexpected internal error without leaking secrets or paths).

### Phase 8 Live Integration Smoke Test (`POST /api/chat`)

> **Note:** Executed live against `gemini-3.5-flash-lite` with a fresh `ThreadSafeResponseCache` (`3` logical LLM calls, `3` API-free responses). These results are **separate** from the official 15-question benchmark and mocked unit tests.

- **Q1 (`How long does cold brew last after opening?`):** `route="bm25_llm"`, `264` in / `34` out tokens, `1.38 s`
- **Q2 (repeat of Q1):** `route="cache_hit"`, `0` in / `0` out tokens, `0.00 s`, `cache_hit=true`
- **Q3 (`Where is my order?`):** `route="order_status"`, `0` in / `0` out tokens, `0.00 s`
- **Q4 (`Is cold brew safe during pregnancy?`):** `route="bm25_llm"`, `254` in / `33` out tokens, `1.08 s` (advises consulting a doctor)
- **Q5 (`Instant coffee kaise banaye?`):** `route="bm25_llm"`, `257` in / `51` out tokens, `1.05 s` (Hinglish preparation instructions)
- **Q6 (`Who is the president of France?`):** `route="no_context"`, `0` in / `0` out tokens, `0.01 s`

### Demo Limitations

- **No authentication / RBAC** and **read-only support operations** (suggested replies are editable drafts, not persisted or sent; no ticket closing).
- **Synthetic data only** with a fixed demo reference timestamp (`2026-12-11T08:00:00` IST) and completed-day rounding for overdue shipments; `total_order_value` (`₹943,047`) is gross order value, not realized revenue.
- **Process-local cache:** `ThreadSafeResponseCache` is non-persistent and does not hold a lock during external Gemini calls, so concurrent identical cache misses may trigger separate LLM calls.
- **Historical analytics:** `GET /api/analytics` reflects the static 15-question benchmark rather than live chat telemetry.

## AI Session Logs (`ai-logs/`)

Concise prompt/response logs and complete redacted session transcripts are stored in `ai-logs/`:

- Phase 1: [ai-logs/phase-01-initialization.md](ai-logs/phase-01-initialization.md) | [Raw](ai-logs/raw/phase-01-full-transcript.md)
- Phase 2: [ai-logs/phase-02-knowledge-base.md](ai-logs/phase-02-knowledge-base.md) | [Raw](ai-logs/raw/phase-02-full-transcript.md)
- Phase 3: [ai-logs/phase-03-baseline-chatbot.md](ai-logs/phase-03-baseline-chatbot.md) | [Raw](ai-logs/raw/phase-03-full-transcript.md)
- Phase 4: [ai-logs/phase-04-evaluation-dataset.md](ai-logs/phase-04-evaluation-dataset.md) | [Raw](ai-logs/raw/phase-04-full-transcript.md)
- Phase 5: [ai-logs/phase-05-chatbot-optimization.md](ai-logs/phase-05-chatbot-optimization.md) | [Raw](ai-logs/raw/phase-05-full-transcript.md)
- Phase 6: [ai-logs/phase-06-performance-benchmark.md](ai-logs/phase-06-performance-benchmark.md) | [Raw](ai-logs/raw/phase-06-full-transcript.md)
- Phase 7: [ai-logs/phase-07-database-and-synthetic-data.md](ai-logs/phase-07-database-and-synthetic-data.md) | [Raw](ai-logs/raw/phase-07-full-transcript.md)
- Phase 8: [ai-logs/phase-08-backend-api-development.md](ai-logs/phase-08-backend-api-development.md) | [Raw](ai-logs/raw/phase-08-full-transcript.md)

## Windows Setup (PowerShell)

> **Note:** If PowerShell script execution policy blocks `npm.ps1`, use `npm.cmd` instead of `npm`.

### 1. Backend Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

The API health endpoint is available at `http://localhost:8000/api/health`.

#### LLM Environment Configuration

Configure the following variables in the root `.env` file (see [.env.example](.env.example)):

- `GEMINI_API_KEY`: Your Gemini API key (keep secret; never commit `.env`).
- `GEMINI_MODEL`: `gemini-3.5-flash-lite`

> **Model Selection Note:** `gemini-3.1-flash-lite` returned repeated `503 UNAVAILABLE` errors during initial connectivity testing, so `gemini-3.5-flash-lite` was selected after a successful connectivity test using the official `google-genai` SDK.

### 2. Frontend Setup

```powershell
Set-Location frontend
npm.cmd install
Copy-Item .env.example .env
npm.cmd run dev
```

The frontend dev server runs at `http://localhost:5173`.

## Running Tests, Lint, and Production Build

### Backend Tests

From the project root (`212` passing automated tests across 19 test files in `tests/`):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Lint & Production Build

From `frontend/`:

```powershell
npm.cmd run lint
npm.cmd run build
```

## Known Compatibility Notes

### Vite and Rollup Windows ARM64 Compatibility Workaround

On Windows ARM64 systems with Windows Application Control enabled, unsigned native `.node` addons (such as `@rolldown/binding-win32-arm64-msvc`, `@rollup/rollup-win32-arm64-msvc`, and `oxlint.win32-arm64-msvc.node`) are blocked with `ERR_DLOPEN_FAILED`.

To keep builds and linting working without disabling Windows security settings:

- `frontend/package.json` uses Vite 6 (`vite@^6.3.5`, `@vitejs/plugin-react@^4.5.2`) with an npm `overrides` entry:
  ```json
  "overrides": {
    "rollup": "npm:@rollup/wasm-node@^4.40.0"
  }
  ```
- ESLint (`eslint`, `@eslint/js`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`) replaces Oxlint for `npm run lint`.

### Starlette Deprecation Warning

Running `pytest` currently emits a non-blocking warning from FastAPI/Starlette:

```text
StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
```

All tests pass; this warning comes from Starlette's `TestClient` dependency transition.
