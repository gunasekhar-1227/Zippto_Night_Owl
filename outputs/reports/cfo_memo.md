# EXECUTIVE MEMO — Zippto Night Owl (`00:00–04:00 IST`)

**TO:** Chief Financial Officer (CFO), Zippto  
**FROM:** Data Analytics Team  
**DATE:** December 22, 2026  
**SUBJECT:** Decision Recommendation — Night Delivery Profitability & Free-Delivery Experiment *(One-Page Brief)*

---

## Executive Decision

**SELECTIVELY OPERATE & RE-PRICE — DO NOT expand free night delivery, and DO NOT run night delivery uniformly across all four cities.**

1. **Immediately end the `₹0` free-delivery waiver** on night orders (`00:00–04:00 IST`) and standardize the night delivery fee at **`₹25`**.
2. **Pause midnight–4 AM operations in Gurugram and Hyderabad** (all 8 stores there).
3. **Retain night operations in Bengaluru (4 stores) at the `₹25` fee** — and place **Mumbai (4 stores)** on a **4-week break-even trial** contingent on reducing refunds and increasing store density/AOV. *(First verify true perishable refund write-off accounting; see Risk #1 below.)*

---

## Three Strong Pieces of Quantitative Evidence

1. **Night delivery loses `₹7.15L` in 8 weeks under the current blended setup — and `77.9%` of losses come from just 2 cities.**
   - Across `29,343` delivered night orders (`16` night-enabled stores × `56` nights = `896` store-nights), night delivery earns **`+₹45.87` CM1/order** before fixed costs (`₹13.46L` total), but **`₹20.61L` in fixed night store costs** (`₹2,300/store-night`) pushes net contribution (**CM2**) to **`−₹7,14,893` (`−₹24.36`/delivered order)** — an illustrative annualized run-rate loss of **`~₹46.5L/year`** (`8-week loss × 6.5`) if unchanged.
   - **Loss concentration:** Gurugram (`−₹2.80L`, `23.4` del/store-night) + Hyderabad (`−₹2.77L`, `22.6` del/store-night) account for **`77.9%`** of losses. Bengaluru (`−₹47.3k`, `45.0`/store-night) and Mumbai (`−₹1.11L`, `40.1`/store-night) are ~2× denser and close to break-even.
   - *Under a strict 100% perishable refund write-off (Scenario B), 8-week night loss deepens to **`−₹10.11L` (`−₹34.44`/order)**.*

2. **Free night delivery (`₹0` fee) destroyed unit profit without building lasting customer habits (`N = 42,000` randomized trial, SRM `p = 0.34`).**
   - Night conversion barely moved (`21.33%` → `21.64%`, **`+0.30 pp`, `p = 0.448`**, *not* statistically significant).
   - **Night CM1 per assigned customer plunged `−33.1%` (`₹38.44` → `₹25.71`, `−₹12.73`/cust, 95% CI `[−₹14.35, −₹11.12]`, `p < 0.0001`)**, negative in **all 4 cities**.
   - **Severe novelty effect:** The initial **`+35.8%`** order uplift in Week 1 (`p < 0.0001`) decayed steadily (**`−4.10 pp/week`, `R² = 0.823`, `p = 0.0019`**) to **`+0.98%` in Week 8 (`p = 0.796` — indistinguishable from zero)**, while the CM1 loss per customer worsened **`2.6×`** (`−₹0.84` → `−₹2.15`/cust).

3. **Pricing at `₹25` slashes break-even volume by `42%` — flipping Bengaluru profitable under Scenario A.**
   - Raising the fee from `₹0` to `₹25` lifts CM1/delivered order from `₹34.43` to **`₹59.13`**, cutting required break-even volume per store-night from **`66.8` to `38.9` delivered orders**.
   - Extrapolating the **Control arm (`100% ₹25` fee)** to full city scale (Scenario A):
     - **Bengaluru:** `42.6` del/store-night → **`+₹46,640` / 8 weeks** *(profitable!)*
     - **Mumbai:** `36.7` del/store-night → **`−₹30,530` / 8 weeks** *(~2.3 orders/store-night short of break-even)*
     - **Hyderabad / Gurugram:** `21.5` / `21.1` del/store-night → **`−₹2.21L` / `−₹2.41L`** *(structurally unviable)*

---

## Key Business Risks

1. **Perishable Refund Write-Off Risk (CRITICAL):** Night refund rate is **`2.72%` of GMV** (`4.62%` of delivered orders) vs **`1.81%` of GMV** (`2.99%` of orders) daytime, and cancellation rate is **`4.10%`** (vs `2.49%` day). If refunded night groceries cannot be resold (`100%` write-off, Scenario B), **even Bengaluru at `₹25` fee flips negative (`−₹55,433` / 8 weeks)** and Mumbai drops to **`−₹1,17,197`**.
2. **8-Week Observation Horizon:** While W1–W8 decay strongly refutes free-delivery habit formation, longer-term brand equity or seasonal peaks (holidays/exams) are unobserved.
3. **Rider Supply & Service Quality:** Night average delivery takes **`12.5` min** (vs `9.1` min day; p90 `17` min). Pausing 8 low-volume stores may reduce night rider pool familiarity if relaunched later.
4. **Local Customer Backlash:** Removing night service in Gurugram/Hyderabad affects ~`10,726` orders/8 wks (`35%` of night volume); communicate clearly via in-app notice and daytime `SAVE15` incentives.

---

## Recommended 30 / 60 / 90-Day Action Plan & Monitoring KPIs

- **Days 1–7 (Immediate):** End `₹0` free night delivery across all cities; standardize night fee at **`₹25`**; audit Finance COGS to determine true night refund recovery rate (Scenario A vs B!).
- **Days 8–30:** Pause night hours at all **8 Gurugram & Hyderabad stores** (eliminates `₹4.62L` / 8 wks of projected loss at `₹25` fee); run root-cause ops fix on night cancellations (`4.1%`) & refunds (`4.6%`).
- **Days 31–60:** Keep **Bengaluru (4 stores)** active at `₹25`; trial **Mumbai (4 stores)** with **₹299 minimum basket** or **consolidated 2-hub fulfillment** (halving fixed store cost from `₹9.2k` to `₹4.6k`/city/night — requires operational distance check!).
- **Weekly Monitoring KPIs (Stop/Scale Gates):** Night **CM2 / delivered order** (`target ≥ ₹0`), **delivered orders / store-night** (`≥ 39` at `₹25` fee), **night refund rate** (`target ≤ 1.8% of GMV / ≤ 3.0% of orders`, matching day), **night cancellation rate** (`target ≤ 2.5%`), **night AOV** (`target ≥ ₹525`), and **p90 delivery time** (`≤ 15 min`).
