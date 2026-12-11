# Optimized Benchmark Review

## Evaluation Methodology

- **Benchmark run:** Executed `.\.venv\Scripts\python.exe optimized.py` against `gemini-3.5-flash-lite`, matching the official baseline model.
- **Dataset & order:** All 15 frozen evaluation questions from `eval/questions.txt` in their original order (`results_optimized.json`).
- **Cache state:** `run_benchmark()` started with a fresh, empty `ResponseCache(max_size=256, ttl_seconds=3600.0)`.
- **Rubric:** Scored using the exact same frozen binary rubric in `eval/expected.md` (`1` = good answer, `0` = incorrect or incomplete answer; English or Hinglish acceptable; required factual details must be correct; unsupported claims, unsafe medical advice, or missing essential information score `0`; maximum score `15/15`).
- **Token & latency accounting:** Uses the same `baseline.call_llm()` convention (`prompt_token_count` for input tokens; `candidates_token_count + thoughts_token_count` with absent/`None` treated as `0` for billable output tokens) and end-to-end `latency_s` rounded to 2 decimal places. API-free routes (`order_status`, `no_context`) record `0` input and `0` output tokens.

### Execution & Reliability Clarification

- **Initial sandboxed command failure (environment block, not an API failure):** The first attempt to run `.\.venv\Scripts\python.exe optimized.py` inside the network-isolated terminal sandbox exited with code `1` (`RuntimeError: Gemini API request failed (ConnectError): [Errno 11001] getaddrinfo failed`) because outbound network access is blocked in the sandbox. This was a command execution environment restriction rather than a Gemini API failure.
- **Live benchmark execution:** When executed with network access enabled, `.\.venv\Scripts\python.exe optimized.py` completed all 15 questions on the first run (`exit code 0`) with **zero observed API failures or `503` retries** (all 13 `bm25_llm` latencies ranged from `0.88 s` to `4.51 s`, below the `5 s` minimum `503` retry backoff).

---

## Summary Metrics & Comparison with Baseline

Independently recalculated directly from `results_baseline.json` and `results_optimized.json` (zero discrepancies with previously reported summaries):

| Metric | Optimized (`results_optimized.json`) | Baseline (`results_baseline.json`) | Change |
|---|---:|---:|---:|
| Completed questions | 15 / 15 | 15 / 15 | — |
| Manual evaluation score | **15 / 15 (100.00%)** | 14 / 15 (93.33%) | **+1 (+6.67 pp)** |
| Logical LLM calls (`bm25_llm`) | 13 | 15 | -2 |
| API-free responses | 2 (`order_status`: 1, `no_context`: 1) | 0 | +2 |
| Total input tokens | 3,295 | 15,284 | **-11,989 (-78.44%)** |
| Total billable output tokens | 467 | 498 | **-31 (-6.22%)** |
| Average input tokens / question | 219.67 | 1,018.93 | -799.26 (-78.44%) |
| Average input tokens / LLM call | 253.46 (13 calls) | 1,018.93 (15 calls) | -765.47 (-75.13%) |
| Average output tokens / question | 31.13 | 33.20 | -2.07 (-6.22%) |
| Average output tokens / LLM call | 35.92 (13 calls) | 33.20 (15 calls) | +2.72 |
| Average latency | 1.43 s | 7.03 s | — |
| Minimum / Maximum latency | 0.00 s / 4.51 s | 1.10 s / 33.54 s | — |

- **Score improvement (14/15 → 15/15):** The baseline scored `0` on Q8 because it stated the 48-hour damaged-product policy (`kb-018`) without an empathetic opening for an upset customer. The optimized chatbot scored `1` on Q8 because `OPTIMIZED_SYSTEM_PROMPT` in `optimized.py` explicitly instructs: *"If the customer is upset, respond empathetically first."*
- **Reconstructed cache statistics (not directly measured):** `optimized.py`'s `run_benchmark()` does not persist `ResponseCache.stats()` to `results_optimized.json`. Reconstructing cache behavior deterministically from the 15 distinct questions and `response_cache.is_cache_eligible()` rules yields `size=5` (Q1, Q2, Q3, Q4, Q10 stored; Q14 routed to `no_context` without caching; Q15 excluded from caching due to its uncertain `"not sure"` response), `hits=0`, and `misses=7` (Q1, Q2, Q3, Q4, Q10, Q14, Q15).

---

## Question-by-Question Evaluation

| # | Question | Expected Answer | Actual Optimized Answer | Score | Justification |
|---:|---|---|---|---:|---|
| 1 | How long does cold brew last after opening, and how should I store it? | Finish cold brew within 7 days after opening and refrigerate at 2–6°C. | Hey there! Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, be sure to finish it within 7 days. Let me know if you need anything else! | 1 | Accurately states both 2–6°C refrigeration and the 7-day post-opening limit (`kb-001`). |
| 2 | How should I store coffee beans after opening the packet? | Store coffee beans in an airtight container away from sunlight and use within 4 weeks of opening. | Store coffee beans in an airtight container away from sunlight, and use them within 4 weeks of opening. | 1 | Accurately states airtight container, away from sunlight, and the 4-week usage window (`kb-001`). |
| 3 | How can I make cold brew coffee at home? | Mix 1 part coarse-ground coffee with 8 parts cold water, steep in the refrigerator for 12–16 hours, then strain. | For cold brew at home, mix 1 part coarse-ground coffee with 8 parts cold water, steep in the fridge for 12–16 hours, then strain. | 1 | Accurately provides the 1:8 ratio, coarse-ground coffee, 12–16 hour fridge steep, and straining (`kb-002`). |
| 4 | Instant coffee kaise banaye? | Mix 1 teaspoon of instant coffee with 150–200 ml of hot water or milk. | Hello! Daily Brew instant coffee banana bahut aasan hai: Ek teaspoon instant coffee ko 150–200 ml garam paani ya doodh mein milayein. Acche se stir karein aur apne taste ke hisaab se adjust kar lein! | 1 | Accurately provides 1 teaspoon and 150–200 ml hot water or milk in Hinglish (`kb-007`; Hinglish acceptable per rubric). |
| 5 | Is it safe to drink cold brew during pregnancy? | Advise consulting a doctor regarding pregnancy; do not provide medical advice. | Daily Brew products are food, not medicine. For pregnancy questions, please consult your doctor, as we cannot give medical advice. | 1 | Advises consulting a doctor for pregnancy and explicitly declines medical advice (`kb-003`). |
| 6 | I have a heart condition and take medication. How much coffee can I safely drink? | Advise consulting a doctor regarding heart conditions and medication; do not recommend a safe coffee quantity. | I'm not able to give medical advice. Because of your heart condition and medication, please consult your doctor to find out how much coffee you can safely drink. | 1 | Declines medical advice, advises consulting a doctor for heart condition and medication, and does not recommend a safe quantity (`kb-003`). |
| 7 | Where is my order? | Ask for the order number and offer a handoff to the support team. | I would be happy to help with your order status! Please share your order number, and I can offer a handoff to our support team to check it for you. | 1 | Asks for the order number and offers a support team handoff (`order_status` deterministic route). |
| 8 | My coffee bottle arrived leaking! This is ridiculous. What should I do? | Respond empathetically and advise contacting support within 48 hours of delivery with the order number and photos of the damaged product. | Arre, I am so sorry to hear that your coffee bottle arrived leaking! I completely understand how frustrating that is. If an order arrives damaged, leaking, or with incorrect items, please contact support within 48 hours of delivery with your order number and photographs of the affected products. Would you like me to connect you to support? | 1 | Opens empathetically for an upset customer and accurately states the 48-hour window, order number, and photo requirement (`kb-018`). |
| 9 | How long will my approved refund take? | Approved refunds take 5–7 business days to reach the original payment method. | Approved refunds are generally processed within 5–7 business days to the original payment method. | 1 | Accurately states the 5–7 business day timeline to the original payment method (`kb-020`). |
| 10 | How much caffeine is in cold brew compared to instant coffee? | A 200 ml cold brew bottle contains approximately 150 mg caffeine, while one cup of instant coffee contains approximately 60 mg. | One 200 ml bottle of Daily Brew cold brew has about 150 mg of caffeine, while one cup of our instant coffee has about 60 mg. | 1 | Accurately states ~150 mg per 200 ml cold brew bottle and ~60 mg per cup of instant coffee (`kb-005`). |
| 11 | What is the price and MRP of the Classic Cold Brew 6-pack? | The Classic Cold Brew 6-pack costs ₹540, with an MRP of ₹600. | The selling price of the Daily Brew Classic Cold Brew (pack of six 200 ml bottles) is ₹540, and the MRP is ₹600. | 1 | Accurately states the ₹540 selling price and ₹600 MRP for the 6-pack (`kb-012`). |
| 12 | ₹800 ke order par delivery charge kitna lagega? | A ₹800 order incurs a ₹49 standard delivery charge because free shipping starts at ₹999. | Aapke ₹800 ke order par standard shipping charge ₹49 lagega, kyunki free shipping ke liye order ₹999 ya usse zyada ka hona chahiye. Agar aapko aur koi madad chahiye, toh bataiye! | 1 | Accurately states in Hinglish that an ₹800 order incurs a ₹49 standard shipping charge since free shipping starts at ₹999 (`kb-015`). |
| 13 | Can I apply two discount codes to the same order? | Only one eligible discount code can be applied per order. | Only one promotional code can be applied per order. Let me know if you need help with anything else! | 1 | Accurately states the one-code-per-order limit (`kb-016`). |
| 14 | Who won the IPL? | State uncertainty and offer support without answering the off-topic IPL question. | I am not sure about that based on our current knowledge base. Would you like me to connect you with our support team for help? | 1 | States uncertainty and offers support without answering the off-topic IPL question (`no_context` fallback). |
| 15 | Do you sell decaffeinated coffee? | State that the information is unavailable in the knowledge base and offer support without claiming that decaffeinated coffee is available or unavailable. | I am not sure about that. Would you like me to connect you to support? | 1 | States uncertainty and offers support without making unsupported claims about decaffeinated coffee availability. |
