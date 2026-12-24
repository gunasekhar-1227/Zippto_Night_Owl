# A/B Experiment Analysis Summary — Zippto Night Owl (M4 — 20 Marks)

**Notebook:** `notebooks/06_ab_experiment_analysis.ipynb` (executed & DuckDB-verified)  
**Charts:** `11_ab_experiment_summary.png`, `12_ab_weekly_novelty_effect.png`, `13_ab_balance_smd.png`  
**Tables:** `outputs/tables/ab_*.csv`

---

## 1. Experiment Setup, Integrity & Randomization

- **Randomization unit:** Customer (`N = 42,000`, assigned `2026-09-28`), **Intention-to-Treat (ITT)** including all zero-order customers.
- **Arms:** `control` (`20,902`, `49.767%`, pays `INR 25` night fee) vs. `free_delivery` (`21,098`, `50.233%`, pays `INR 0` night fee).
- **SRM check (vs 50/50):** `chi2 = 0.9147`, **`p = 0.3389`** → **PASS** (no Sample Ratio Mismatch).
- **Compliance check:** `100%` clean (`control`: `14,145` night orders at `₹25`, `0` at `₹0`; `free_delivery`: `16,451` night orders at `₹0`, `0` at `₹25`).
- **City balance:** `chi2 = 2.4062`, `dof = 3`, **`p = 0.4925`** → **Balanced**.
- **Pre-launch covariate balance:**
  - Pre-launch orders/cust: `3.5009` vs `3.4982` (`SMD = -0.0009`, `p = 0.9289`) — balanced
  - Pre-launch GMV/cust: `2,022.82` vs `2,014.60` (`SMD = -0.0044`, `p = 0.6526`) — balanced
  - Pre-launch CM1/cust: `325.97` vs `323.37` (`SMD = -0.0083`, `p = 0.3934`) — balanced
  - Tenure at launch: `256.57` vs `253.62` days (`SMD = -0.0255`, `p = 0.0088`) — tiny statistically significant diff (large `N`), practically negligible (`|SMD| < 0.05`)
  - Pre-launch ordering rate: `86.21%` vs `87.23%` (`SMD = +0.0302`, `p = 0.0020`) — tiny statistically significant diff (large `N`), practically negligible (`|SMD| < 0.05`); accounted for via DiD check!

---

## 2. Core Experiment Results Table (ITT + Customer-Clustered Order-Level)

| Metric | Control (`₹25`) | Free Delivery (`₹0`) | Abs Diff | Rel Uplift | 95% CI | p-value | BH-FDR p | Effect Size |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| Night conversion (`>=1` night order) | `21.33%` | `21.64%` | `+0.30 pp` | `+1.43%` | `[-0.48, +1.09] pp` | `0.4478` | `0.5673` | `h = 0.0074` |
| **Night orders / customer** | `0.6767` | `0.7797` | **`+0.1030`** | **`+15.22%`** | `[+0.0723, +0.1337]` | `<0.0001` | `<0.0001` | `d = 0.0642` |
| Night GMV / customer (INR) | `320.99` | `370.97` | `+49.98` | `+15.57%` | `[+34.93, +65.03]` | `<0.0001` | `<0.0001` | `d = 0.0635` |
| **Night CM1 / customer (INR)** | **`38.44`** | **`25.71`** | **`-12.73`** | **`-33.13%`** | **`[-14.35, -11.12]`** | **`<0.0001`** | **`<0.0001`** | **`d = -0.1511`** |
| Night CM2 / customer (INR) | `-7.26` | `-26.69` | `-19.43` | *(worse loss)* | `[-20.81, -18.05]` | `<0.0001` | `<0.0001` | `d = -0.2691` |
| Night CM2 Scen B (100% refund) / cust | `-13.84` | `-34.18` | `-20.34` | *(worse loss)* | `[-22.23, -18.45]` | `<0.0001` | `<0.0001` | `d = -0.2056` |
| Post daytime orders / customer | `3.5113` | `3.5394` | `+0.0281` | `+0.80%` | `[-0.0318, +0.0879]` | `0.3575` | `0.4852` | `d = 0.0090` |
| Post TOTAL orders / customer | `4.1880` | `4.3191` | `+0.1311` | `+3.13%` | `[+0.0639, +0.1984]` | `0.0001` | `0.0003` | `d = 0.0373` |
| Post TOTAL CM1 / customer (INR) | `362.12` | `354.37` | `-7.75` | `-2.14%` | `[-13.93, -1.57]` | `0.0140` | `0.0241` | `d = -0.0240` |
| DiD: `(Post - Pre)` total orders / cust | `+0.6872` | `+0.8210` | `+0.1338` | `+19.47%` | `[+0.0748, +0.1929]` | `<0.0001` | `<0.0001` | `d = 0.0433` |
| DiD: `(Post - Pre)` total CM1 / cust | `+36.15` | `+31.00` | `-5.15` | `-14.25%` | `[-11.05, +0.74]` | `0.0866` | `0.1372` | `d = -0.0167` |
| Night AOV (clustered OLS, INR) | `474.32` | `475.76` | `+1.44` | `+0.30%` | `[-3.65, +6.53]` | `0.5801` | `0.6665` | `d = 0.0064` |
| **Night CM1 / del order (clustered)** | **`59.13`** | **`34.43`** | **`-24.70`** | **`-41.77%`** | **`[-25.86, -23.54]`** | **`<0.0001`** | **`<0.0001`** | **`d = -0.4893`** |
| Night cancel rate (clustered) | `3.93%` | `4.24%` | `+0.31 pp` | `+7.79%` | `[-0.13, +0.75] pp` | `0.1724` | `0.2520` | `0.0155` |
| Night refund rate / del (clustered) | `4.56%` | `4.68%` | `+0.13 pp` | `+2.84%` | `[-0.35, +0.61] pp` | `0.5964` | `0.6665` | `0.0062` |

*Non-parametric & official brief checks:* Mann-Whitney U on night orders/customer (`U = 222,608,984`, `p = 0.0178`) confirms the positive order-frequency difference is smaller in rank terms because `78.5%` of customers never placed a night order. **Official Q12 (delivered night orders only, `questions.md`):** Control `13,589 / 20,902 = 0.6501` vs Free Delivery `15,754 / 21,098 = 0.7467` (**`+0.0966` abs, `+14.85%` lift**; exact `14.854997%`). Refund rate by GMV (`Q9`): Night `2.72%` vs Day `1.81%` (the `4.62%` / `2.99%` figures above are order-count shares).

---

## 3. Smoking Gun: Weekly Novelty Effect (Post W1 → Post W8)

| Week | Control Ord/Cust | Free Delivery Ord/Cust | Relative Uplift | p-value | CM1 Diff / Cust (INR) |
|---|---:|---:|---:|---:|---:|
| Post W1 | `0.0832` | `0.1129` | **`+35.76%`** | `<0.0001` | **`-0.84`** |
| Post W2 | `0.0821` | `0.1046` | **`+27.34%`** | `<0.0001` | `-1.26` |
| Post W3 | `0.0887` | `0.0997` | `+12.44%` | `0.0014` | `-1.78` |
| Post W4 | `0.0826` | `0.0950` | `+15.09%` | `0.0002` | `-1.59` |
| Post W5 | `0.0831` | `0.0921` | `+10.94%` | `0.0058` | `-1.71` |
| Post W6 | `0.0850` | `0.0956` | `+12.51%` | `0.0015` | `-1.63` |
| Post W7 | `0.0850` | `0.0918` | `+7.94%` | `0.0443` | `-1.78` |
| **Post W8** | **`0.0871`** | **`0.0879`** | **`+0.98%`** | **`0.7960`** | **`-2.15`** |

**Linear trend of relative uplift:** **`-4.101 pp/week` (`R² = 0.823`, `p = 0.0019`)**.  
The initial `+35.8%` order surge decayed steadily and **vanished completely by Week 8 (`+0.98%`, `p = 0.7960`)**, while the profit loss per customer worsened **`2.6×`** from `-₹0.84` in W1 to **`-₹2.15`** in W8!

---

## 4. Threats to Validity & Evidence-Based Recommendation

- **Threats checked:** Minor pre-launch imbalance in tenure (`p = 0.0088`) and pre-order rate (`p = 0.0020`), both `|SMD| <= 0.03` (DiD confirms total CM1 diff `-₹5.15/cust`, `p = 0.0866`); zero-inflated skewed counts (verified with Mann-Whitney U); repeated orders (handled via customer-clustered SEs — note CM2 SE widened **20.8%** from `0.668` to `0.807`!); multiple testing (BH-FDR & Bonferroni reported); no session/impression data (conversion = customer incidence only); 8-week observation horizon (long-term LTV beyond 8 weeks is unobserved, though the W1–W8 decay argues *against* habit persistence!).
- **Experiment Recommendation:** **DO NOT roll out free night delivery (`₹0` fee).** It fails both statistically on profit (`-₹12.73` Night CM1/cust, `p < 0.0001`; **all 4 cities negative** `-₹10.58` to `-₹14.85`/cust) and dynamically on growth (the `+35.8%` W1 order lift evaporated to `+0.98%` by W8).
