# Daily Brew — AI & Customer Support Platform

**Daily Brew** is a fictional direct-to-consumer (D2C) specialty coffee brand built for the **Gutbasket Associate Software Engineer Internship** take-home assignment. The repository implements **Part B (mandatory)**—a retrieval-augmented, cost-optimized AI customer assistant (**Brew Buddy**)—and **Part C**—an internal **Support Operations** workspace backed by SQLite and FastAPI.

*(Note: Part A is not part of this submission.)*

---

## Official Benchmark Results (Part B)

The naive full-context baseline ([baseline.py](baseline.py)) and the optimized chatbot ([optimized.py](optimized.py)) were evaluated on the frozen 15-question dataset ([eval/questions.txt](eval/questions.txt)) using `gemini-3.5-flash-lite` and the same binary rubric ([eval/expected.md](eval/expected.md)).

| Metric | Baseline | Optimized |
|---|---:|---:|
| Average input tokens | `1,018.93` | `219.67` |
| Average output tokens | `33.20` | `31.13` |
| Estimated cost per 1,000 questions | `₹34.98` | `₹12.94` |
| Average latency | `7.03 s` | `1.43 s` |
| Good answers | `14/15` | `15/15` |

### Key Highlights

- **78.44% input token reduction** (`15,284` → `3,295` total input tokens)
- **76.16% combined token reduction** (`15,782` → `3,762` total tokens)
- **63.02% estimated cost reduction** (`$0.0058302` → `$0.0021560` across 15 questions)
- **79.62% observed average latency reduction** (`7.03 s` → `1.43 s`; median `1.96 s` → `1.12 s`)
- **Answer quality improved from `14/15` (`93.33%`) to `15/15` (`100.00%`)**

> **Measurement Caveats:**
> - These are **historical single-turn benchmark measurements**, not fresh measurements of the final conversational chatbot.
> - Baseline mean latency (`7.03 s`) includes bounded `503 UNAVAILABLE` provider retry backoff waits (`5.96 s`–`33.54 s`), so the entire observed latency improvement cannot be attributed solely to optimization.
> - Scoring `15/15` on the fixed 15-question rubric does not claim 100% accuracy across unseen production queries.

---

## Cost Calculation

- **Model & Pricing Source:** Google Gemini Developer API Standard paid tier for `gemini-3.5-flash-lite` (`$0.30 / 1M` input tokens, `$2.50 / 1M` output tokens including thinking tokens), verified December 11, 2026 at https://ai.google.dev/gemini-api/docs/pricing.
- **Formulas:**
  - `Cost in USD = (input tokens / 1,000,000 × $0.30) + (output tokens / 1,000,000 × $2.50)`
  - `Estimated INR cost per 1,000 questions = (total benchmark cost USD / 15) × 1,000 × 90`
- **Assumptions & Notes:**
  - Uses an illustrative exchange rate of `1 USD = ₹90` (not a live market rate).
  - These are estimated standard API inference costs, not actual invoices, and exclude taxes and hosting infrastructure.
  - The official 15-question benchmark contained **zero cache hits** because all 15 questions are unique; caching benefits were demonstrated separately in smoke tests and live browser verification.
  - Detailed breakdown: [eval/cost_analysis.md](eval/cost_analysis.md) | [eval/performance_comparison.md](eval/performance_comparison.md).

---

## Features

### Part B — Brew Buddy (Customer AI Assistant)

**Core Assignment Features:**
- Original full-KB baseline ([baseline.py](baseline.py)) and 20-entry knowledge base ([kb/](kb/)).
- Frozen 15-question evaluation dataset ([eval/questions.txt](eval/questions.txt)) and manual rubrics ([eval/baseline_review.md](eval/baseline_review.md), [eval/optimized_review.md](eval/optimized_review.md)).
- BM25 retrieval (`top_k=3`) via `rank-bm25` ([retrieval.py](retrieval.py)).
- Deterministic order-status routing ([routing.py](routing.py)) and no-context fallback.
- In-memory LRU+TTL response caching for eligible standalone queries ([response_cache.py](response_cache.py)).
- Medical safety priority (`kb-003`, `kb-011`) and English / Hinglish support.

**Additional Enhancements:**
- Persistent browser-local conversation history (`localStorage`) with rename, delete, and clear-history confirmation.
- Bounded conversational memory ([conversation_context.py](conversation_context.py)) for follow-up questions.
- Deterministic small-talk, off-topic scope replies, and context-aware support confirmation ([small_talk.py](small_talk.py)).
- Editable and copyable demo support request cards in `/brew-buddy`.
- Full-height responsive ChatGPT-style conversational UI with collapsible sidebar and mobile drawer.

### Part C — Support Operations Workspace

**Core Assignment Features:**
- SQLite database ([backend/schema.sql](backend/schema.sql), `data/daily_brew.db`) seeded with synthetic data: `1,000` orders, `350` customers, `200` support tickets (`120` open, `80` closed).
- Customer and order search by exact phone number, order ID, or AWB, displaying complete customer order history sorted newest-first.
- Support ticket queue with `Open`, `Closed`, and `All` filters, latest customer order context, and editable, copyable deterministic suggested replies ([backend/services/replies.py](backend/services/replies.py)).
- Delayed shipment flags (`status = 'shipped'` and `shipped_at` strictly `> 7` days before the fixed dataset snapshot `2026-12-11T08:00:00` IST; `111` orders).
- Multiple-open-ticket flags (`29` customers).

**Additional Enhancements:**
- Support Overview KPI dashboard (`/support`) with order status and ticket breakdown visualizations.
- Historical AI Performance analytics dashboard (`/support/analytics`) with charts and filterable 15-question comparison cards.

---

## Quick Start — Run the Project

### Prerequisites

- **Python:** `3.11+` (developed and verified on `Python 3.14.6`)
- **Node.js:** `20+` (developed and verified on `Node.js v24.18.0`)

### 1. Clone and Set Up Backend

**Windows (PowerShell):**

```powershell
git clone <YOUR_REPOSITORY_URL> daily-brew
cd daily-brew
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
git clone <YOUR_REPOSITORY_URL> daily-brew
cd daily-brew
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Configure Environment Variables

Open `.env` and set your Gemini API key (obtainable from [Google AI Studio](https://aistudio.google.com/)):

```env
FRONTEND_URL=http://localhost:5173
GEMINI_API_KEY=<YOUR_GEMINI_API_KEY>
GEMINI_MODEL=gemini-3.5-flash-lite
```

*(Note: Deterministic chatbot routes—greetings, order-status routing, off-topic scope replies, support handoff—and all Support Operations pages work without making Gemini calls; LLM-generated answers require a configured `GEMINI_API_KEY`.)*

### 3. Initialize & Seed SQLite Database

```bash
python scripts/seed_database.py
```

### 4. Install Frontend Dependencies

```powershell
Copy-Item frontend\.env.example frontend\.env
cd frontend
npm ci
cd ..
```

*(On macOS/Linux, use `cp frontend/.env.example frontend/.env`. On Windows PowerShell, if `npm.ps1` is blocked by execution policy, use `npm.cmd ci`, `npm.cmd run dev`, `npm.cmd run lint`, and `npm.cmd run build`.)*

### 5. Start Backend & Frontend

**Terminal 1 (Backend — `http://localhost:8000`):**

```bash
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 (Frontend — `http://localhost:5173`):**

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser (interactive API docs available at `http://localhost:8000/docs`).

---

## Application Routes & Synthetic Demo Data

| Route | Purpose |
|---|---|
| `/` | Daily Brew brand homepage and product showcase |
| `/brew-buddy` | Customer-facing Brew Buddy AI chat workspace |
| `/support` | Support Operations overview KPIs and quick lookup |
| `/support/orders` | Customer order lookup and paginated delayed shipments |
| `/support/tickets` | Support ticket inbox and editable suggested replies |
| `/support/analytics` | Historical 15-question AI performance analytics |

### Synthetic Demo Identifiers

All customer, order, and ticket records are synthetic demonstration data:
- **Customer phone:** `9876500011` (`Asha R`, 3 orders, 2 open tickets)
- **Order ID:** `DB10231`
- **AWB:** `DL883201`
- **Ticket IDs:** `T501` (`Asha R`, packed latest order), `T502` (`Meera S`, refund inquiry)

---

## Architecture

```mermaid
flowchart LR
    U[React Frontend] -->|/api/chat| API[FastAPI Backend]
    API --> ST[Small Talk & Handoff]
    ST -->|deterministic 0-token| API
    ST -->|medical / substantive| CTX[Bounded Context Resolver]
    CTX --> RT[Order-Status Router & Cache]
    RT -->|hit / deterministic| API
    RT -->|miss| BM25[BM25 Retriever - top_k=3]
    BM25 -->|no match| API
    BM25 -->|docs| LLM[Gemini API]
    LLM --> API

    U2[React Support Workspace] -->|/api/support, /orders, /tickets, /analytics| API
    API --> DB[(SQLite daily_brew.db)]
    API --> EVAL[(eval & benchmark JSONs)]
```

### Key Directories & Modules

- `baseline.py`, `optimized.py`, `retrieval.py`, `routing.py`, `response_cache.py`, `conversation_context.py`, `small_talk.py`: Chatbot pipeline modules.
- `backend/`: FastAPI app (`main.py`, `database.py`, `schema.sql`, `config.py`), `routes/`, and `services/`.
- `frontend/src/`: React + Tailwind CSS v4 app (`layouts/`, `pages/`, `components/ui/`, `components/chat/`, `components/support/`, `components/analytics/`, `services/api.js`, `utils/`).
- `kb/`: 20 knowledge base text files (`kb-001.txt`–`kb-020.txt`).
- `eval/` & `results_*.json`: Frozen evaluation questions, expected rubric, reviews, and official benchmark outputs.
- `scripts/`: Synthetic data generators, database seeder, and scalability benchmark script.
- `docs/`: API reference, database scalability report, and Dubai localization proposal.
- `tests/`: Automated pytest suite (232 tests).

---

## Optimization Techniques & Trade-offs

- **BM25 Retrieval (`retrieval.py`):** Sends only the top 3 KB entries instead of all 20, reducing average input tokens from `1,018.93` to `219.67`. *Trade-off:* Lexical matching can miss queries phrased with unseen synonyms unless synonyms or enrichment terms are present.
- **Deterministic Order-Status Routing (`routing.py`):** Handles unambiguous tracking questions (`"Where is my order?"`) with `0` LLM tokens. *Trade-off:* Excludes mixed-intent queries (refunds, damaged items) so nuanced complaints still reach the LLM.
- **Eligible Response Caching (`response_cache.py`):** Caches repeated standalone factual answers in memory (`LRU + TTL`). *Trade-off:* Context-dependent follow-ups, medical queries, and personalized support requests bypass caching to prevent stale or cross-context answers.
- **No-Context Fallback:** Avoids paying LLM tokens when BM25 retrieves zero relevant KB entries.
- **Deterministic Small-Talk & Support Handoff (`small_talk.py`):** Handles standalone greetings, identity, thanks, everyday off-topic queries (e.g., weather), and support confirmations with `0` tokens while keeping medical safety priority intact.
- **Bounded Conversational Context (`conversation_context.py`):** Limits history to the last `6` completed messages and `2,000` combined characters, treats prior messages as untrusted data so they cannot override KB facts or safety rules, and avoids an extra LLM call for query rewriting.

---

## Database Scalability — 1 Lakh (100,000) Orders

**Does search remain fast at 1 lakh orders?** **Yes**, for indexed point lookups and per-customer order history (`~0.10–0.19 ms` p95 at both `1,000` and `100,000` orders), whereas unpaginated bulk scans materialize tens of thousands of rows and must be paginated.

### SQLite Indexes Used

- `sqlite_autoindex_customers_1`: `customers(customer_phone)` (Primary Key — instant phone lookup).
- `sqlite_autoindex_orders_1`: `orders(order_id)` (Primary Key — instant order ID lookup).
- `sqlite_autoindex_orders_2`: `orders(awb)` (`UNIQUE` — instant AWB lookup while allowing multiple `NULL` AWBs).
- `idx_orders_customer_created`: `orders(customer_phone, created_at DESC)` (pre-sorted newest-first customer history).
- `idx_orders_status_shipped`: `orders(status, shipped_at)` (range-scans delayed shipments where `status = 'shipped'` and `shipped_at < '2026-12-04T08:00:00'`).
- `idx_tickets_status_customer` & `idx_tickets_status_created`: Fast open-ticket grouping (`HAVING COUNT(*) > 1`) and newest-first ticket queues.

Unlike scanning CSV files (`O(N)` per request), B-tree indexes provide `O(log N)` lookups. Full benchmark methodology and measured timings (raw SQLite execution + `fetchall()`, distinct from full HTTP API latency) are in [docs/database_scalability.md](docs/database_scalability.md):

| Query | 1,000 Orders (p95) | 100,000 Orders (p95) |
|---|---:|---:|
| Exact phone lookup | `0.1195 ms` | `0.1490 ms` |
| Exact order ID lookup | `0.1276 ms` | `0.1378 ms` |
| Exact AWB lookup | `0.1248 ms` | `0.1169 ms` |
| Customer order history (newest first) | `0.1482 ms` | `0.1897 ms` |
| Unpaginated delayed shipment scan | `1.6215 ms` (`245` rows) | `279.5994 ms` (`23,230` rows) |

Because delayed shipments grow linearly with order volume, `GET /api/orders/delayed` enforces pagination (`page_size = 20`, max `100`) and evaluates delay against the synthetic `shipped_at` timestamp and fixed dataset reference (`2026-12-11T08:00:00` IST).

---

## Dubai Localization Bonus

[config/markets.json](config/markets.json) and [docs/dubai_localization.md](docs/dubai_localization.md) outline a market-isolation architecture for expanding from India (`IN`, `INR`, `Asia/Kolkata`) to Dubai (`AE`, `AED`, `Asia/Dubai`):
- English, Hinglish, and Arabic (`dir="rtl"` RTL UI support and Arabic tokenization/medical terms).
- Separate market-scoped knowledge bases (`kb/ae/`) with business-approved AED pricing and UAE address/delivery policies.
- Market-aware cache keys (`market_id`) to prevent cross-market response contamination.

*(Status: Configuration schema and architecture proposal only; not an implemented UAE storefront.)*

---

## Testing & Verification

| Check | Command | Result |
|---|---|---|
| Backend Pytest Suite | `.venv\Scripts\python.exe -m pytest -q` | **232 passed, 0 failed** (unit, integration, concurrency, context, small-talk; LLM calls mocked in unit/regression tests) |
| Frontend ESLint | `cd frontend && npm.cmd run lint` | **Passed** (`exit 0`) |
| Frontend Production Build | `cd frontend && npm.cmd run build` | **Passed** (`exit 0`) |
| Live API Endpoints & Concurrency | Live Uvicorn (`8` endpoints + `30` concurrent `/api/support/summary`) | **All 8 endpoints verified (`200`/`404`/`422`); `30/30` concurrent `200`s** |
| Browser E2E & Responsive Sweep | Headless browser (`1440×900`–`375×812`) | **All 6 routes + 404 verified; `0` console errors, `0` failed requests, `0` broken images** |
| Pending-Request Isolation | Temporary delayed mock server (`:8002`) | **Verified** for conversation switching, new chat, clear history, and retry without duplicate messages |

---

## Known Limitations

- **Demo Support Handoff:** Prepares an editable, copyable support request card but does not contact a live agent or create a ticket in SQLite.
- **Read-Only Support Replies:** Suggested replies in `/support/tickets` are editable and copyable only; no messages are sent externally.
- **No Production Authentication:** Staff routes (`/support*`) are open without login or role-based access control.
- **Synthetic Data Only:** All customer, order, and ticket records are synthetic demonstration data.
- **Browser-Local History & Per-Process Cache:** Chat history is stored in `localStorage` (not synced across devices), and `ResponseCache` is in-memory per backend process.
- **Heuristic Context Resolution:** Conversational follow-up detection is deterministic/heuristic and bounded (`6` messages / `2,000` chars).
- **Small Historical Benchmark:** The official benchmark uses `15` single-turn questions and does not measure the later conversational/small-talk additions.
- **Unverified in Headless Environment:** Physical mobile virtual-keyboard resizing on iOS/Android hardware was not tested; deleting an individual pending conversation mid-flight is prevented at the UI layer by disabling the row action menu while a request is loading.

---

## What I Would Do With Another Week (Future Work)

- Add staff authentication and role-based access control for `/support*`.
- Connect support handoff and suggested replies to a real ticketing / messaging backend.
- Add server-side authenticated conversation persistence across devices.
- Expand the evaluation dataset to cover multi-turn, Hinglish, and adversarial edge cases.
- Add semantic/hybrid retrieval evaluation alongside BM25.
- Add production rate limiting, structured telemetry, and live cost alerts.
- Conduct QA on physical iOS and Android devices.

---

## AI-Assisted Development

This project was developed with **Antigravity** under human direction, manual browser testing, and automated test verification.

- **Project Rules:** [AGENTS.md](AGENTS.md)
- **AI Mistakes & Decisions:** [AI_NOTES.md](AI_NOTES.md)
- **Session Logs Index (`ai-logs/`):**
  - Phase 1: [phase-01-initialization.md](ai-logs/phase-01-initialization.md) ([raw](ai-logs/raw/phase-01-full-transcript.md))
  - Phase 2: [phase-02-knowledge-base.md](ai-logs/phase-02-knowledge-base.md) ([raw](ai-logs/raw/phase-02-full-transcript.md))
  - Phase 3: [phase-03-baseline-chatbot.md](ai-logs/phase-03-baseline-chatbot.md) ([raw](ai-logs/raw/phase-03-full-transcript.md))
  - Phase 4: [phase-04-evaluation-dataset.md](ai-logs/phase-04-evaluation-dataset.md) ([raw](ai-logs/raw/phase-04-full-transcript.md))
  - Phase 5: [phase-05-chatbot-optimization.md](ai-logs/phase-05-chatbot-optimization.md) ([raw](ai-logs/raw/phase-05-full-transcript.md))
  - Phase 6: [phase-06-performance-benchmark.md](ai-logs/phase-06-performance-benchmark.md) ([raw](ai-logs/raw/phase-06-full-transcript.md))
  - Phase 7: [phase-07-database-and-synthetic-data.md](ai-logs/phase-07-database-and-synthetic-data.md) ([raw](ai-logs/raw/phase-07-full-transcript.md))
  - Phase 8: [phase-08-backend-api-development.md](ai-logs/phase-08-backend-api-development.md) ([raw](ai-logs/raw/phase-08-full-transcript.md))
  - Phase 9: [phase-09-frontend-development.md](ai-logs/phase-09-frontend-development.md) ([raw](ai-logs/raw/phase-09-full-transcript.md))
- **Architecture & Evaluation Docs:** [docs/backend_api.md](docs/backend_api.md), [docs/database_scalability.md](docs/database_scalability.md), [docs/dubai_localization.md](docs/dubai_localization.md), [eval/performance_comparison.md](eval/performance_comparison.md), [eval/cost_analysis.md](eval/cost_analysis.md).
