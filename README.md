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
- **AI / LLM:** LLM API via environment variables *(planned)*
- **Testing & Linting:** Pytest, FastAPI `TestClient` (`httpx`), ESLint

## Current Project Structure

```text
daily-brew/
├── AGENTS.md
├── AI_NOTES.md
├── README.md
├── .env.example
├── .gitignore
├── requirements.txt
├── ai-logs/
│   ├── .gitkeep
│   ├── phase-01-initialization.md
│   ├── phase-02-knowledge-base.md
│   └── raw/
│       ├── phase-01-full-transcript.md
│       └── phase-02-full-transcript.md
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
    ├── test_health.py
    └── test_knowledge_base.py
```

## Knowledge Base (`kb/`)

The `kb/` directory contains 20 individual UTF-8 text files (`kb-001.txt` through `kb-020.txt`) formatted with `id`, `topic`, and `text` fields for future BM25 retrieval:

- **Original assignment entries (`kb-001.txt` – `kb-005.txt`):** Core Daily Brew knowledge base entries covering `storage`, `brewing`, `health-safety`, `orders`, and `caffeine`.
- **Additional fictional entries (`kb-006.txt` – `kb-020.txt`):** Expanded fictional Daily Brew business policies and product details across `brewing`, `storage`, `caffeine`, `products`, `offers`, and `orders`.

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

From the project root:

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
