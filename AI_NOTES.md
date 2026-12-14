# AI_NOTES.md — AI Collaboration Log

This file documents three actual AI implementation issues I encountered while building Daily Brew with Antigravity, how I caught and resolved each one, and a human decision I made against an AI recommendation.

---

## AI Mistake 1: Chatbot Failed to Understand Conversational Follow-Ups

### AI-generated approach
The initial Brew Buddy integration in `optimized.py` and `POST /api/chat` treated every incoming message as an isolated, stateless single-turn question. Even after persistent conversation history was added in `localStorage` on the frontend, previous messages were not sent to or resolved by the backend.

### What was wrong
Follow-up questions (such as *"What about instant coffee?"* after asking about cold brew caffeine) and short confirmations (such as *"Yes"* after Brew Buddy offered to connect to support) were evaluated without their preceding context, leading to missed retrieval context or repeated fallback responses.

### How I identified it
During manual browser testing, Brew Buddy asked whether I wanted to connect to support. When I answered *"Yes"*, it returned another uncertainty fallback instead of recognizing my confirmation.

### How I fixed it
I instructed Antigravity to implement bounded conversational memory (`conversation_context.py`), context-aware BM25 retrieval enrichment, and contextual support confirmation (`small_talk.py`), integrated into `optimized.py`, `backend/routes/chat.py`, `backend/services/chat.py`, `frontend/src/services/api.js`, and `frontend/src/pages/BrewBuddyPage.jsx`:
- Bounded history to a maximum of `6` recent completed messages and `2,000` combined characters.
- Used deterministic keyword/domain enrichment for BM25 retrieval without adding an extra LLM query-rewriting call.
- Bypassed response caching for context-dependent questions while preserving caching for standalone queries.
- Evaluated medical safety across both the current question and relevant prior context (`kb-003`, `kb-011`).

### Verification
- Verified in a 9-call live multi-turn Gemini test covering caffeine follow-ups & comparison (`150 mg` vs `60 mg`), cold brew steeping duration (`12–16 hours`), Hinglish pricing (`Uski price kya hai?` → `₹540` / `₹600`), and pregnancy safety follow-ups (`What about just half a bottle?` → advised consulting a doctor without giving a safe limit).
- Verified `"Who won the IPL?"` → `"Yes"` in final browser integration testing (`route: support_handoff`, `0` tokens, prepared demo support request).
- Automated coverage in `tests/test_conversational_context.py` and `tests/test_small_talk_and_handoff.py` (logged in `ai-logs/phase-09-frontend-development.md`, Exchanges 12–13 and 17).

---

## AI Mistake 2: Out-of-Context Questions Triggered Irrelevant Support Escalation & Support Requests Missed Natural Phrasing

### AI-generated approach
The initial fallback returned `no_context` with a support-handoff offer whenever BM25 retrieved zero KB entries, and explicit support matching only checked a narrow list of phrases (e.g., `"connect me to support"`).

### What was wrong
1. Clearly unrelated everyday questions triggered a customer-support offer and allowed an irrelevant support request to be prepared.
2. Natural support requests such as `"connect to support team"` did not match the narrow phrase list and fell through to `bm25_llm` (consuming `241` input tokens and `16` output tokens).

### How I identified it
During manual testing:
- I asked `"aaj ka weather kesa hai"`; Brew Buddy offered support and, after I accepted, prepared a Daily Brew support request about the weather.
- I typed `"connect to support team"`; inspection of Response details showed it routed to `bm25_llm` (`241` input tokens, `16` output tokens) instead of deterministic support handling.

### How I fixed it
I instructed Antigravity to refine `small_talk.py`:
- Added conservative everyday off-topic handling (`_OFF_TOPIC_TERMS`) so clearly unrelated topics (e.g., weather, jokes) politely explain that Brew Buddy specializes in Daily Brew coffee, products, brewing, storage, and order assistance—without offering support escalation.
- Expanded `_is_direct_support_request()` to cover natural English and Hinglish variations (`connect to support team`, `connect with support`, `talk to support`, `customer support please`, `i want to speak to a human`, `support team se baat karni hai`, `mujhe support se connect karo`) while excluding policy questions containing `"support"` (such as `"When should I contact support for damaged coffee?"`).
- When a direct support request has no substantive prior issue in history, Brew Buddy asks what the customer needs help with rather than preparing an empty request.

### Verification
- Browser verification confirmed `"aaj ka weather kesa hai"` returned a Hinglish Daily Brew scope explanation (`route: small_talk`, `0` tokens, `0.00 s` displayed latency, `0` support buttons) and `"connect to support team"` returned `route: support_handoff` (`0` tokens, `0.00 s`).
- Automated regression tests in `tests/test_small_talk_and_handoff.py` (`test_everyday_unrelated_questions_do_not_offer_support`, `test_explicit_support_request_and_malicious_metadata_ignored`, `test_substantive_question_mentioning_support_uses_kb_pipeline`) passed while preserving the original 15-question historical benchmark (`eval/questions.txt`, `results_optimized.json`) unchanged.

---

## AI Mistake 3: Support Dashboard Failed Intermittently Until Page Refresh

### AI-generated approach
`get_connection()` in `backend/database.py` opened SQLite connections using `sqlite3.connect(target_path)` with Python's default `check_same_thread=True`, while `get_db()` in `backend/routes/orders.py` used a synchronous generator dependency consumed by synchronous FastAPI route handlers.

### What was wrong
Under concurrent requests—such as React `<StrictMode>` double-mounts on `/support` or parallel fetches on `/support/tickets`—FastAPI entered/exited `get_db()` on one AnyIO worker thread and executed the route handler on another worker thread. SQLite raised `sqlite3.ProgrammingError`, which the route handlers caught as `(sqlite3.Error, OSError)` and returned as `HTTP 503: "Database is currently unavailable."`.

### How I identified it
During manual browser testing, directly opening `http://localhost:5173/support` sometimes displayed `"Unable to load support summary"` / `"Database is currently unavailable."`, and refreshing the page made it work. A similar intermittent error also appeared during rapid navigation on `/support/tickets`.

### How I fixed it
I instructed Antigravity to reproduce the 503 error and fix the actual backend root cause rather than hiding it with automatic frontend retries. Antigravity reproduced `sqlite3.ProgrammingError` under concurrent requests (`7/30` HTTP `200`, `23/30` HTTP `503`) and updated `backend/database.py` to:
`sqlite3.connect(target_path, check_same_thread=False, timeout=30.0)`
Each request still receives its own dedicated, short-lived connection via `db_connection()`, never shared across concurrent requests.

### Verification
- **Before fix:** `7/30` successful concurrent requests, `23/30` HTTP `503` failures.
- **After fix:** `30/30` successful concurrent requests (`0` HTTP `503` failures).
- Added 4 regression tests in `tests/test_db_concurrency.py` (30 sequential requests, 30 concurrent `/api/support/summary` requests against Uvicorn, 30 concurrent mixed support requests, and genuine `sqlite3.OperationalError` `503` handling).
- Final integration testing (logged in `ai-logs/phase-09-frontend-development.md`, Exchanges 10 and 17) re-confirmed `30/30` concurrent `200`s and clean first-load `/support` access without refresh.

---

## Human Decision Against an AI Recommendation

### AI recommendation

Use Gemini to dynamically generate suggested replies for every customer support ticket based on the customer's message and order information.

### My decision

I chose to use deterministic reply templates based on the customer's latest order status instead of generating every support reply using Gemini.

### Why I chose a different approach

The customer's order status, courier information, tracking number and shipment details are already available in the SQLite database. Generating routine support replies using an LLM would introduce unnecessary API costs, additional latency and the possibility of inaccurate information.

I realized that not every problem requires an AI-based solution. Traditional programming is more suitable when the required information is structured and the expected response is predictable.

### Implementation

The deterministic reply generation logic was implemented in `backend/services/replies.py`.

Suggested replies are generated using the following order statuses:

- Packed
- Shipped
- Delivered
- Returned

The implementation also considers delayed shipments, customer complaints, refund requests and missing order information.

Support staff can review, edit and copy the suggested replies before using them.

### Outcome

This approach provided:

- Zero LLM API calls for suggested reply generation.
- Zero additional LLM API costs.
- Predictable and consistent responses.
- Reduced risk of hallucinated order information.
- No dependency on Gemini availability for support reply generation.
- Human control through editable suggested replies.

The implementation was verified through automated regression tests in `tests/test_suggested_replies.py` and browser testing covering all four order statuses.

This decision demonstrates my understanding of when to use AI and when a simpler, deterministic programming approach is more appropriate.

---

## Phase 8 Notes (Self-Caught Issues During Development)

No user-corrected AI defects occurred during Phase 8. Two minor issues were caught and resolved directly by the AI during implementation and verification:

1. **Analytics route error-handler bypass (self-caught before testing):** In the initial draft of `backend/routes/analytics.py`, `get_analytics_loader()` called `get_analytics()` directly instead of `_safe_load_analytics()`, which would have bypassed the `HTTP 503` handler on `AnalyticsDataError`. This was immediately refactored to `get_analytics_paths()` with `try ... except AnalyticsDataError` inside `read_analytics()`.
2. **Router attribute inspection error (self-caught during verification):** An ad-hoc Python verification command iterated `app.routes` and accessed `r.path` without guarding for `_IncludedRouter` objects, raising `AttributeError`. The check was updated to use `getattr(r, 'path', '')` and `/openapi.json`.
