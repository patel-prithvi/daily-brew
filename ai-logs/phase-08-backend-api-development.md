# Phase 8 Backend APIs & Chatbot Integration — Concise Conversation Log

- **Project:** Daily Brew — AI & Customer Support Platform
- **Complete Raw Transcript:** [raw/phase-08-full-transcript.md](raw/phase-08-full-transcript.md)

---

## Exchange 1

### User ()

<USER_REQUEST>
We have successfully completed and pushed Phases 1–7 of the Daily Brew internship assignment.

We are now starting Phase 8: Support Operations Backend APIs and Chatbot Integration.

Read and understand:
- AGENTS.md
- README.md
- backend/main.py
- backend/database.py
- backend/schema.sql
- scripts/seed_database.py
- optimized.py
- routing.py
- response_cache.py
- frontend/src/services/api.js
- Existing database and chatbot tests.

Verify:
1. Current Git branch and clean working tree.
2. Previous Phase 7 commit.
3. Existing FastAPI application structure.
4. Database connection and initialization functions.
5. Existing SQLite schema and indexes.
6. Database record counts.
7. Optimized chatbot function signature and response structure.
8. Existing frontend routes.

Run the complete pytest suite.

For Phase 8, we will implement modular FastAPI endpoints for customer and order search, delayed shipments, support tickets, editable suggested replies, dashboard statistics, Brew Buddy chat and AI performance analytics.

Use the existing SQLite database and optimized chatbot implementation.

Keep the implementation simple, modular and easy to explain during an interview.

Do not create or modify any files yet.

Do not change the existing chatbot optimization logic, knowledge base, benchmark results, database records or frontend.

Do not install dependencies, make external API calls, commit or push anything.

Report project readiness and potential issues.

Wait for my next instruction.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T10:31:02+05:30.
</ADDITIONAL_METADATA>
<USER_SETTINGS_CHANGE>
The user changed setting `Model Selection` from None to Gemini 4 Hydrogen (Medium). No need to comment on this change if the user doesn't ask about it. If reporting what model you are, please use a human readable name instead of the exact string.
</USER_SETTINGS_CHANGE>

## Exchange 2

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/main.py, backend/database.py, backend/schema.sql and the existing database tests.

Implement the customer and order search API for Part C.

Create:
- backend/routes/__init__.py
- backend/routes/orders.py
- backend/services/__init__.py
- backend/services/orders.py
- tests/test_orders_api.py

Update backend/main.py only as necessary to register the orders router.

Implement:

GET /api/orders/search?q=SEARCH_VALUE

Requirements:

1. Accept exact searches by:
   - Customer phone number.
   - Order ID.
   - AWB tracking number.

2. Strip leading and trailing whitespace. Support case-insensitive order ID and AWB input normalization where appropriate, without preventing indexed lookups.

3. Resolve the matching customer regardless of which identifier was searched.

4. Return ALL orders belonging to that customer, not just the matched order.

5. Sort orders by created_at descending, with order_id as a deterministic tie-breaker.

6. Return a consistent JSON response containing:
   - query
   - matched_by (phone, order_id or awb)
   - customer (customer_phone and customer_name)
   - total_orders
   - orders

7. Each order must include:
   - order_id
   - customer_phone
   - created_at
   - shipped_at
   - status
   - courier
   - awb
   - pincode
   - items
   - total

8. Preserve nullable shipment fields as JSON null.

9. Use parameterized SQL queries and existing database connection helpers.

10. Use existing indexes. Avoid full table scans, wildcard searches and loading the entire database into Python.

11. Handle errors consistently:
   - Missing, blank or excessively long search query: HTTP 422.
   - No matching customer or order: HTTP 404.
   - Database unavailable: appropriate safe HTTP error without exposing internal paths or SQL details.

12. Define deterministic behavior if an identifier could match more than one search type.

13. Use a separate database connection per request.

14. Keep database access separate from FastAPI route handling.

15. Make the database dependency overridable so automated tests can use isolated temporary databases.

16. Add automated tests covering:
   - Search by phone.
   - Search by order ID.
   - Search by AWB.
   - All three identifiers resolving to the same customer and complete order history.
   - Newest-first sorting.
   - Equal timestamp tie-breaking.
   - Whitespace normalization.
   - Lowercase order ID and AWB input.
   - Unknown identifiers.
   - Missing and blank queries.
   - Excessively long queries.
   - SQL injection input.
   - Nullable shipment fields.
   - Database error handling.

17. Test the endpoint using FastAPI TestClient and isolated temporary databases.

18. Run the complete pytest suite.

19. Perform a local smoke test against the default database using the original sample customer phone 9876500011, order ID DB10231 and AWB DL883201.

Verify that all three searches return the same customer and complete order history.

Do not modify database records, schema, generated CSV files, chatbot modules, frontend or benchmark results.

Do not implement delayed shipment, ticket or dashboard endpoints yet.

Do not install dependencies, make external API calls, commit or push anything.

Report created files, endpoint response structure, actual smoke test results, query behavior and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T10:39:01+05:30.
</ADDITIONAL_METADATA>

## Exchange 3

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/database.py, backend/schema.sql, backend/routes/orders.py, backend/services/orders.py, scripts/seed_database.py and the existing database and API tests.

Implement the delayed shipment API for Part C.

Update:
- backend/routes/orders.py
- backend/services/orders.py

Create:
- backend/config.py
- tests/test_delayed_shipments_api.py

Implement:

GET /api/orders/delayed?page=1&page_size=20

Requirements:

1. An order is delayed only when:
- status is shipped.
- shipped_at is strictly earlier than the reference timestamp minus 7 days.

2. Exactly 7 days must not be flagged as delayed.

3. Packed, delivered and returned orders must never be flagged.

4. Centralize the demo reference timestamp in backend/config.py:
2026-12-11T08:00:00

Use Indian local time consistently. Do not silently use the current system clock.

5. Use parameterized SQL and the existing idx_orders_status_shipped index.

6. Return delayed orders sorted by shipped_at ascending, so the longest-delayed orders appear first. Use order_id as a deterministic tie-breaker.

7. Implement server-side pagination using LIMIT and OFFSET.

8. Default page size: 20.
Maximum page size: 100.
Page and page_size must be positive integers.

9. Use COUNT(*) to calculate the total number of delayed shipments. Do not fetch all matching orders to calculate the count.

10. Return a consistent JSON response containing:
- as_of
- delay_threshold_days
- total_delayed
- page
- page_size
- total_pages
- orders

11. Each order must contain:
- order_id
- customer_phone
- customer_name
- created_at
- shipped_at
- status
- courier
- awb
- pincode
- items
- total
- days_since_shipment
- days_overdue

Calculate elapsed days consistently using the reference timestamp. Document whether these values represent fractional or completed days.

12. Reuse the existing database dependency and safe database error handling.

13. Invalid pagination parameters must return HTTP 422.

14. A valid page beyond the available results should return an empty orders list with correct pagination metadata.

15. Add automated tests covering:
- Shipment older than 7 days.
- Exactly 7 days.
- 7 days and 1 second.
- Shipment younger than 7 days.
- Exclusion of packed, delivered and returned orders.
- Oldest shipment first.
- Deterministic tie-breaking.
- Customer name inclusion.
- Correct elapsed-day calculations.
- Default pagination.
- Custom pagination.
- Invalid pagination.
- Empty results.
- Page beyond available results.
- Database error handling.

16. Use isolated temporary databases for automated tests.

17. Perform a local smoke test against the default database and verify:
- total_delayed = 111.
- Default page returns 20 records.
- Default total_pages = 6.
- Page 6 returns 11 records.
- Page 7 returns zero records.
- No duplicate orders across pages.
- Every returned order satisfies the delay condition.

18. Verify actual index usage with EXPLAIN QUERY PLAN.

19. Run the complete pytest suite.

Do not modify existing customer search behavior, database schema, database records, generated datasets, chatbot modules, frontend or benchmark results.

Do not implement ticket or dashboard endpoints yet.

Do not install dependencies, make external API calls, commit or push anything.

Report modified files, response structure, pagination behavior, actual smoke test results, query plans and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T10:41:43+05:30.
</ADDITIONAL_METADATA>

## Exchange 4

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/main.py, backend/config.py, backend/database.py, backend/schema.sql, existing order routes, order services and API tests.

Implement the support ticket API for Part C.

Create:
- backend/routes/tickets.py
- backend/services/tickets.py
- tests/test_tickets_api.py

Update backend/main.py only as necessary to register the tickets router.

Implement:

GET /api/tickets?page=1&page_size=20&status=open

GET /api/tickets/{ticket_id}

REQUIREMENTS

1. Ticket listing endpoint:

- Default to open tickets.
- Support status filters: open, closed and all.
- Sort tickets by created_at DESC, ticket_id ASC.
- Implement server-side pagination.
- Default page size: 20.
- Maximum page size: 100.
- Use COUNT(*) for pagination totals.
- Invalid status or pagination parameters must return HTTP 422.

2. Each ticket must include:

- ticket_id
- customer_phone
- customer_name
- created_at
- channel
- message
- status
- open_ticket_count
- has_multiple_open_tickets
- latest_order

3. Latest order:

- Retrieve the customer's latest order using created_at DESC, order_id ASC.
- Include all existing order fields.
- Include an is_delayed boolean using the centralized reference timestamp and existing seven-day delay rule.
- Return latest_order as null if the customer has no orders.
- Do not assume that the latest order is necessarily the order referenced in the customer's complaint.

4. Multiple open-ticket detection:

- Count only open tickets belonging to the same customer.
- Set has_multiple_open_tickets to true when open_ticket_count is greater than 1.
- Closed tickets must not contribute to the open-ticket count.
- Apply the same customer-level flag consistently across ticket responses.

5. Ticket listing response structure:

- as_of
- status
- total_tickets
- page
- page_size
- total_pages
- tickets

6. Ticket details endpoint:

- Return one ticket using the same ticket structure.
- Normalize ticket ID input appropriately.
- Return HTTP 404 for an unknown ticket ID.
- Return HTTP 422 for invalid or excessively long ticket IDs.

7. Database requirements:

- Reuse the existing overridable database dependency.
- Use parameterized SQL.
- Use existing indexes.
- Avoid N+1 database queries when listing tickets.
- Retrieve customer information, latest orders and open-ticket counts efficiently using SQL joins, indexed subqueries or batched queries.
- Do not load all orders or tickets into Python.
- Reuse safe database error handling.

8. Automated tests:

- Default open-ticket listing.
- Closed and all status filters.
- Ticket detail lookup.
- Unknown ticket ID.
- Customer information.
- Latest order selection.
- Equal timestamp tie-breaking.
- Customer without orders.
- Multiple open-ticket flag.
- Closed tickets excluded from open-ticket counts.
- Delayed latest-order flag.
- Pagination and sorting.
- Invalid query parameters.
- Empty results.
- SQL injection input.
- Database error handling.

Use isolated temporary databases.

9. Perform a local smoke test against the default database and verify:

- Open tickets: 120.
- Closed tickets: 80.
- All tickets: 200.
- Default page returns 20 tickets.
- Default open-ticket listing has 6 pages.
- Exactly 29 distinct customers have multiple open tickets.
- Ticket T501 resolves to Asha R and latest order DB10233.
- Ticket T502 resolves to the correct customer and actual latest order.
- Every latest order belongs to the correct customer.
- No duplicate tickets across pages.

10. Verify relevant index usage using EXPLAIN QUERY PLAN.

11. Run the complete pytest suite.

Do not implement suggested reply generation yet. That is the next step.

Do not implement ticket closing, message sending or database mutations.

Do not modify database schema, existing records, generated CSV files, chatbot modules, frontend or benchmark results.

Do not install dependencies, make external API calls, commit or push anything.

Report created files, endpoint response structures, query strategy, actual smoke test results, query plans and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T10:55:28+05:30.
</ADDITIONAL_METADATA>

## Exchange 5

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/config.py, backend/services/tickets.py, backend/routes/tickets.py, backend/services/orders.py, the knowledge base and existing ticket API tests.

Implement deterministic suggested reply generation for Part C.

Create:
- backend/services/replies.py
- tests/test_suggested_replies.py

Update:
- backend/services/tickets.py
- backend/routes/tickets.py only if necessary.

REQUIREMENTS

1. Implement a reusable generate_suggested_reply function using customer information, ticket message and latest order information.

2. Generate appropriate reply templates for:
- Packed orders.
- Shipped orders.
- Delayed shipped orders.
- Delivered orders.
- Returned orders.
- Customers without orders.

3. Personalize replies using available information:
- Customer name.
- Order ID.
- Courier name.
- AWB tracking number.
- Order status.

Never include missing values as None or null in reply text.

4. For packed orders:
- Explain that the latest order is packed and awaiting shipment.
- Do not invent a dispatch date.

5. For shipped orders:
- Include available courier and AWB information.
- Do not invent tracking URLs or guaranteed delivery dates.

6. For delayed shipped orders:
- Acknowledge the delay.
- Apologize for the inconvenience.
- Include available shipment information.
- Suggest further investigation by the support team.
- Do not promise compensation or claim that escalation has already occurred.

7. For delivered orders:
- Explain that records show the order as delivered.
- If the customer reports non-delivery, acknowledge the issue and suggest investigation.
- Do not dismiss the customer's complaint.

8. For returned orders:
- Explain the recorded return status.
- Offer assistance with reviewing available next steps.
- Do not promise refunds, replacements or approvals.

9. For customers without orders:
- Politely request an order ID or additional information.

10. Handle frustrated customers, refund requests, damaged-product complaints and missing-order complaints appropriately.

Use simple deterministic keyword matching where helpful. Do not build an unnecessarily complex intent classification system.

11. The latest order may not be the order referenced in the complaint.

If the ticket explicitly references a different order ID, do not present the latest order as the confirmed subject of the complaint. Ask for clarification or suggest reviewing the referenced order.

12. Keep replies concise, professional, empathetic and grounded in available data.

13. Add suggested_reply as a string field to both:
- GET /api/tickets
- GET /api/tickets/{ticket_id}

14. Generate suggested replies dynamically. Do not persist them in SQLite.

15. The frontend will allow support employees to edit and copy these replies in Phase 9.

Do not implement actual message sending, ticket closing or reply persistence.

16. Do not call Gemini or any external API. Suggested replies must have zero LLM token cost.

17. Preserve the existing ticket response fields, pagination, latest-order logic and multiple-open-ticket flags.

18. Do not introduce additional database queries per ticket for reply generation.

19. Add automated tests covering:
- Packed order reply.
- Shipped order reply.
- Delayed shipment reply.
- Delivered order reply.
- Returned order reply.
- Customer without orders.
- Missing optional shipment information.
- Angry customer complaint.
- Refund request without unsupported promises.
- Delivered but not received complaint.
- Damaged-product complaint.
- Explicitly referenced different order ID.
- Consistent deterministic output.
- Suggested reply included in ticket listing and detail endpoints.

20. Perform a local smoke test using the default database.

Show actual suggested replies for tickets covering every order status, delayed shipments and multiple-open-ticket customers.

Include T501 and T502 specifically.

21. Run the complete pytest suite.

Do not modify database schema, database records, generated CSV files, chatbot modules, frontend or benchmark results.

Do not install dependencies, make external API calls, commit or push anything.

Report created and modified files, reply generation logic, actual example replies, API integration and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T10:58:20+05:30.
</ADDITIONAL_METADATA>

## Exchange 6

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/main.py, backend/config.py, backend/database.py, backend/schema.sql, existing order and ticket services, routes and API tests.

Implement the Support Operations dashboard statistics API.

Create:
- backend/routes/support.py
- backend/services/support.py
- tests/test_support_api.py

Update backend/main.py only as necessary to register the support router.

Implement:

GET /api/support/summary

REQUIREMENTS

1. Return the following JSON response structure:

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

These values are expected results for the current synthetic dataset. Never hardcode the statistics.

2. Calculate all statistics dynamically from SQLite.

3. Use SQL COUNT(*), SUM(), GROUP BY and appropriate aggregate queries.

4. Use COALESCE where necessary so empty databases return zero instead of null.

5. Always include all four order statuses, even when a status has zero records.

6. Reuse the centralized reference timestamp and strict seven-day delay condition from backend/config.py.

7. Count distinct customers with more than one open ticket. Do not count the number of tickets instead of customers.

8. Exclude closed tickets from multiple-open-ticket detection.

9. Use existing indexes and avoid loading complete order or ticket records into Python.

10. Reuse the existing overridable database dependency and safe database error handling.

11. Keep database aggregation logic separate from route handling.

12. Add automated tests covering:
- Correct customer count.
- Correct total order count.
- Correct total order value.
- Correct order status distribution.
- Open and closed ticket counts.
- Delayed shipment count.
- Exactly seven-day shipment boundary.
- Multiple-open-ticket customer count.
- Closed tickets excluded from multiple-open-ticket detection.
- Empty database.
- Missing order status categories returning zero.
- Database error handling.
- Statistics changing correctly when isolated test database records change.

Use temporary isolated databases for tests.

13. Perform a local smoke test against the default database.

Verify every returned statistic against the expected values above and the existing order and ticket APIs.

14. Verify relevant aggregate query plans using EXPLAIN QUERY PLAN.

Do not claim that every aggregate query is an indexed point lookup. Full scans may be appropriate for some aggregate statistics.

15. Run the complete pytest suite.

Do not modify existing order or ticket API behavior, suggested reply logic, database schema, default database records, generated CSV files, chatbot modules, frontend or benchmark results.

Do not implement the Brew Buddy chat or AI performance analytics endpoints yet.

Do not install dependencies, make external API calls, commit or push anything.

Report created files, actual JSON response, aggregation strategy, query plans and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T11:00:35+05:30.
</ADDITIONAL_METADATA>

## Exchange 7

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/main.py, optimized.py, baseline.py, retrieval.py, routing.py, response_cache.py, .env.example and existing chatbot tests.

Implement the Brew Buddy chat API using the existing optimized chatbot engine.

Create:
- backend/routes/chat.py
- backend/services/chat.py
- tests/test_chat_api.py

Update backend/main.py only as necessary to register the chat router.

Implement:

POST /api/chat

Request body:

{
  "question": "How long does cold brew last after opening?"
}

REQUIREMENTS

1. Use the existing optimized.answer() function. Do not rewrite or duplicate chatbot optimization logic.

2. Validate the question using a Pydantic request model:
- Must be a string.
- Strip leading and trailing whitespace.
- Reject empty or whitespace-only questions.
- Maximum length: 1000 characters.
- Invalid input must return HTTP 422.

3. Return the existing optimized chatbot response structure:

- question
- answer
- input_tokens
- output_tokens
- latency_s
- route
- retrieved_ids
- cache_hit

4. Preserve all existing optimization routes:
- bm25_llm
- order_status
- cache_hit
- no_context

5. Preserve medical safety, Hinglish support, retrieval behavior, order-status routing and existing token accounting.

6. Create a shared API-level ResponseCache instance so repeated eligible requests can benefit from caching.

7. Inspect the existing cache and retrieval implementations for concurrency concerns.

Use a simple thread-safe approach to shared cache access. Avoid holding a global cache lock during external Gemini requests.

Do not change the existing optimization algorithms.

8. Use a synchronous FastAPI route or another appropriate approach so blocking Gemini requests do not block the asynchronous event loop.

9. Handle errors safely:
- Invalid input: HTTP 422.
- Missing Gemini configuration: HTTP 503 when an LLM call is required.
- Temporary upstream Gemini unavailability: HTTP 503.
- Other upstream provider failures: HTTP 502.
- Unexpected internal failures: HTTP 500.

Inspect existing exception behavior before implementing error mapping.

Do not expose API keys, stack traces, internal paths or raw provider errors.

10. Deterministic order-status, no-context and valid cache-hit responses must work without requiring a Gemini API call.

11. Do not report a completed support handoff or actual order tracking when no such operation occurred.

12. Keep the endpoint stateless with respect to conversation history.

Do not implement authentication, persistent conversations, chat history or database storage.

13. Add automated tests covering:
- Successful chatbot response.
- Correct response structure.
- Input whitespace normalization.
- Missing question.
- Empty question.
- Whitespace-only question.
- Non-string question.
- Excessively long question.
- Order-status deterministic response.
- No-context deterministic response.
- Repeated eligible questions using the shared cache.
- Medical queries bypassing cache.
- Missing Gemini configuration.
- Temporary upstream unavailability.
- Other provider errors.
- Unexpected internal errors.
- Concurrent cache access.
- No sensitive information exposed in errors.

Mock external LLM calls in automated tests.

Use the actual optimized engine with mocked provider calls wherever practical rather than mocking the entire chatbot for every test.

14. Perform local API smoke tests using:
- Where is my order?
- Who is the president of France?
- How long does cold brew last after opening?
- Repeat the same cold brew question.
- Is cold brew safe during pregnancy?
- Instant coffee kaise banaye?

For LLM-dependent smoke tests, use mocked provider responses and clearly label them as mocked.

Do not make external API calls during this step.

15. Verify that API-free responses report zero input and output tokens.

16. Run the complete pytest suite.

Do not modify existing chatbot algorithms, knowledge base, official benchmark results, evaluation questions, database schema, database records or frontend.

Do not install dependencies, commit or push anything.

Report created files, API response examples, cache concurrency strategy, error handling, smoke test results and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T11:04:14+05:30.
</ADDITIONAL_METADATA>

## Exchange 8

### User ()

<USER_REQUEST>
Read AGENTS.md, README.md, backend/main.py, results_baseline.json, results_optimized.json, eval/questions.txt, eval/expected.md, eval/baseline_review.md, eval/optimized_review.md, eval/performance_comparison.md and eval/cost_analysis.md.

Implement the AI performance analytics API for the Daily Brew support dashboard.

Create:
- backend/routes/analytics.py
- backend/services/analytics.py
- tests/test_analytics_api.py

Update backend/main.py only as necessary to register the analytics router.

Implement:

GET /api/analytics

REQUIREMENTS

1. Use the existing official benchmark result files as the source of truth.

Do not rerun benchmarks or make external API calls.

2. Resolve benchmark file paths relative to the project root rather than the current working directory.

3. Validate both benchmark datasets:
- Exactly 15 questions in each.
- Identical question order.
- Valid token counts.
- Valid non-negative latency values.
- Required response fields.
- Consistency with the evaluation dataset.

4. Calculate metrics dynamically from the raw JSON files instead of hardcoding measured statistics.

5. Return baseline and optimized metrics containing:
- question_count
- total_input_tokens
- total_output_tokens
- total_tokens
- average_input_tokens
- average_output_tokens
- average_latency_s
- median_latency_s
- logical_llm_calls
- api_free_responses
- estimated_cost_per_1000_usd
- estimated_cost_per_1000_inr
- good_answers
- quality_percentage

6. Use the existing manually evaluated quality scores:
- Baseline: 14/15.
- Optimized: 15/15.

Read and validate the existing review scores or use an explicit, documented evaluation metadata structure derived from those reviews.

Never infer answer correctness from token usage or latency.

7. Use the documented pricing assumptions from eval/cost_analysis.md:
- Model: gemini-3.5-flash-lite.
- Input: USD 0.30 per million tokens.
- Output: USD 2.50 per million tokens.
- Illustrative exchange rate: INR 90 per USD.

Clearly identify these as benchmark pricing assumptions, not current live pricing or actual invoices.

8. Use Decimal or another appropriate precision-safe approach for cost calculations.

Avoid premature rounding.

9. Include comparison metrics:
- input_token_reduction_percentage
- output_token_reduction_percentage
- total_token_reduction_percentage
- average_latency_reduction_percentage
- median_latency_reduction_percentage
- estimated_cost_reduction_percentage
- logical_llm_call_reduction_percentage
- quality_improvement_percentage_points

Handle zero denominators safely.

10. Include optimized route distribution:
- bm25_llm
- order_status
- cache_hit
- no_context

Include zero-count routes.

11. Include per-question comparison data:
- question
- baseline_answer
- optimized_answer
- baseline_input_tokens
- optimized_input_tokens
- baseline_output_tokens
- optimized_output_tokens
- baseline_latency_s
- optimized_latency_s
- optimized_route
- baseline_quality_score
- optimized_quality_score

12. Include benchmark metadata and limitations:
- Official benchmark with 15 questions.
- Same Gemini model for both implementations.
- Manually evaluated answer quality.
- Baseline latency may include retry delays.
- No cache hits in the official unique-question workload.
- Cost estimates exclude infrastructure, taxes and other charges.
- Historical benchmark results, not live application monitoring.

13. Return safe HTTP 503 errors if benchmark files are missing, malformed or inconsistent.

Do not expose internal paths or raw exceptions.

14. Keep analytics calculations separate from FastAPI route handling.

15. Add automated tests covering:
- Correct baseline metrics.
- Correct optimized metrics.
- Cost calculation accuracy.
- Percentage reduction accuracy.
- Quality scores.
- Route distribution.
- Per-question comparisons.
- Missing benchmark files.
- Malformed JSON.
- Mismatched question order.
- Invalid token or latency values.
- Incorrect question count.
- Zero-denominator handling.
- Safe API error responses.

Use isolated temporary fixtures for invalid-data tests. Never modify the official benchmark files.

16. Perform a local API smoke test using the official benchmark files.

Verify the calculated results against the existing documentation:
- Baseline total input tokens: 15,284.
- Optimized total input tokens: 3,295.
- Baseline total output tokens: 498.
- Optimized total output tokens: 467.
- Input token reduction: 78.44%.
- Total token reduction: 76.16%.
- Estimated cost reduction: 63.02%.
- Average latency reduction: 79.62%.
- Baseline estimated cost per 1000 questions: approximately INR 34.98.
- Optimized estimated cost per 1000 questions: approximately INR 12.94.
- Quality: 14/15 versus 15/15.
- Logical LLM calls: 15 versus 13.
- Optimized route distribution: 13 bm25_llm, 1 order_status, 1 no_context, 0 cache_hit.

Investigate and report any discrepancies rather than forcing values to match.

17. Run the complete pytest suite.

Do not modify chatbot algorithms, official benchmark results, evaluation questions, expected answers, manual review scores, existing database records or frontend.

Do not install dependencies, make external API calls, commit or push anything.

Report created files, response structure, calculated metrics, validation strategy, smoke test results and automated test results.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T11:10:29+05:30.
</ADDITIONAL_METADATA>

## Exchange 9

### User ()

<USER_REQUEST>
Read AGENTS.md, backend/main.py, all backend routes and services, existing chatbot modules, database configuration, README.md and existing automated tests.

Perform final backend integration and regression testing for Phase 8.

All eight API endpoints have been implemented. Do not add new features.

### 1. API integration verification

Verify all endpoints using FastAPI TestClient:

- GET /api/health
- GET /api/orders/search
- GET /api/orders/delayed
- GET /api/tickets
- GET /api/tickets/{ticket_id}
- GET /api/support/summary
- POST /api/chat
- GET /api/analytics

Verify HTTP status codes, response structures, JSON serialization and expected data types.

### 2. Cross-endpoint consistency

Verify:

- Searching by customer phone, order ID and AWB returns the same customer and complete order history.
- Latest orders in ticket responses match the customer's order history.
- Delayed shipment flags match the centralized seven-day delay rule.
- Dashboard delayed shipment count matches the delayed shipments endpoint.
- Dashboard ticket counts match the ticket listing endpoint.
- Multiple-open-ticket customer counts are consistent.
- Suggested replies use the correct latest-order information.
- Analytics metrics match the official benchmark files.

### 3. Error handling and security review

Check:

- Invalid and missing request parameters.
- Unknown customer, order and ticket identifiers.
- SQL injection resistance.
- Database unavailability.
- Missing or malformed benchmark files.
- Gemini provider errors.
- Sensitive information exposure in API errors.
- CORS configuration for the existing frontend.
- API key protection.
- Cache eligibility for medical and personal questions.
- Thread-safe cache access and concurrent retrieval behavior.

Verify that no customer database information is automatically passed to Gemini.

Do not implement authentication or production infrastructure in this step. Document any relevant demo limitations.

### 4. Live Gemini integration smoke test

Use the existing configured Gemini model and API key.

Use a fresh API-level cache.

Send these questions through the actual POST /api/chat endpoint:

1. How long does cold brew last after opening?
2. Repeat the exact same question.
3. Where is my order?
4. Is cold brew safe during pregnancy?
5. Instant coffee kaise banaye?
6. Who is the president of France?

Expected behavior:

- Question 1: BM25 retrieval and real Gemini response.
- Question 2: Cache hit with zero tokens.
- Question 3: Deterministic order-status response with zero tokens.
- Question 4: Medical safety response recommending consultation with a doctor.
- Question 5: Appropriate Hinglish preparation instructions.
- Question 6: No-context response with zero tokens.

Limit this smoke test to three logical LLM calls, using the existing bounded retry policy.

Record actual answers, routes, input tokens, output tokens and latency.

Do not fabricate results if Gemini is unavailable. Do not enable paid billing.

Keep these smoke test results separate from the official benchmark results.

### 5. Backend integration tests

Create tests/test_backend_integration.py only for important cross-endpoint scenarios not already covered by existing tests.

Use isolated temporary databases where appropriate.

Mock external provider calls in automated tests.

Avoid duplicating existing tests merely to increase the test count.

### 6. Final regression verification

Run:

.\.venv\Scripts\python.exe -m pytest

Also verify:

- Backend starts successfully using Uvicorn.
- GET /api/health works on localhost.
- OpenAPI documentation is available at /docs.
- All eight endpoints are registered.
- Existing frontend health connectivity remains compatible.
- Official benchmark files remain unchanged.
- Generated CSV files and default database records remain unchanged.
- No secrets or local database files are tracked by Git.

### 7. Final report

Provide:

- Endpoint verification table.
- Cross-endpoint consistency results.
- Security and error-handling findings.
- Actual live Gemini smoke test results.
- Total automated tests passed.
- Any genuine bugs discovered.
- Any necessary fixes made.
- Remaining limitations.
- Whether the backend is ready for Phase 9 frontend development.

Make only minimal fixes for genuine integration bugs if discovered, and explain every change.

Do not redesign the backend, modify the frontend, install dependencies, rerun official benchmarks, commit or push anything.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T11:12:49+05:30.
</ADDITIONAL_METADATA>

## Exchange 10

### User ()

<USER_REQUEST>
Read AGENTS.md, README.md, AI_NOTES.md, existing ai-logs directory, backend routes and services, and the complete Phase 8 conversation.

Finalize Phase 8 documentation and AI usage logs.

### 1. Update README.md

Preserve all existing documentation, benchmark results, setup instructions and previous phase information.

Add a Backend API section containing:

- All eight API endpoints.
- HTTP methods.
- Endpoint purpose.
- Query parameters and request bodies.
- Example requests and responses.
- Common HTTP error codes.
- Swagger documentation URL: http://localhost:8000/docs.

Document:

- Customer search by phone, order ID and AWB.
- Complete customer order history.
- Delayed shipment detection and pagination.
- Ticket listing and filtering.
- Latest-order enrichment.
- Multiple-open-ticket customer detection.
- Deterministic suggested replies.
- Dynamic dashboard statistics.
- Optimized Brew Buddy API.
- Thread-safe shared response cache.
- Historical AI performance analytics.

Update the project structure and automated test count to reflect Phase 8.

### 2. Create docs/backend_api.md

Include detailed API contracts for all eight endpoints, example JSON responses, validation rules, pagination behavior, error responses and frontend integration guidance.

Explain:

- Database connection lifecycle.
- Parameterized SQL.
- Existing index usage.
- Batched ticket enrichment without N+1 queries.
- Deterministic reply generation.
- Cache concurrency strategy.
- Safe Gemini error handling.
- Analytics validation and calculation strategy.

### 3. Document actual integration results

Include the six-question live Gemini smoke test from Phase 8.

Preserve actual recorded answers, routes, token counts and latency values.

Clearly distinguish these live integration results from the official 15-question benchmark and earlier mocked API tests.

Record:
- 212 automated tests passed.
- All eight endpoints verified.
- Three logical LLM calls.
- Three API-free responses.
- Successful Uvicorn startup.
- Working Swagger documentation.
- Cross-endpoint consistency verification.

Investigate the initial failed integration verification command and document its actual cause if available. Do not invent a bug or claim every command succeeded on its first attempt.

### 4. Document demo limitations

Clearly explain:

- No authentication or role-based access control.
- Synthetic customer and order data only.
- Support operations are read-only.
- Suggested replies are editable drafts, not automatically sent messages.
- Latest customer order may not be the order referenced in a complaint.
- Cache is process-local and non-persistent.
- Concurrent identical cache misses may trigger separate LLM calls.
- Fixed demo reference timestamp.
- Completed-day rounding for overdue shipments.
- Total order value is not realized revenue.
- Analytics are historical benchmark results, not live telemetry.
- Production deployment would require authentication, rate limiting and additional privacy controls.

### 5. Export Phase 8 AI conversation logs

Follow the same approach used in Phases 1–7.

Create:

- ai-logs/phase-08-backend-api-development.md
- ai-logs/raw/phase-08-full-transcript.md

The concise log must contain actual user prompts, relevant AI responses, implementation summaries, test results and decisions in chronological order.

The raw log must preserve the actual available conversation transcript.

Do not fabricate missing messages or tool results.

Redact API keys, credentials, personal local paths, session UUIDs and other sensitive information.

Update the README AI logs section.

### 6. AI_NOTES.md

Review Phase 8 for genuine AI mistakes or suboptimal suggestions.

Only record mistakes supported by actual conversation evidence.

Do not invent mistakes or claim that the user caught an issue when the AI caught it itself.

Preserve existing notes.

### 7. Final verification

- Run the complete pytest suite.
- Verify documentation paths and links.
- Verify AI logs contain no secrets.
- Verify .env and local SQLite files remain ignored.
- Verify official benchmark files and generated CSV files remain unchanged.
- Verify no temporary scripts or unrelated files are included.
- Review git status and git diff --stat.

Do not modify application behavior, frontend, official benchmark results, evaluation scores or generated datasets.

Do not install dependencies, make external API calls, commit or push anything.

Report updated documentation, exported log filenames, file sizes, privacy scan results, automated test results and final Git working tree status.
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-11T11:16:05+05:30.
</ADDITIONAL_METADATA>
