# Official Performance Comparison: Baseline vs. Optimized

This document compares the official 15-question benchmark results of the naive baseline chatbot ([results_baseline.json](file:///c:/Projects/daily-brew/results_baseline.json), reviewed in [eval/baseline_review.md](file:///c:/Projects/daily-brew/eval/baseline_review.md)) and the optimized chatbot ([results_optimized.json](file:///c:/Projects/daily-brew/results_optimized.json), reviewed in [eval/optimized_review.md](file:///c:/Projects/daily-brew/eval/optimized_review.md)). Both benchmarks used `gemini-3.5-flash-lite` on the frozen 15-question dataset ([eval/questions.txt](file:///c:/Projects/daily-brew/eval/questions.txt)) in original order.

---

## 1. Baseline vs. Optimized Summary Comparison

| Metric | Baseline | Optimized | Difference / Improvement |
|---|---:|---:|---:|
| Gemini model | `gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` | Same model |
| Completed questions | 15 / 15 | 15 / 15 | — |
| Manual evaluation score | 14 / 15 (93.33%) | 15 / 15 (100.00%) | **+1 (+6.67 pp)** |
| Logical LLM calls | 15 | 13 | **-2 (-13.33%)** |
| API-free responses | 0 | 2 (`order_status`: 1, `no_context`: 1) | **+2** |
| Total input tokens | 15,284 | 3,295 | **-11,989 (-78.44%)** |
| Total billable output tokens | 498 | 467 | **-31 (-6.22%)** |
| Combined tokens (input + output) | 15,782 | 3,762 | **-12,020 (-76.16%)** |
| Average input tokens / question | 1,018.93 | 219.67 | **-799.27 (-78.44%)** |
| Average input tokens / actual LLM call | 1,018.93 | 253.46 | **-765.47 (-75.12%)** |
| Average output tokens / question | 33.20 | 31.13 | **-2.07 (-6.22%)** |
| Average latency | 7.03 s | 1.43 s | **-5.60 s (-79.62%)** |
| Response speedup factor (mean) | 1.00x | 4.91x | **4.91x faster** |
| Median latency | 1.96 s | 1.12 s | **-0.84 s (-42.86%, 1.75x)** |
| Minimum / Maximum latency | 1.10 s / 33.54 s | 0.00 s / 4.51 s | — |

> **Note on combined tokens:** Combined token reduction (`76.16%`) is a raw token-count metric only and does **not** equal monetary cost reduction, because input and output tokens may have different per-token prices.

---

## 2. Calculations & Mathematical Formulas

All calculations below use the unrounded raw values from `results_baseline.json` and `results_optimized.json` before rounding final percentages/averages to 2 decimal places.

1. **Input Token Reduction Percentage:**
   $$\text{Input Reduction (\%)} = \frac{15284 - 3295}{15284} \times 100 = \frac{11989}{15284} \times 100 = 78.4415\% \approx \mathbf{78.44\%}$$

2. **Output Token Reduction Percentage:**
   $$\text{Output Reduction (\%)} = \frac{498 - 467}{498} \times 100 = \frac{31}{498} \times 100 = 6.2249\% \approx \mathbf{6.22\%}$$

3. **Combined Token Reduction Percentage:**
   $$\text{Combined Reduction (\%)} = \frac{(15284 + 498) - (3295 + 467)}{15284 + 498} \times 100 = \frac{15782 - 3762}{15782} \times 100 = \frac{12020}{15782} \times 100 = 76.1627\% \approx \mathbf{76.16\%}$$

4. **Average Latency Reduction Percentage:**
   - Unrounded baseline average latency: $\bar{L}_{\text{base}} = \frac{105.41}{15} = 7.027333\text{ s}$
   - Unrounded optimized average latency: $\bar{L}_{\text{opt}} = \frac{21.48}{15} = 1.432000\text{ s}$
   $$\text{Average Latency Reduction (\%)} = \frac{7.027333 - 1.432000}{7.027333} \times 100 = 79.6224\% \approx \mathbf{79.62\%}$$

5. **Response Speedup Factor:**
   $$\text{Speedup Factor} = \frac{\bar{L}_{\text{base}}}{\bar{L}_{\text{opt}}} = \frac{105.41 / 15}{21.48 / 15} = \frac{105.41}{21.48} = 4.9074 \approx \mathbf{4.91\times}$$

6. **Median Latency:**
   - Sorted baseline latencies (15 values; 8th value is median): `1.10, 1.10, 1.16, 1.17, 1.53, 1.60, 1.89, 1.96, 1.97, 3.17, 5.96, 6.86, 11.44, 30.96, 33.54` → **$\mathbf{1.96\text{ s}}$**
   - Sorted optimized latencies (15 values; 8th value is median): `0.00, 0.01, 0.88, 0.95, 1.01, 1.05, 1.12, 1.12, 1.14, 1.24, 1.36, 1.84, 1.97, 3.28, 4.51` → **$\mathbf{1.12\text{ s}}$**

7. **Logical LLM Call Reduction Percentage:**
   $$\text{LLM Call Reduction (\%)} = \frac{15 - 13}{15} \times 100 = \frac{2}{15} \times 100 = 13.3333\% \approx \mathbf{13.33\%}$$

8. **Answer Quality Improvement (Percentage Points):**
   $$\Delta \text{Quality (pp)} = \left(\frac{15}{15} - \frac{14}{15}\right) \times 100 = 100.0000 - 93.3333 = +6.6667\text{ pp} \approx \mathbf{+6.67\text{ pp}}$$

9. **Average Input Token Reduction per Actual LLM Call:**
   - Unrounded baseline input tokens per LLM call: $\frac{15284}{15} = 1018.933333$
   - Unrounded optimized input tokens per actual LLM call: $\frac{3295}{13} = 253.461538$
   $$\text{Per-Call Input Reduction (\%)} = \frac{1018.933333 - 253.461538}{1018.933333} \times 100 = 75.1248\% \approx \mathbf{75.12\%}$$

---

## 3. Per-Question Comparison

| # | Base In | Opt In | Base Out | Opt Out | Base Latency (s) | Opt Latency (s) | Base Score | Opt Score | Optimized Route |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 1,024 | 271 | 23 | 43 | 1.53 | 1.97 | 1 | 1 | `bm25_llm` |
| 2 | 1,019 | 270 | 20 | 21 | 1.97 | 3.28 | 1 | 1 | `bm25_llm` |
| 3 | 1,018 | 260 | 37 | 37 | 33.54 | 1.36 | 1 | 1 | `bm25_llm` |
| 4 | 1,014 | 257 | 37 | 57 | 30.96 | 4.51 | 1 | 1 | `bm25_llm` |
| 5 | 1,018 | 257 | 28 | 25 | 1.10 | 1.84 | 1 | 1 | `bm25_llm` |
| 6 | 1,025 | 256 | 57 | 33 | 1.89 | 1.12 | 1 | 1 | `bm25_llm` |
| 7 | 1,013 | 0 | 76 | 0 | 1.17 | 0.00 | 1 | 1 | `order_status` |
| 8 | 1,023 | 261 | 33 | 70 | 5.96 | 1.14 | 0 | 1 | `bm25_llm` |
| 9 | 1,016 | 169 | 30 | 18 | 11.44 | 0.88 | 1 | 1 | `bm25_llm` |
| 10 | 1,020 | 260 | 36 | 36 | 3.17 | 0.95 | 1 | 1 | `bm25_llm` |
| 11 | 1,024 | 269 | 33 | 36 | 1.96 | 1.12 | 1 | 1 | `bm25_llm` |
| 12 | 1,022 | 262 | 40 | 53 | 1.10 | 1.24 | 1 | 1 | `bm25_llm` |
| 13 | 1,019 | 249 | 10 | 21 | 6.86 | 1.01 | 1 | 1 | `bm25_llm` |
| 14 | 1,013 | 0 | 19 | 0 | 1.16 | 0.01 | 1 | 1 | `no_context` |
| 15 | 1,016 | 254 | 19 | 17 | 1.60 | 1.05 | 1 | 1 | `bm25_llm` |
| **Total** | **15,284** | **3,295** | **498** | **467** | **105.41** | **21.48** | **14** | **15** | **13 LLM / 2 API-free** |

---

## 4. Contribution of Each Optimization

1. **BM25 Retrieval (`retrieval.py`):**
   - **Primary driver of token savings:** Replaced the full 20-entry knowledge base (`~1,019` input tokens/call) with `top_k=3` retrieved KB entries (`169–271` input tokens/call, averaging `253.46` input tokens/call across the 13 `bm25_llm` requests).
   - Saved `9,963` input tokens across those 13 LLM calls alone (`13,258` baseline vs. `3,295` optimized) while preserving `100%` retrieval relevance for all in-domain questions and prioritizing `kb-003` for medical queries (Q5, Q6).

2. **Deterministic Order-Status Routing (`routing.py`):**
   - Handled Q7 (*"Where is my order?"*) deterministically without an LLM call (`0` input tokens, `0` output tokens, `0.00 s` latency), saving `1,013` input tokens and `76` output tokens compared to the baseline's Q7 response.

3. **No-Context Fallback (`optimized.py`):**
   - Handled off-topic Q14 (*"Who won the IPL?"*) after BM25 returned zero positive-score documents (`0` input tokens, `0` output tokens, `0.01 s` latency), saving `1,013` input tokens and `19` output tokens compared to the baseline's Q14 response.

4. **Response Caching (`response_cache.py`):**
   - Contributed `0` cache hits and `0` token savings in the official 15-question benchmark because `run_benchmark()` starts with an empty cache and all 15 questions in `eval/questions.txt` are unique.

---

## 5. Disclosures & Limitations

- **No caching savings in official benchmark:** `ResponseCache` contributed `0` hits and `0` token/latency savings in the official 15-question unique-question benchmark.
- **Cache effectiveness tested separately:** Cache hit behavior (`1` cache hit on a repeated eligible question) was demonstrated separately in the 8-question live smoke test documented in [README.md](file:///c:/Projects/daily-brew/README.md#L189-L205).
- **Transient API retry waits in baseline latency:** Five baseline requests exceeded `5.0 s` (`5.96 s`, `6.86 s`, `11.44 s`, `30.96 s`, `33.54 s`), consistent with `503 UNAVAILABLE` retry backoff waits (`5 s`, `10 s`, `20 s`), whereas the optimized run had zero observed retries (`max 4.51 s`).
- **Latency improvement attribution:** Because baseline average latency (`7.03 s`) was inflated by probable transient `503` retry waits, the observed `79.62%` mean latency reduction (`4.91x` speedup) cannot be attributed entirely to optimization. Median latency (`1.96 s` → `1.12 s`, `1.75x` speedup) is less affected by outliers.
- **Q8 accuracy improvement:** The accuracy gain on Q8 (`0` → `1`, raising total accuracy from `14/15` to `15/15`) is associated with explicit empathy instructions added to `OPTIMIZED_SYSTEM_PROMPT` (*"If the customer is upset, respond empathetically first."*) rather than retrieval or routing alone.
- **Same model:** Both baseline and optimized benchmarks used `gemini-3.5-flash-lite`.
- **Limited dataset:** The 15-question evaluation in `eval/questions.txt` is a small, fixed test dataset and does not represent full production traffic diversity or repeat-query rates.
- **Token reduction ≠ monetary cost reduction:** Combined token reduction (`76.16%`) does not equal monetary cost reduction because input and output tokens may be priced differently.
