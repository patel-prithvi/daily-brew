# AGENTS.md — Daily Brew: AI & Customer Support Platform

## Project Overview

**Project Name:** Daily Brew — AI & Customer Support Platform

This repository houses the Daily Brew AI & Customer Support Platform, combining a customer-facing AI assistant with an internal support operations dashboard.

---

## Technology Stack

- **Frontend:** React.js, Vite, Tailwind CSS
- **Backend:** Python, FastAPI
- **Database:** SQLite
- **Retrieval:** BM25 retrieval
- **AI / LLM:** LLM API (configured via environment variables)

---

## Frontend Routes

| Route | Description |
| --- | --- |
| `/` | Landing page |
| `/brew-buddy` | AI assistant |
| `/support` | Support dashboard |
| `/support/orders` | Order management |
| `/support/tickets` | Support tickets |
| `/support/analytics` | AI performance |

---

## Development Rules

- **Simplicity & Modularity:** Keep code simple, clean, modular, and easy to understand.
- **Minimalism:** Avoid unnecessary dependencies and overengineering.
- **Scope Discipline:** Implement only the features explicitly requested.
- **Starter Preservation:** Preserve the original assignment starter code and sample data.
- **Secrets Management:** Never hard-code API keys or secrets. Use environment variables or `.env` files (excluded from version control).
- **Data Integrity:** Never fabricate evaluation results or AI session logs. Use only synthetic customer data.
- **Verification:** Test functionality after every implementation.
- **Responsiveness:** Maintain responsive UI for both mobile and desktop viewports.
- **Git & CI Hygiene:** Do not automatically commit or push code. Do not create GitHub Actions.
- **Transparency:** Explain important technical decisions and report actual errors accurately.
- **Environment Compatibility:** Maintain compatibility with Windows and PowerShell.

---

## Out of Scope

Do **not** implement any of the following:

- Shopping cart
- Payment gateway
- Checkout
- Full e-commerce functionality
- Real courier and WhatsApp integrations
- Production authentication
