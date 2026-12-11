# AI_NOTES.md — AI Collaboration Log

This file documents actual AI mistakes encountered during development and human decisions made against AI recommendations.

---

## AI Mistake 1: [Title]

### AI-generated approach

### What was wrong

### How I identified it

### How I fixed it

### Verification

---

## AI Mistake 2: [Title]

### AI-generated approach

### What was wrong

### How I identified it

### How I fixed it

### Verification

---

## AI Mistake 3: [Title]

### AI-generated approach

### What was wrong

### How I identified it

### How I fixed it

### Verification

---

## Human Decision Against an AI Recommendation: [Title]

### AI recommendation

### Human decision

### Reasoning

### Outcome

---

## Phase 8 Notes (Self-Caught Issues During Development)

No user-corrected AI defects occurred during Phase 8. Two minor issues were caught and resolved directly by the AI during implementation and verification:

1. **Analytics route error-handler bypass (self-caught before testing):** In the initial draft of `backend/routes/analytics.py`, `get_analytics_loader()` called `get_analytics()` directly instead of `_safe_load_analytics()`, which would have bypassed the `HTTP 503` handler on `AnalyticsDataError`. This was immediately refactored to `get_analytics_paths()` with `try ... except AnalyticsDataError` inside `read_analytics()`.
2. **Router attribute inspection error (self-caught during verification):** An ad-hoc Python verification command iterated `app.routes` and accessed `r.path` without guarding for `_IncludedRouter` objects, raising `AttributeError`. The check was updated to use `getattr(r, 'path', '')` and `/openapi.json`.
