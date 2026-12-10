# Daily Brew — AI & Customer Support Platform

> **Status:** This project is currently **in development**. Core scaffolding, routing placeholders, health check integration, and baseline tooling are set up; business logic, database persistence, and AI/chatbot workflows are not yet implemented.

## Purpose

Daily Brew is an AI & Customer Support Platform that pairs a customer-facing AI assistant (**Brew Buddy**) with an internal support operations dashboard for order management, support tickets, and AI performance analytics.

## Assignment Scope

- **Part B:** Customer-facing AI assistant (`/brew-buddy`) with retrieval-augmented support
- **Part C:** Internal support operations dashboard (`/support`, `/support/orders`, `/support/tickets`, `/support/analytics`)

## Technology Stack

- **Frontend:** React.js, Vite, Tailwind CSS, React Router DOM, Lucide React
- **Backend:** Python, FastAPI, Uvicorn, python-dotenv
- **Database:** SQLite *(planned)*
- **Retrieval:** BM25 retrieval *(planned)*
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
├── requirements.txt
├── results_baseline.json
├── ai-logs/
│   ├── .gitkeep
│   ├── phase-01-initialization.md
│   ├── phase-02-knowledge-base.md
│   ├── phase-03-baseline-chatbot.md
│   ├── phase-04-evaluation-dataset.md
│   └── raw/
│       ├── phase-01-full-transcript.md
│       ├── phase-02-full-transcript.md
│       ├── phase-03-full-transcript.md
│       └── phase-04-full-transcript.md
├── eval/
│   ├── baseline_review.md
│   ├── expected.md
│   └── questions.txt
├── kb/
│   ├── kb-001.txt
│   ├── ...
│   └── kb-020.txt
├── backend/
│   ├── __init__.py
│   └── main.py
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
    ├── test_baseline.py
    ├── test_health.py
    └── test_knowledge_base.py
```

## Knowledge Base (`kb/`)

The `kb/` directory contains 20 individual UTF-8 text files (`kb-001.txt` through `kb-020.txt`) formatted with `id`, `topic`, and `text` fields for future BM25 retrieval:

- **Original assignment entries (`kb-001.txt` – `kb-005.txt`):** Core Daily Brew knowledge base entries covering `storage`, `brewing`, `health-safety`, `orders`, and `caffeine`.
- **Additional fictional entries (`kb-006.txt` – `kb-020.txt`):** Expanded fictional Daily Brew business policies and product details across `brewing`, `storage`, `caffeine`, `products`, `offers`, and `orders`.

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

From the project root (12 passing automated tests across `tests/test_baseline.py`, `tests/test_health.py`, and `tests/test_knowledge_base.py`):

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
