# Power BI Desktop Build Guide — Zippto Night Owl (M5 — 12 Marks)

**Theme File:** `powerbi/theme_zippto_night_owl.json` (import via **View → Themes → Browse for themes**)  
**DAX Library:** `powerbi/dax_measures.dax`  
**Data Source Folder:** `data/processed/`

---

## 1. Canvas & Visual Design System

- **Canvas Size (all 3 pages):** **Width = `1280` px**, **Height = `720` px** (`Format page → Canvas settings → Custom`)
- **Canvas Background:** `#F5F6FA` (0% transparency)
- **Header Banner (top bar):** `#1B2A4A` (Deep Navy), text `#FFFFFF`
- **Card / Visual Background:** `#FFFFFF`, Border `#E2E8F0` (`1` px, corner radius `8` px), Padding `10` px
- **Color Palette (Purple / Navy / White theme):**
  - Primary Dark (Daytime / Control / Headings): **`#1B2A4A`** (Deep Navy)
  - Primary Accent (Night Owl / Treatment / Highlights): **`#6C3FC5`** (Royal Purple)
  - Secondary Accent: **`#A78BFA`** (Soft Lavender)
  - Neutral / Secondary Text: **`#64748B`** (Slate)
  - Profitable / Good: **`#0F766E`** (Teal)
  - Loss / Alert / Launch Line: **`#DC2626`** (Coral Red)
- **Typography (`Segoe UI`):**
  - Page Title: `20` pt Bold (`#FFFFFF`)
  - Subtitle: `9.5` pt Regular (`#CBD5E1`)
  - KPI Card Value: `20` pt Bold (`#1B2A4A`, or conditional `#0F766E` / `#DC2626`)
  - KPI Card Label: `9` pt Semibold (`#64748B`)
  - Chart Title: `12` pt Semibold (`#1B2A4A`)
  - Axis / Data Labels: `9` pt Regular (`#475569`)
  - Slicer Header: `10` pt Semibold (`#1B2A4A`)

---

## 2. Step-by-Step Import & Power Query Transformations

1. Open **Power BI Desktop** (Microsoft Store edition).
2. Click **Get Data → Text/CSV** and import these files from `data/processed/`:
   - `fact_orders_economics.csv`
   - `fact_store_nights.csv`
   - `dim_date.csv`
   - `dim_hour.csv`
   - `dim_store.csv`
   - `dim_customer.csv`
3. Also import from `outputs/tables/` (pre-computed statistical outputs for Page 3):
   - `ab_experiment_results.csv`
   - `ab_weekly_novelty.csv`
   - `ab_city_heterogeneity.csv`
   - `ab_balance_checks.csv`
   - `ue_night_sensitivity.csv`
   - `ue_night_breakeven.csv`
4. Click **Transform Data** (Power Query Editor) and verify column data types:
   - `fact_orders_economics`: `order_date_ist`, `created_at_ist`, `refund_created_at_ist` → **Date / DateTime**; `hour_ist`, `week_num_overall`, `post_week_num`, `promised_minutes` → **Whole Number**; `gmv`, `discount`, `delivery_fee`, `refund_gmv`, `net_revenue`, `rider_cost`, `packaging_cost`, `cm1_before_fixed`, `alloc_night_store_cost`, `cm2_after_fixed` → **Decimal Number**; `is_night`, `is_post_launch`, `is_delivered`, `is_cancelled`, `has_refund` → **True/False**.
   - `dim_date`: `date`, `week_start` → **Date**. Sort `week_label` by `week_num_overall` (Table View → **Sort by column**).
   - `dim_hour`: Sort `hour_band` by `hour_band_sort`.
   - `fact_store_nights`: `order_date_ist` → **Date**; `night_store_fixed_cost` → **Decimal Number**.
5. Click **Close & Apply**.
6. Create an empty table named `_Measures` (**Home → Enter data → Name: `_Measures` → Load**). Right-click `_Measures → New measure` and paste every measure from `powerbi/dax_measures.dax` (delete the empty default `Column1` afterward).

---

## 3. Star Schema Data Model (Model View)

Create **single-direction (`1:*`) active relationships**:

| From (One Side — `1`) | To (Many Side — `*`) | Cross-Filter Direction |
|---|---|---|
| `dim_date[date]` | `fact_orders_economics[order_date_ist]` | Single (`dim_date → fact`) |
| `dim_date[date]` | `fact_store_nights[order_date_ist]` | Single (`dim_date → fact_sn`) |
| `dim_hour[hour_ist]` | `fact_orders_economics[hour_ist]` | Single |
| `dim_store[store_id]` | `fact_orders_economics[store_id]` | Single |
| `dim_store[store_id]` | `fact_store_nights[store_id]` | Single |
| `dim_customer[customer_id]` | `fact_orders_economics[customer_id]` | Single |

*(Keep `ab_*` and `ue_*` summary tables standalone — do NOT relate them to `fact_orders_economics`!)*

### Mandatory Drill-Down Hierarchies
1. **City → Store Hierarchy:** In `dim_store`, right-click `city` → **Create hierarchy** (`Geo Hierarchy`), then add `store_id`.
2. **Week → Date → Hour:** On time charts, place `dim_date[week_label]`, `dim_date[date]`, and `dim_hour[hour_ist]` in the X-axis field well (enables Power BI's native **Drill Down / Expand All** arrows!), OR use a custom Tooltip/Drill-Through from Week/Date to Hour!

---

## 4. Exact Pixel Layout (`1280 × 720` px) — All 3 Pages

### Shared Header & Slicer Bar (Identical on ALL 3 Pages — Sync Slicers!)
*(Go to **View → Sync slicers** and sync all 4 slicers across Pages 1, 2, and 3!)*

| Element | Visual Type | X | Y | W | H | Style / Field |
|---|---|---:|---:|---:|---:|---|
| Top Header Banner | Rectangle / Text | 0 | 0 | 1280 | 64 | Fill `#1B2A4A`; Title left (`X=20, Y=10`, 20pt Bold `#FFFFFF`); Subtitle (`X=20, Y=38`, 9.5pt `#CBD5E1`) |
| Slicer 1: City | Dropdown Slicer | 20 | 74 | 210 | 52 | `dim_store[city]` (Header: `City`) |
| Slicer 2: Hour Band | Dropdown Slicer | 244 | 74 | 250 | 52 | `dim_hour[hour_band]` (Header: `Hour Band`) |
| Slicer 3: Week | Dropdown Slicer | 508 | 74 | 240 | 52 | `dim_date[week_label]` (Header: `Week`) |
| Slicer 4: Experiment Group | Dropdown Slicer | 762 | 74 | 250 | 52 | `dim_customer[experiment_group]` (Header: `Experiment Group`) |
| Context Pill / Reset Note | Text / Button | 1026 | 74 | 234 | 52 | Clear All Slicers button (Action: Clear all slicers), `#EDE9FE` fill, `#6C3FC5` text |

---

### Page 1 — Executive Overview

| Visual | Chart Type | X | Y | W | H | Fields / Measures |
|---|---|---:|---:|---:|---:|---|
| KPI 1: Total Orders | Card | 20 | 138 | 196 | 88 | `[Total Orders]` (`#,##0`) |
| KPI 2: Gross GMV | Card | 228 | 138 | 196 | 88 | `[Gross GMV (Placed)]` (`₹#,##0,,"Cr"` or `₹#,##0.0,"L"`) |
| KPI 3: AOV | Card | 436 | 138 | 196 | 88 | `[AOV (Gross GMV / Placed Order)]` (`₹#,##0.00`) |
| KPI 4: CM2 / Order | Card | 644 | 138 | 196 | 88 | `[CM2 per Delivered Order]` (conditional color `[Profitability Color HEX]`) |
| KPI 5: Repeat Rate | Card | 852 | 138 | 196 | 88 | `[Repeat Rate %]` (`0.0%`) |
| KPI 6: On-Time % | Card | 1060 | 138 | 200 | 88 | `[On-Time Delivery %]` (`0.0%`) |
| Weekly Orders (Day vs Night) | Stacked Column | 20 | 240 | 740 | 230 | X: `dim_date[week_label]` → `date` (drill-down!), Y: `[Total Orders]`, Legend: `dim_hour[time_window]` (`#1B2A4A` Day, `#6C3FC5` Night) |
| City → Store Performance | Clustered Bar | 776 | 240 | 484 | 230 | Y: `Geo Hierarchy` (`city → store_id` **drill-down!**), X: `[Total Orders]`, Tooltips: `[CM2 per Delivered Order]`, `[On-Time Delivery %]` |
| Hour-Band Volume & Margin | Line & Clustered Column | 20 | 484 | 740 | 220 | X: `dim_hour[hour_band]` → `hour_ist`, Column: `[Total Orders]` (`#6C3FC5`), Line: `[CM2 per Delivered Order]` (`#1B2A4A`) |
| Operational Summary Table | Matrix / Table | 776 | 484 | 484 | 220 | Rows: `Geo Hierarchy`, Values: `[Delivered Orders]`, `[Cancellation Rate %]`, `[Refund Rate (% of Delivered)]`, `[Avg Delivered Minutes]`, `[On-Time Delivery %]` |

---

### Page 2 — Night Delivery Profitability
*(Set Page-level or visual note: default slicer `Hour Band = 00-04 Night` and/or filter `dim_date[is_post_launch] = TRUE` when inspecting Night Owl!)*

| Visual | Chart Type | X | Y | W | H | Fields / Measures |
|---|---|---:|---:|---:|---:|---|
| KPI 1: Night Orders | Card | 20 | 138 | 196 | 88 | `[Night Orders]` |
| KPI 2: Night Net Revenue | Card | 228 | 138 | 196 | 88 | `[Night Net Revenue]` |
| KPI 3: Night Rider Cost | Card | 436 | 138 | 196 | 88 | `[Night Rider Cost]` |
| KPI 4: Packaging Cost | Card | 644 | 138 | 196 | 88 | `[Night Packaging Cost]` |
| KPI 5: Fixed Store Cost | Card | 852 | 138 | 196 | 88 | `[Night Fixed Store Cost]` |
| KPI 6: Night CM2 Total | Card | 1060 | 138 | 200 | 88 | `[Night CM2 Total]` (conditional `#DC2626` / `#0F766E`) |
| Revenue-to-Margin Waterfall | Waterfall Chart | 20 | 240 | 640 | 230 | Helper table (`Waterfall Step`, `Amount INR`: Merch Margin Gross `+29.97L`, Refund 22% `-0.83L`, Del Fee `+3.40L`, Rider `-17.02L`, Packaging `-2.05L`, Fixed Store `-20.61L` → Total **`-7.15L`**!) |
| City → Store Night Profitability | Clustered Bar | 676 | 240 | 584 | 230 | Y: `Geo Hierarchy` (`city → store_id`), X: `[Night CM2 Total]`, Color conditional (`[Profitability Color HEX]`), Tooltip: `[Night CM2 / Del Order]` |
| Hourly Night / All-Day CM2 | Clustered Column | 20 | 484 | 640 | 220 | X: `dim_hour[hour_ist]`, Y: `[CM2 per Delivered Order]`, Add horizontal Y-axis constant line at `0` (`#DC2626` dashed) |
| Break-Even vs Actual (Orders/SN) | Clustered Bar | 676 | 484 | 584 | 220 | Source: `ue_night_breakeven` OR `dim_store[city]` with `[Avg Night Del Orders / Store-Night]` (`#6C3FC5`) vs `[Break-Even Del Orders / Store-Night]` (`#DC2626`) |

---

### Page 3 — Experiment Analysis (A/B Test — ITT, `N = 42,000`)

| Visual | Chart Type | X | Y | W | H | Fields / Measures |
|---|---|---:|---:|---:|---:|---|
| KPI 1: Conversion Uplift | Card | 20 | 138 | 240 | 88 | `+0.30 pp (p = 0.448, NS)` (`ab_experiment_results`) |
| KPI 2: Frequency Uplift | Card | 272 | 138 | 240 | 88 | `+15.22% (p < 0.0001)` (`ab_experiment_results`) |
| KPI 3: AOV Difference | Card | 524 | 138 | 240 | 88 | `+₹1.44 (p = 0.580, NS)` (`ab_experiment_results`) |
| KPI 4: Night CM1 / Cust Diff | Card | 776 | 138 | 240 | 88 | **`-₹12.73 (-33.1%, p < 0.0001)`** (`#DC2626`) |
| KPI 5: Novelty Decay Slope | Card | 1028 | 138 | 232 | 88 | **`-4.10 pp/wk (p = 0.0019)`** (`#DC2626`) |
| Treatment vs Control Comparison | Clustered Column | 20 | 240 | 560 | 230 | Compare `[Control Night Orders / Cust]` vs `[Treatment Night Orders / Cust]` (or CM1/cust — use Bookmarks/Buttons to toggle!) |
| Weekly Novelty Effect (W1–W8) | Line & Clustered Column | 596 | 240 | 664 | 230 | Source: `ab_weekly_novelty` — X: `post_week`, Lines: `ctrl_ord_per_cust` (`#1B2A4A`), `trt_ord_per_cust` (`#6C3FC5`); add second line or tooltip `rel_ord_uplift_pct` & `p_ord` |
| Statistical Results + 95% CIs | Table + Data Bars | 20 | 484 | 760 | 220 | Source: `ab_experiment_results` — `metric`, `control`, `free_delivery`, `abs_uplift`, `rel_uplift_pct`, `ci95_low`, `ci95_high`, `p_value`, `p_fdr_bh`, `effect_size` |
| City Treatment Effect (CM1 Diff) | Bar Chart | 796 | 484 | 464 | 220 | Source: `ab_city_heterogeneity` — Y: `city`, X: `cm1_diff` (all 4 negative `#DC2626`!) |

---

## 5. Drill-Through & Custom Tooltips

- **Custom Tooltip Page:** Create a hidden page `Tooltip_Store` (`Canvas size → Tooltip: 320 × 240 px`) showing Store ID, City, `Night Orders`, `Avg Orders / Night`, `CM1 / Del Order`, `CM2 Total`, `On-Time %`, `Refund Rate %`. Assign it under **Visual → Format → General → Tooltips → Page: `Tooltip_Store`**.
- **Drill-Through Page:** Optional hidden page `Store Detail` with `dim_store[store_id]` in the **Drill-through** field well so right-clicking any store bar opens that store's full hourly P&L.

---

## 6. Reconciliation Check Table (Must Match Power BI!)

| Filter Context | Placed Orders | Delivered | Gross GMV (INR) | AOV | Net Revenue | Night Fixed Cost | CM2 Total (INR) | CM2 / Del | On-Time % | Repeat Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **All 16 Weeks (no filters)** | `325,642` | `316,981` | `184,475,817.77` | `566.50` | `42,615,139.23` | `2,060,800.00` | `+26,620,502.23` | `+83.98` | `67.82%` | `93.51%` |
| **Post-Launch All (8 weeks)** | `178,663` | `173,726` | `99,690,852.91` | `557.98` | `22,989,634.50` | `2,060,800.00` | `+12,984,588.50` | `+74.74` | `68.90%` | `84.89%` |
| **Post-Launch Night (00–04)** | `30,596` | `29,343` | `14,536,069.40` | `475.10` | `3,253,201.95` | `2,060,800.00` | **`-714,893.05`** | **`-24.36`** | `80.31%` | `86.92%` |
| **Post-Launch Night — Control** | `14,145` | `13,589` | `6,709,319.30` | `474.32` | `1,686,803.29` | `955,309.47` | `-151,791.18` | `-11.17` | — | — |
| **Post-Launch Night — Free Del** | `16,451` | `15,754` | `7,826,750.10` | `475.76` | `1,566,398.66` | `1,105,490.53` | `-563,101.87` | `-35.74` | — | — |

---

## 7. Publishing a Public Live Dashboard Link

- **Option A — Power BI Service (`Publish to web`):**
  1. Sign in to Power BI Desktop using a **work or school Microsoft 365 account** *(personal Gmail/Outlook accounts cannot publish publicly to Power BI Service)*.
  2. Click **Home → Publish → My Workspace**.
  3. Open `https://app.powerbi.com`, open the report → **File → Embed report → Publish to web (public)**. (Only do this if your organization/competition permits public publishing — verify no PII appears in visuals!)
- **Option B — Free Public Streamlit Dashboard (Recommended Fallback — Already Built!):**
  - We built **`src/streamlit_dashboard.py`** using privacy-safe pre-aggregated data in **`outputs/dashboard_data/`** (`agg_orders_cube.parquet` — **ZERO `customer_id` rows!**).
  - Run locally anytime: `.venv\Scripts\streamlit.exe run src/streamlit_dashboard.py`
  - Deploy free in ~2 minutes via **Streamlit Community Cloud** (`https://share.streamlit.io`) once your GitHub repo is pushed in Phase 14!
