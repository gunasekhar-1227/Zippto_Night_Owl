
## Project Deliverables

| Deliverable | Link |
|---|---|
| Live Dashboard | [View Streamlit Dashboard](https://zippto-night-owly.streamlit.app/) |
| Final Analysis Report | [View PDF Report](https://github.com/gunasekhar-1227/Zippto_Night_Owl/blob/main/outputs/reports/Zippto_Night_Owl_Final_Report.pdf) |
| SQL Queries | [View SQL](./sql/) |
| Python Notebooks | [View Notebooks](./notebooks/) |
| AI Judgment Log | [View AI Judgment](./AI_JUDGMENT_LOG.md) |

# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

An end-to-end data analytics competition project settling the debate between Zippto's CFO and Growth team on midnight-to-4 AM grocery delivery and the randomized free-delivery experiment across four Indian cities (**Bengaluru, Mumbai, Gurugram, and Hyderabad**).

> **Project Status:** All analytical, SQL (M3 12/12), modeling, dashboard, bonus, report, PDF, and interview-prep phases (**Phases 1–13, 15**) are **complete and independently verified (`v1.1` data confirmed identical to `v1`)**.
> **2 final publishing actions remaining:**
> 1. **Phase 9 (M5 — 12 pts):** Deploy `src/streamlit_dashboard.py` publicly on Streamlit Community Cloud (and optionally assemble `.pbix` in Power BI Desktop).
> 2. **Phase 14 (GitHub):** Set `git config user.name`/`user.email`, commit, and push to a public GitHub repo (created after brief unlock).

---

## Executive Findings (Verified in Python & DuckDB SQL — `₹0.00` Diff)

- **Night delivery (`00:00–04:00 IST`) loses money today:** `+₹45.87` CM1/delivered order before fixed costs (`₹13.46L`), but `₹20.61L` in fixed night store costs (`896` store-nights × `₹2,300`) produces **`−₹7,14,893.05` CM2 (`−₹24.36`/order)** over 8 weeks (Scenario A). Worse under strict 100% perishable refund write-off (Scenario B): **`−₹10,10,511.71` (`−₹34.44`/order)**.
- **Loss concentration:** Gurugram (`−₹2.80L`) + Hyderabad (`−₹2.77L`) account for **`77.9%`** of total night losses.
- **Free delivery (`₹0` fee) destroyed profit & faded away:** No significant conversion lift (`+0.30 pp`, `p = 0.4478`), **−₹12.73 Night CM1/customer (`−33.1%`, `p < 0.0001`)**, and a classic **novelty effect** decaying from **`+35.76%` (W1)** to **`+0.98%` (W8, `p = 0.7960`)**, slope **`−4.101 pp/week` (`R² = 0.823`, `p = 0.0019`)**.
- **Recommendation:** End `₹0` free night delivery immediately; pause Gurugram & Hyderabad; keep Bengaluru at `₹25` (`+₹46,640/8 wks` Scenario A; verify refund recovery first — Scenario B flips Bengaluru to `−₹55,433`!); trial Mumbai (`−₹30,530/8 wks` Scenario A).

---

## Dataset & Links

- **Official Dataset URL (`v1.1`):** https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip
- **SHA-256 Checksum (`v1.1`):** `51695F151F550DBF3268389ACAC242C2FAE7973002977125C353B34DF342946E` *(all 7 data CSV/JSON files verified byte-for-byte identical to `v1`: `57DF4D32CC335AAA863A57275528AC7064254C6E3CB27083420D1763CEDC02F7`)*
- **Live Dashboard URL:** `[LIVE_DASHBOARD_URL — deploy src/streamlit_dashboard.py on Streamlit Community Cloud]`
- **GitHub Repository URL:** `[REPO_URL — add after creating public repo]`

*Note: Raw, cleaned, and processed customer-level datasets (`data/raw/`, `data/cleaned/`, `data/processed/`) and `.venv/` are excluded via `.gitignore`. Only privacy-safe pre-aggregated summaries live in `outputs/dashboard_data/`.*

---

## Key Deliverables Map

| Area | Files |
|---|---|
| **Notebooks (all executed)** | `notebooks/01_dataset_understanding.ipynb` through `07_bonus_analysis.ipynb` |
| **SQL** | `sql/12_business_questions.sql` (12/12 official M3 queries, DuckDB + pandas verified); `sql/supplemental_verification_queries.sql` (6 extra checks) |
| **Power BI & Live Apps** | `powerbi/POWER_BI_BUILD_GUIDE.md`, `powerbi/dax_measures.dax`, `powerbi/theme_zippto_night_owl.json`, `src/streamlit_dashboard.py`, `src/ask_the_data_chatbot.py` |
| **Final Report & PDF** | `outputs/reports/Zippto_Night_Owl_Final_Report.pdf`, `outputs/reports/final_report.html` |
| **Executive & Audit Reports** | `outputs/reports/m3_12_business_questions_answer_table.md`, `cfo_memo.md`, `data_dictionary_and_erd.md`, `data_quality_report.md`, `data_cleaning_decision_log.md`, `unit_economics_summary.md`, `ab_experiment_summary.md` |
| **AI Judgment Log** | `AI_JUDGMENT_LOG.md` (6 honest entries, 4 genuine bugs/errors caught & fixed) |
| **Charts (`15` PNGs)** | `outputs/figures/01_weekly_order_volume.png` through `15_bonus_night_demand_forecast.png` |

---

## Reproducible Setup (Windows PowerShell)

```powershell
# 1. Create Python 3.11 virtual environment & install pinned packages
& "C:\Users\gunas\AppData\Local\Programs\Python\Python311\python.exe" -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Download & extract zippto_night_owl_v1.1.zip into data/raw/ (never modify raw files)

# 3. Run the interactive 3-page dashboard locally
.venv\Scripts\streamlit.exe run src/streamlit_dashboard.py

# 4. Run Bonus 3: Ask-the-Data read-only SQL chatbot locally
.venv\Scripts\streamlit.exe run src/ask_the_data_chatbot.py
```

## Evaluation Rubric Tracker

- [x] M1 — Data Quality & Cleaning (12 marks)
- [x] M2 — Unit Economics (18 marks)
- [x] M3 — 12 Official Business Questions in SQL (20 marks) *(12/12 executed & pandas-verified)*
- [x] M4 — A/B Experiment Analysis (20 marks)
- [x] M5 — Power BI Blueprint + Streamlit Dashboard (12 marks) *(user to save `.pbix` / deploy live URL)*
- [x] M6 — CFO Memo (10 marks)
- [x] M7 — AI Judgment Log (8 marks)
- [x] Bonus 1 (Habit Analysis), Bonus 2 (4-Week Demand Forecast), Bonus 3 (Read-Only SQL Chatbot) (up to 30 marks)
