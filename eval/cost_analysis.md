# Official Estimated API Cost Comparison

This document calculates the estimated paid-tier Gemini API inference costs for Brew Buddy's baseline ([results_baseline.json](file:///c:/Projects/daily-brew/results_baseline.json)) and optimized ([results_optimized.json](file:///c:/Projects/daily-brew/results_optimized.json)) 15-question benchmarks.

---

## 1. Pricing & Exchange Rate Assumptions

- **Model:** `gemini-3.5-flash-lite` (Google Gemini Developer API, Standard paid tier)
- **Input token price:** `$0.30` per `1,000,000` tokens
- **Output token price:** `$2.50` per `1,000,000` tokens (including thinking tokens)
- **Pricing source:** https://ai.google.dev/gemini-api/docs/pricing
- **Pricing verification date:** December 11, 2026
- **Assumed exchange rate:** `1 USD = 90 INR` *(illustrative conversion assumption only, not a verified market rate)*

---

## 2. Cost Calculation Formulas

All calculations are performed using raw token totals from `results_baseline.json` (`15,284` input, `498` billable output) and `results_optimized.json` (`3,295` input, `467` billable output) at full precision before rounding displayed values:

$$\text{Cost USD} = \left(\frac{\text{input tokens}}{1,000,000} \times 0.30\right) + \left(\frac{\text{billable output tokens}}{1,000,000} \times 2.50\right)$$

$$\text{Cost per 1,000 questions INR} = \left(\frac{\text{total benchmark cost USD}}{15}\right) \times 1000 \times 90$$

---

## 3. Benchmark Cost Breakdown (15 Questions)

| Metric | Baseline | Optimized | Savings | Reduction |
|---|---:|---:|---:|---:|
| Raw input tokens | 15,284 | 3,295 | 11,989 | 78.44% |
| Raw billable output tokens | 498 | 467 | 31 | 6.22% |
| **Input token cost (USD)** | `$0.0045852` | `$0.0009885` | `$0.0035967` | **78.44%** |
| **Output token cost (USD)** | `$0.0012450` | `$0.0011675` | `$0.0000775` | **6.22%** |
| **Total benchmark cost (USD)** | **`$0.0058302`** | **`$0.0021560`** | **`$0.0036742`** | **63.02%** |
| **Average cost per question (USD)** | `$0.00038868` | `$0.00014373` | `$0.00024495` | **63.02%** |
| **Estimated cost / 1,000 questions (USD)** | `$0.388680` | `$0.143733` | `$0.244947` | **63.02%** |
| **Estimated cost / 1,000 questions (INR)** | `₹34.98` | `₹12.94` | `₹22.05` | **63.02%** |

> *Note:* Displayed INR savings per 1,000 questions (`₹22.05`) are computed from unrounded USD savings (`$0.24494667 × 90 = ₹22.0452`), which differs by `₹0.01` from subtracting the rounded display values (`₹34.98 - ₹12.94 = ₹22.04`).

---

## 4. Projected Costs at Scale

Extrapolated from exact unrounded per-question costs (`$0.00038868` baseline vs. `$0.0001437333...` optimized) using `1 USD = 90 INR`:

| Customer Questions | Baseline (USD) | Optimized (USD) | Savings (USD) | Baseline (INR) | Optimized (INR) | Savings (INR) |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | `$0.39` (`$0.388680`) | `$0.14` (`$0.143733`) | `$0.24` (`$0.244947`) | `₹34.98` | `₹12.94` | `₹22.05` |
| 10,000 | `$3.89` (`$3.886800`) | `$1.44` (`$1.437333`) | `$2.45` (`$2.449467`) | `₹349.81` | `₹129.36` | `₹220.45` |
| 100,000 | `$38.87` (`$38.868000`) | `$14.37` (`$14.373333`) | `$24.49` (`$24.494667`) | `₹3,498.12` | `₹1,293.60` | `₹2,204.52` |
| 1,000,000 | `$388.68` | `$143.73` | `$244.95` | `₹34,981.20` | `₹12,936.00` | `₹22,045.20` |

---

## 5. Why Monetary Savings (63.02%) Differ from Total Token Reduction (76.16%)

In [eval/performance_comparison.md](file:///c:/Projects/daily-brew/eval/performance_comparison.md), combined tokens fell by **76.16%** (`15,782` → `3,762`), whereas estimated monetary cost fell by **63.02%** (`$0.0058302` → `$0.0021560`). This difference occurs because **billable output tokens (`$2.50 / 1M`) cost 8.33× more per token than input tokens (`$0.30 / 1M`)**:

- **Baseline cost share:** Input tokens represented `96.84%` of total tokens (`15,284 / 15,782`) and `78.65%` of total cost (`$0.0045852`), while output tokens represented only `3.16%` of tokens (`498`) but `21.35%` of total cost (`$0.0012450`).
- **Optimized cost share:** BM25 retrieval and routing reduced input tokens by `78.44%` (`$0.0045852` → `$0.0009885`), but output tokens fell by only `6.22%` (`$0.0012450` → `$0.0011675`). Consequently, output tokens account for **`54.15%`** of the optimized benchmark cost (`$0.0011675 / $0.0021560`), weighting total monetary savings toward the smaller output-token reduction.

---

## 6. Disclosures & Limitations

- **Estimated paid-tier inference costs only:** These figures are calculated estimates based on published Standard paid-tier rates, not actual billing invoices.
- **Free-tier usage:** Usage on a Gemini API free tier may incur zero API charges within applicable rate and quota limits.
- **Excluded operating costs:** Infrastructure, hosting, storage, taxes, GST, and other operating expenses are excluded.
- **Benchmark distribution assumption:** Cost projections assume production traffic matches the 15-question benchmark's question length, answer length, and route distribution (`13` `bm25_llm`, `1` `order_status`, `1` `no_context`).
- **No caching savings in official benchmark:** `ResponseCache` contributed `0` hits and `0` cost savings in the official 15-question unique-question benchmark; repeated queries in real traffic could yield additional savings.
- **Local response caching vs. Google paid context caching:** Brew Buddy's `ResponseCache` is a local, in-memory application cache that avoids LLM API calls altogether on cache hits, which is distinct from Google's paid server-side context caching feature.
