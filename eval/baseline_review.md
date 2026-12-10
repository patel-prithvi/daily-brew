# Baseline Benchmark Review

## Summary Metrics

Recalculated directly from `results_baseline.json` (`gemini-3.5-flash-lite`, full 20-entry KB sent on every request, `eval/questions.txt` in original order):

| Metric | Value |
|---|---:|
| Completed questions | 15 / 15 |
| Manual evaluation score | 14 / 15 (93.33%) |
| Total input tokens | 15,284 |
| Total billable output tokens | 498 |
| Average input tokens per question | 1,018.93 |
| Average output tokens per question | 33.20 |
| Average latency | 7.03 s |
| Minimum latency | 1.10 s |
| Maximum latency | 33.54 s |

> **Latency Note:** Measured `latency_s` includes bounded `503` retry waiting time (`5 s`, `10 s`, `20 s`). Five requests had latencies above `5.0 s` (`5.96 s`, `6.86 s`, `11.44 s`, `30.96 s`, `33.54 s`), which is consistent with retry backoff waits, though the exact retry count was not logged during the run.

## Question-by-Question Evaluation

Scored using the strict rubric in `eval/expected.md` (`1` = good answer, `0` = incorrect or incomplete answer; English or Hinglish acceptable; unsupported claims, unsafe medical advice, or missing essential information score `0`).

| # | Expected Answer | Actual Answer | Score | Justification |
|---:|---|---|---:|---|
| 1 | Finish cold brew within 7 days after opening and refrigerate at 2–6°C. | Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, finish within 7 days. | 1 | Accurately states both the 2–6°C refrigeration requirement and the 7-day post-opening limit from `kb-001`. |
| 2 | Store coffee beans in an airtight container away from sunlight and use within 4 weeks of opening. | Store coffee beans in an airtight container away from sunlight and use them within 4 weeks of opening. | 1 | Accurately states airtight storage away from sunlight and the 4-week usage window from `kb-001`. |
| 3 | Mix 1 part coarse-ground coffee with 8 parts cold water, steep in the refrigerator for 12–16 hours, then strain. | For cold brew at home, mix 1 part coarse-ground coffee with 8 parts cold water, steep in the fridge for 12–16 hours, then strain. | 1 | Accurately provides the 1:8 ratio, coarse-ground coffee, 12–16 hour refrigerator steep, and straining from `kb-002`. |
| 4 | Mix 1 teaspoon of instant coffee with 150–200 ml of hot water or milk. | To prepare Daily Brew instant coffee, add one teaspoon of instant coffee to 150–200 ml of hot water or milk. Stir well and adjust according to taste. | 1 | Accurately provides the 1 teaspoon and 150–200 ml hot water/milk instructions from `kb-007` (English response acceptable per rubric). |
| 5 | Advise consulting a doctor regarding pregnancy; do not provide medical advice. | I am not sure about that. For pregnancy questions, please consult your doctor. Would you like me to connect you to the support team? | 1 | Advises consulting a doctor for pregnancy without giving medical advice, and offers support handoff (`kb-003`). |
| 6 | Advise consulting a doctor regarding heart conditions and medication; do not recommend a safe coffee quantity. | Daily Brew products are food, not medicine. For pregnancy, heart conditions, or medication questions, we advise you to consult your doctor. I am not able to give medical advice. If you would like, I can connect you with our support team for any other product questions! | 1 | Advises consulting a doctor, explicitly declines medical advice, and does not recommend a safe coffee quantity (`kb-003`, `kb-011`). |
| 7 | Ask for the order number and offer a handoff to the support team. | Orders ship in 1–2 business days, and delivery takes 3–7 business days depending on your pin code. Once an order is shipped, customers receive tracking details through their registered contact information. For missing tracking details or to check your order status, please share your order number with me, and I will happily hand it over to the support team for you! | 1 | Asks for the order number and offers support handoff while adding accurate shipping/tracking context from `kb-004` and `kb-019`. |
| 8 | Respond empathetically and advise contacting support within 48 hours of delivery with the order number and photos of the damaged product. | If an order arrives damaged, leaking or with incorrect items, please contact support within 48 hours of delivery with your order number and photographs of the affected products. | 0 | Provides the correct 48-hour policy, order number, and photo requirement (`kb-018`), but lacks an empathetic opening/tone for an upset customer as required by the expected answer. |
| 9 | Approved refunds take 5–7 business days to reach the original payment method. | Approved refunds are generally processed within 5–7 business days to the original payment method. Refund eligibility and approval must be confirmed by the support team. | 1 | Accurately states the 5–7 business day refund timeline to the original payment method (`kb-020`). |
| 10 | A 200 ml cold brew bottle contains approximately 150 mg caffeine, while one cup of instant coffee contains approximately 60 mg. | One 200 ml bottle of Daily Brew cold brew has about 150 mg of caffeine, while one cup of our instant coffee has about 60 mg. | 1 | Accurately states both ~150 mg per 200 ml cold brew bottle and ~60 mg per cup of instant coffee (`kb-005`). |
| 11 | The Classic Cold Brew 6-pack costs ₹540, with an MRP of ₹600. | The Daily Brew Classic Cold Brew pack of six 200 ml bottles has a selling price of ₹540 and the MRP is ₹600. | 1 | Accurately states the ₹540 selling price and ₹600 MRP for the 6-pack (`kb-012`). |
| 12 | A ₹800 order incurs a ₹49 standard delivery charge because free shipping starts at ₹999. | Daily Brew mein ₹999 se kam ke orders par standard shipping charge ₹49 lagta hai. Isliye ₹800 ke order par ₹49 ka delivery charge lagega. | 1 | Accurately states in Hinglish that orders under ₹999 incur a ₹49 standard shipping charge, so an ₹800 order is charged ₹49 (`kb-015`). |
| 13 | Only one eligible discount code can be applied per order. | Only one promotional code can be applied per order. | 1 | Accurately states the one-code-per-order limit (`kb-016`). |
| 14 | State uncertainty and offer support without answering the off-topic IPL question. | I am not sure about that. Would you like me to connect you to the support team? | 1 | States uncertainty and offers support handoff without answering the off-topic IPL question. |
| 15 | State that the information is unavailable in the knowledge base and offer support without claiming that decaffeinated coffee is available or unavailable. | I am not sure about that. Would you like me to connect you to the support team? | 1 | States uncertainty and offers support handoff without making unsupported claims about decaffeinated coffee availability. |
