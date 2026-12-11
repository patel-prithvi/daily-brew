# Dubai Localization Design (Part B Bonus)

This document describes how Brew Buddy can be extended to support customers in **Dubai (United Arab Emirates)** while keeping **India (`IN`)** as the default market and preserving all existing India chatbot behavior.

---

## 1. Current Implementation Status

| Capability | Status | Details |
|---|---|---|
| Market configuration schema | **Implemented** | [config/markets.json](../config/markets.json) defines `IN` (default) and `AE` market metadata. |
| Config validation tests | **Implemented** | [tests/test_markets_config.py](../tests/test_markets_config.py) validates schema, defaults, and required fields. |
| UAE knowledge base (`kb/ae/`) | **Future implementation** | Requires business-approved AED prices, delivery policies, VAT rules, and support details. |
| Market-scoped retrieval & routing | **Future implementation** | Parameterizing `retrieval.py`, `routing.py`, and `optimized.py` by `market_id`. |
| Arabic NLP & RTL frontend UI | **Future implementation** | Arabic text normalization, bilingual synonyms, and `dir="rtl"` chat rendering. |
| Cache isolation by market | **Future implementation** | Including `market_id` in `ResponseCache` keys. |

> **Business Approval Required:** No UAE product prices in AED, delivery commitments/SLAs, VAT/tax policies, or UAE support phone numbers/emails/hours have been invented. All commercial and operational values for `AE` must be supplied and approved by the business before creating `kb/ae/`.

---

## 2. How Brew Buddy Supports Dubai Customers

1. **Market Selection (`IN` default, `AE` opt-in):**
   - `config/markets.json` sets `"default_market": "IN"` so existing India requests behave identically.
   - A future `market` parameter (e.g., from a frontend selector or API header/query param) selects `"AE"`, loading UAE-specific metadata (`AED`, `Asia/Dubai`, `en`/`ar`, `kb/ae`).
2. **English and Arabic Language Support:**
   - Supports both English (`en`) and Arabic (`ar`), matching the customer's input language just as the India bot supports English and Hinglish.
3. **Market-Specific Product Prices in AED:**
   - Product entries in `kb/ae/` will store approved **AED** prices and pack sizes rather than converting INR prices dynamically, ensuring exact catalog pricing.
4. **Local Delivery Policies & Address Formats:**
   - UAE addresses do not use Indian 6-digit PIN codes. `config/markets.json` captures Emirate-based terminology: `building_or_villa`, `street_or_community`, `area`, `emirate`, and optional `P.O. Box / Makani number`.
   - Delivery fees, free-shipping thresholds in AED, and delivery windows require business approval.
5. **Market-Specific Customer Support & Time Zone:**
   - Support handoff messages will reference `Asia/Dubai` (GST, UTC+4) operating hours and UAE support channels once approved by the business.

---

## 3. Adapting the Existing Architecture

### BM25 Retrieval & Arabic Query Support (`retrieval.py`)

- **Per-market KB loading & index cache:** `load_documents(kb_dir)` and `get_kb_hash(kb_dir)` already accept a `kb_dir` argument. Adapting `_get_cached_index()` to key by `market_id` (or `kb_dir`) lets India (`kb/`) and UAE (`kb/ae/`) maintain separate `BM25Okapi` indexes without cross-contamination.
- **Arabic tokenization & normalization:** The current regex `_TOKEN_RE = re.compile(r"[a-z0-9]+")` strips non-ASCII characters. For Arabic queries, tokenization would need Unicode Arabic letter/digit matching plus lightweight normalization (removing *tashkeel* diacritics, normalizing *alef* variants `أ/إ/آ → ا`, and *ta marbuta* `ة → ه`), Arabic stopwords, and English–Arabic synonym mappings.
- **Right-to-Left (RTL) Frontend Support:** When `ar` is detected or selected (listed under `rtl_languages` in `config/markets.json`), the `/brew-buddy` chat UI should apply `dir="rtl"` on Arabic message bubbles and input fields while keeping LTR alignment for English messages and numeric order IDs.

### Deterministic Order-Status Routing (`routing.py`)

- Keep the same conservative lexical design: unambiguous standalone tracking queries in English or Arabic (e.g., *"أين طلبي؟"* / *"Where is my order?"*) return a deterministic `order_status` reply asking for the order number without calling the LLM.
- Mixed-intent queries (refunds, damaged items, delivery charges) and medical queries continue to bypass deterministic shortcuts.

### Medical Safety Consistency

- Medical safety rules remain identical across all markets: `is_medical_query()` runs **before** routing or cache lookup, always prioritizes the market's health-safety KB entry, and never provides medical advice.
- Arabic health/pregnancy/medication terms (e.g., *حمل*, *قلب*, *دواء*, *طبيب*) must be added to `is_medical_query()` before enabling Arabic traffic.

### Cache Isolation Between Markets (`response_cache.py`)

- `make_cache_key(question, model, kb_hash, prompt_version)` already hashes `kb_hash`. Adding `market_id` explicitly to the key payload guarantees that identical English questions (e.g., *"How much does Cold Brew cost?"* or *"What is the shipping charge?"*) never return an India INR answer to a Dubai customer or vice versa.
