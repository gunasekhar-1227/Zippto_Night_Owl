# Unit Economics Summary — Zippto Night Owl (M2 — 18 Marks)

**Notebook:** `notebooks/05_unit_economics.ipynb` (executed & DuckDB-verified: **`INR 0.000000` diff**)  
**Charts:** `08_night_pnl_waterfall.png`, `09_unit_econ_city_and_hour.png`, `10_night_profitability_by_store.png`  
**Tables:** `outputs/tables/ue_*.csv`

---

## 1. Accounting Rules Applied

From `data/raw/cost_sheet.json` and `cost_rider_by_hour.csv`:
- **Merchandise gross margin:** `22%` of `(GMV - discount + refund_gmv)` (where `refund_gmv <= 0`)
- **Net revenue:** `merchandise_margin_net + delivery_fee`
- **Packaging cost:** `INR 7.00` per delivered order
- **Rider cost:** `INR 58` (`00–03 IST`), `INR 42` (`04–05`, `22–23 IST`), `INR 34` (`06–21 IST`)
- **Night store fixed cost:** `INR 2,300.00` per night-enabled store per night (`16 stores x 56 nights = 896 store-nights = INR 2,060,800.00`; verified **0 zero-order store-nights**, min `10` orders/store-night)
- **Cancelled orders (`8,661`):** Primary model assumes `INR 0` revenue and `INR 0` rider/packaging cost (stress-tested in Scenario D).

---

## 2. Period × Window P&L (Scenario A — Primary, 8 Weeks Each)

| Period | Window | Placed | Delivered | Gross GMV (Del) | Net Revenue | Rider + Pkg | CM1 (Pre-Fixed) | Fixed Night Cost | CM2 (Total) | CM1 / Del Ord | CM2 / Del Ord |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pre-Launch | Day (`06–24`) | 146,979 | 143,255 | 82,627,400.76 | 19,625,504.72 | 5,989,591.00 | +13,635,913.72 | 0.00 | **+13,635,913.72** | +95.19 | **+95.19** |
| Post-Launch | Day (`06–24`) | 148,067 | 144,383 | 83,063,651.18 | 19,736,432.55 | 6,036,951.00 | +13,699,481.55 | 0.00 | **+13,699,481.55** | +94.88 | **+94.88** |
| Post-Launch | **Night (`00–04`)** | **30,596** | **29,343** | **13,940,154.26** | **3,253,201.95** | **1,907,295.00** | **+1,345,906.95** | **2,060,800.00** | **-714,893.05** | **+45.87** | **-24.36** |

> **Key Insight:** Night delivery is **variable-cost positive (`CM1 = +INR 45.87`/order)**, **but loses money overall (`CM2 = -INR 714,893.05`, or `-INR 24.36`/order)** because fixed night store costs (`INR 20.61L`) exceed CM1 (`INR 13.46L`)!

---

## 3. Sensitivity Scenarios (Post-Launch Night, 8 Weeks)

| Scenario | Night CM2 Total (INR) | CM2 / Del Order (INR) |
|---|---:|---:|
| **A. Primary** (Literal cost sheet, 22% refund adj, cancelled=0) | **-714,893.05** | **-24.36** |
| **B. Full refund write-off** (100% spoiled perishables) | **-1,010,511.71** | **-34.44** |
| **C. Naive** (ignoring all `-R` refunds — wrong!) | **-631,513.43** | **-21.52** |
| **D. Primary + cancelled orders incur rider & pkg cost** | **-796,338.05** | **-27.14** |

Night delivery loses money under **every** scenario!

---

## 4. City, Store, Hour & Fee-Arm Breakdown

- **All 4 cities lose money under the 50/50 free-delivery blend**, **all 16 night-enabled stores lose money**, **all 4 night hours (`0–3`) lose money (`-₹24.17` to `-₹25.10`/order)**, and **all 8 post-launch weeks lose money (`-₹83.6k` to `-₹95.5k`/week)**.
- **Loss concentration:** Gurugram (`-₹280,221.90`, `39.2%`) + Hyderabad (`-₹276,700.42`, `38.7%`) account for **`77.9%`** of total night losses!
  - Bengaluru: `44.96` del/store-night vs break-even `49.49` (`-₹47,252.86`, `-₹4.69`/ord). Best store: `SBEN01` (`-₹6,752.97`, `-₹2.61`/ord).
  - Mumbai: `40.06` del/store-night vs break-even `51.02` (`-₹110,717.87`, `-₹12.34`/ord).
  - Gurugram: `23.39` vs `51.28` (`-₹280,221.90`, `-₹53.49`/ord).
  - Hyderabad: `22.59` vs `48.81` (`-₹276,700.42`, `-₹54.67`/ord).
- **Break-even by delivery fee:**
  - Combined actual blend: `32.75` vs **`50.14`** del/store-night (`CM1 = ₹45.87`).
  - **Control (`₹25` fee):** `CM1 = ₹59.13` -> break-even **`38.90`** del/store-night!
  - **Free Delivery (`₹0` fee):** `CM1 = ₹34.43` -> break-even **`66.80`** del/store-night!
- **Extrapolating Control (`₹25` fee) to 100% of customers (Scenario A):**
  - **Bengaluru:** `42.64` del/store-night → **`+INR 46,640.40`** (turns **profitable**!)
  - **Mumbai:** `36.70` del/store-night → **`-INR 30,530.25`** (near break-even)
  - **Hyderabad:** `21.47` del/store-night → **`-INR 221,347.21`** (still deeply unprofitable)
  - **Gurugram:** `21.10` del/store-night → **`-INR 240,784.30`** (still deeply unprofitable)
