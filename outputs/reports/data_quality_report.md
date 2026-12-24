# Data Quality Report — Zippto Night Owl (M1 — 12 Marks)

**Notebook:** `notebooks/02_data_quality_cleaning.ipynb` (fully executed)  
**Audit Tables:** `outputs/tables/cleaning_row_count_summary.csv`, `outputs/tables/cleaning_validation_checks.csv`  
**Cleaned Datasets:** `data/cleaned/` (raw files in `data/raw/` remain 100% untouched)  
**Independent Verification:** DuckDB SQL cross-check matches Python Pandas exactly on row counts, unique IDs, statuses, orphans, and GMV sums.

---

## 1. Executive Summary

Starting from **`340,249` raw rows** in `orders.csv` (`336,547` distinct `order_id`s), our audit identified **5 major data quality issues** requiring cleaning/reconciliation — and confirmed **0 anomalies** across `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, and `cost_rider_by_hour.csv` (beyond parsing date columns).

- **Rows removed (true noise/duplicates):** **`4,602` rows** (`917` QA test orders + `3,685` duplicate order ingestions)
- **Refund adjustment rows preserved & separated (NOT deleted):** **`10,005` `-R` rows** (`INR -3,374,553.45`)
- **Final unique base orders (`orders_clean.csv`):** **`325,642`** (`DELIVERED`: `316,981`; `CANCELLED`: `8,661`)
- **Final unified event ledger (`order_events_clean.csv`):** **`335,647`** (`325,642 + 10,005`)
- **GMV reconciliation difference:** **`INR 0.000000`**
- **Automated validation checks:** **`24 / 24` PASSED**

---

## 2. Detailed Issue-by-Issue Audit

### Issue 1 — QA / Test Orders
- **Affected dataset:** `orders.csv`
- **Detection method:** Checked `is_test == True`, orphan `customer_id` not in `customers.csv`, and `order_id` prefix `T`.
- **Affected records:** **`917` rows** (100% identical set across all 3 detection methods; includes `6` exact dupes inside test rows).
- **Sample records:** `T0255645` (`C_TEST_QA`, `gmv=1.0`, `DELIVERED`), `T0097453` (`C_TEST_QA`, `gmv=1.0`, `DELIVERED`), `T0284164` (`C_TEST_QA`, `gmv=1.0`, `DELIVERED`).
- **Decision & rationale:** **Remove all `917` rows** because they are synthetic QA orders (`customer_id = 'C_TEST_QA'`, `gmv = ₹1.0`, not assigned to any real customer or experiment arm).
- **Row count:** `340,249 → 339,332` (`-917`).
- **Validation:** `0` test orders and `0` orphan `customer_id`s remain in `orders_clean.csv`.

### Issue 2 — Non-Canonical City Spellings, Case & Trailing Whitespace
- **Affected dataset:** `orders.csv` (`city` column; `customers`, `stores`, `riders` already use the 4 canonical names).
- **Detection method:** `value_counts(dropna=False)` printed with `repr()` to expose hidden trailing spaces.
- **Affected records:** **`102,084` non-canonical rows** (non-test), including **`20,615` rows with trailing whitespace** (`'bengaluru '` = `11,592`, `'hyderabad '` = `9,023`).
- **All 13 raw non-test values mapped to 4 canonical cities:**
  - `Bengaluru`: `'Bengaluru'` (`80,069`), `'bengaluru '` (`11,592`), `'Bangalore'` (`11,547`), `'BLR'` (`11,473`)
  - `Mumbai`: `'Mumbai'` (`72,635`), `'Bombay'` (`15,645`), `'mumbai'` (`15,543`)
  - `Gurugram`: `'Gurugram'` (`42,520`), `'Gurgaon'` (`9,194`), `'gurugram'` (`9,060`)
  - `Hyderabad`: `'Hyderabad'` (`42,024`), `'hyderabad '` (`9,023`), `'Hyd'` (`9,007`)
- **Decision & rationale:** Preserve original string in `city_raw`; standardize `city` via `.str.strip().str.lower().map(CITY_MAP)` so city KPIs and duplicate detection never split one city into 3–4 buckets.
- **Row count:** `339,332 → 339,332` (`0` rows dropped).
- **Validation:** `0` unmapped cities; `0` mismatches between `orders_clean.city` and `stores.city`, `riders.city`, or `customers.city`.

### Issue 3 — Mixed UTC (`legacy_pos`) and IST (`app`) Timestamps & Midnight Crossings
- **Affected dataset:** `orders.csv` (`created_at` column).
- **Detection method (3 independent dataset proofs):**
  1. **Dual-source duplicate pairs (`1,543` pairs):** `app - legacy_pos` equals **exactly `+330.0` minutes (+5h 30m)** on **`1,543 / 1,543` (100%)** of pairs.
  2. **`NIGHT15` promo-code hours (pre-dedup):** `app` = `{0: 1629, 1: 1226, 2: 724, 3: 385}` (IST); `legacy_pos` raw UTC = `{18: 345, 19: 590, 20: 387, 21: 245, 22: 83}`; `legacy_pos` after UTC→IST = `{0: 690, 1: 487, 2: 304, 3: 169}` (100% inside 00:00–03:59 IST!).
  3. **24-hour demand curve correlation with `app`:** raw UTC `r = -0.0421` vs. IST-converted **`r = 0.9995`**.
- **Midnight date crossing & night-classification impact (`100,118` unique `legacy_pos` events):**
  - **`10,194`** rows cross calendar midnight into the **next IST date**.
  - **`7,353`** rows shift from apparent UTC night (`00–03`) to actual **IST daytime** (`05:30–09:29 IST`).
  - **`9,982`** rows shift from apparent UTC evening (`18:30–22:29 UTC`) to actual **IST night** (`00:00–03:59 IST`).
  - Total night/day misclassifications prevented: **`17,335` events**.
- **Decision & rationale:** Keep `created_at_raw`; convert all `legacy_pos` (`Z`) timestamps using `tz_convert('Asia/Kolkata')` into `created_at_ist` before classifying night orders (`00:00` inclusive to `04:00` exclusive IST). Flag midnight crossings in `utc_to_ist_crossed_midnight`.
- **Row count:** `339,332 → 339,332` (`0` rows dropped).
- **Validation:** `0` unparseable timestamps; `0` pre-launch night orders; `0` `NIGHT15` outside night hours; `0` `SAVE15` inside night hours; `0` base orders after `2026-11-22 IST`.

### Issue 4 — Duplicate Order Ingestions (3 Distinct Tiers)
- **Affected dataset:** `orders.csv` (non-test rows).
- **Detection method:** Checked duplicates progressively on (a) all 15 original raw columns, (b) after city standardization (same source), and (c) across `app` + `legacy_pos` after city + UTC→IST conversion.
- **Affected records (`3,685` duplicate rows removed; zero conflicting business values):**
  - **4a — Strictly raw exact duplicates:** **`1,127` rows** (`INR 600,904.06`) — all 15 original raw columns identical.
  - **4b — Same-source city-variant duplicates:** **`1,015` rows** (`INR 546,493.23`) — identical once `city` spelling/whitespace was fixed.
  - **4c — Dual-source UTC/IST duplicates:** **`1,543` rows** (`INR 839,470.65`) — e.g., `O0000129` (`app`, `mumbai`, `2026-08-03 07:09:24` vs `legacy_pos`, `Mumbai`, `2026-08-03T01:39:24Z`), `O0000131` (`app`, `2026-08-07 06:21:08` vs `legacy_pos`, `2026-08-07T00:51:08Z`).
- **Decision & rationale:** Sort deterministically (prefer `app` over `legacy_pos`, and canonical `city_raw == city`) and remove duplicate copies — keeping exactly 1 record per unique `order_id`.
- **Row count:** `339,332 → 338,205 → 337,190 → 335,647`.
- **Validation:** `0` duplicate `order_id`s remain in `order_events_clean.csv` (`335,647` unique IDs).

### Issue 5 — Negative Refund Records (`-R` Financial Adjustment Events)
- **Affected dataset:** `orders.csv` (`status == 'REFUNDED'`, negative `gmv`).
- **Detection method:** Filtered `status == 'REFUNDED'` and `gmv < 0`; checked `order_id` suffix `-R`; joined `base_order_id = order_id[:-2]` to non-refund orders.
- **Affected records:** **`10,005` unique refund rows** (`INR -3,374,553.45` total `refund_gmv`).
  - **100% (`10,005 / 10,005`)** end with `-R`, have negative `gmv`, `discount = 0.0`, `delivery_fee = 0.0`, `delivered_minutes = NaN`, and match a unique **`DELIVERED`** base order (`0` orphans!).
  - **`66` full refunds** (`refund_ratio ≥ 0.999`); **`9,939` partial refunds** (`0.20` to `0.99`; mean `0.6001`, median `0.60`).
  - **Timing:** **Exact `360` minutes (6 hours)** after the base order for **all `10,005` refunds**!
  - **Critical boundary catch:** **`4,303` refunds cross the day/night boundary** relative to their base order (e.g., `O0000008` placed `19:50:14` daytime, refunded `O0000008-R` at `01:50:14` night!).
- **Decision & rationale:** **DO NOT DELETE.** Separate into `data/cleaned/refunds_clean.csv` linked via `base_order_id`, and keep base orders (`DELIVERED + CANCELLED`) in `data/cleaned/orders_clean.csv`. In Phases 4 & 6, attribute every refund adjustment to its **base order's** timestamp/hour/night flag/store/city so refund events never masquerade as extra night/day orders!
- **Row count:** `335,647` events split cleanly into **`325,642` base orders** + **`10,005` refund events**.
- **Validation:** `0` orphan refunds; max `1` refund per `base_order_id`; `base_gmv + refund_gmv = INR 181,101,264.32` (matches unified events to `INR 0.000000`).

---

## 3. Checks That Passed Cleanly (No Cleaning Required)

- **Missing values:** `promo_code` null (`280,899` raw) represents orders with no promo; `delivered_minutes` null (`18,921` raw = `CANCELLED + REFUNDED`) is structurally expected (`0` nulls on `DELIVERED`, `0` non-nulls on `CANCELLED`).
- **Delivery durations:** `4.0` to `27.0` minutes (0 non-positive/invalid). `101,995` orders exceeded `promised_minutes` (`10` min day / `15` min night) — valid operational SLA breaches, **not** data errors.
- **Financial & promo integrity:** `0` `gmv <= 0` in base orders; `0` `discount < 0` or `> gmv`; `max(|discount - min(15% * gmv, 75)|) = INR 0.00` across all promo orders.
- **Date range (base orders):** Exact `112` days (`Monday 2026-08-03 06:00:31` to `Sunday 2026-11-22 23:59:33` IST = 8 pre-launch + 8 post-launch weeks; `0` base orders on `2026-11-23` — that date only appeared in raw data due to 6-hour-lagged `-R` refunds from Sunday night orders).
- **Dimension tables:** `customers` (`42,000`), `stores` (`28`), `riders` (`240`), `experiment_assignment` (`42,000`), `cost_rider_by_hour` (`24`) have `0` duplicates, `0` nulls, `0` whitespace issues, `0` invalid dates, and `0` city/prefix mismatches.

---

## 4. Before-and-After Row Count & GMV Reconciliation

| Stage | Rows | Delta | Unique `order_id` | GMV Impact / Total (INR) |
|---|---:|---:|---:|---:|
| 0. Raw `orders.csv` | 340,249 | 0 | 336,547 | (includes `917` test rows @ `₹1.0`) |
| 1. Remove test QA orders (`is_test=True`) | 339,332 | -917 | 335,647 | `183,088,132.26` |
| 2. Standardize `city` (13 → 4 + strip) | 339,332 | 0 | 335,647 | — |
| 3. Convert `legacy_pos` UTC → IST | 339,332 | 0 | 335,647 | — |
| 4a. Drop strictly raw exact duplicates | 338,205 | -1,127 | 335,647 | `-600,904.06` |
| 4b. Drop city-variant duplicates (same source) | 337,190 | -1,015 | 335,647 | `-546,493.23` |
| 4c. Drop dual-source UTC/IST duplicate pairs | 335,647 | -1,543 | 335,647 | `-839,470.65` |
| **Unified `order_events_clean.csv`** | **335,647** | — | **335,647** | **`181,101,264.32`** |
| **5a. Base orders (`orders_clean.csv`)** | **325,642** | -10,005 | **325,642** | **`184,475,817.77`** |
| **5b. Refund events (`refunds_clean.csv`)** | **10,005** | +10,005 | **10,005** | **`-3,374,553.45`** |
| **Reconciliation (`Base + Refund - Events`)** | **335,647** | **0** | — | **`0.000000`** |
