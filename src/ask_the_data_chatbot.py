"""
Bonus 3 — Zippto Night Owl: Ask-the-Data Read-Only SQL Chatbot (Streamlit + DuckDB)
Safety guarantees:
  1. Queries ONLY privacy-safe pre-aggregated outputs/dashboard_data/ (NO customer_id, NO PII).
  2. Strict read-only SQL validator: allows single SELECT/WITH queries only; blocks all DDL/DML,
     ATTACH, COPY, EXPORT, PRAGMA, comments, and multi-statement semicolons; enforces LIMIT cap.
  3. Zero API keys required — maps natural-language questions to transparent, verified SQL templates
     and always displays the exact SQL query and exact returned table (never fabricates answers!).
"""

import re
from pathlib import Path
import duckdb
import streamlit as st

NAVY = "#1B2A4A"
PURPLE = "#6C3FC5"
DATA_DIR = Path(__file__).resolve().parent.parent / "outputs" / "dashboard_data"
CUBE_PATH = (DATA_DIR / "agg_orders_cube.parquet").as_posix()
SN_PATH = (DATA_DIR / "fact_store_nights.csv").as_posix()
AB_RES_PATH = (DATA_DIR / "ab_experiment_results.csv").as_posix()
AB_WK_PATH = (DATA_DIR / "ab_weekly_novelty.csv").as_posix()
UE_BE_PATH = (DATA_DIR / "ue_night_breakeven.csv").as_posix()
UE_SENS_PATH = (DATA_DIR / "ue_night_sensitivity.csv").as_posix()

BLOCKED_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE", "TRUNCATE",
    "ATTACH", "DETACH", "COPY", "EXPORT", "IMPORT", "PRAGMA", "VACUUM", "LOAD", "INSTALL",
    "CALL", "SET", "GRANT", "REVOKE", "READ_TEXT", "WRITE_CSV",
]


def validate_readonly_sql(sql: str) -> tuple[bool, str]:
    """Validate that a SQL string is a single safe read-only SELECT/WITH query."""
    cleaned = sql.strip()
    if not cleaned:
        return False, "Query is empty."
    # Block SQL comments to avoid obfuscation
    if "--" in cleaned or "/*" in cleaned or "*/" in cleaned:
        return False, "SQL comments are disallowed for safety."
    # Allow at most one trailing semicolon
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    if ";" in cleaned:
        return False, "Multiple SQL statements (semicolons) are blocked."
    first_word = cleaned.split()[0].upper()
    if first_word not in {"SELECT", "WITH"}:
        return False, f"Only SELECT/WITH read-only queries are allowed (got {first_word})."
    upper = cleaned.upper()
    for kw in BLOCKED_KEYWORDS:
        if re.search(rf"\b{kw}\b", upper):
            return False, f"Blocked unsafe keyword: {kw}"
    # Prevent reading arbitrary files outside our registered views
    for fn_kw in ["READ_CSV", "READ_PARQUET", "READ_JSON", "GLOB("]:
        if fn_kw in upper:
            return False, f"Direct file-reader calls ({fn_kw}) are blocked; query the registered views only."
    return True, cleaned


def build_connection() -> duckdb.DuckDBPyConnection:
    """Create an in-memory DuckDB connection exposing ONLY privacy-safe views."""
    con = duckdb.connect(database=":memory:")
    con.execute(f"CREATE VIEW orders_cube AS SELECT * FROM read_parquet('{CUBE_PATH}')")
    con.execute(f"CREATE VIEW store_nights AS SELECT * FROM read_csv_auto('{SN_PATH}')")
    con.execute(f"CREATE VIEW ab_results AS SELECT * FROM read_csv_auto('{AB_RES_PATH}')")
    con.execute(f"CREATE VIEW ab_weekly_novelty AS SELECT * FROM read_csv_auto('{AB_WK_PATH}')")
    con.execute(f"CREATE VIEW night_breakeven AS SELECT * FROM read_csv_auto('{UE_BE_PATH}')")
    con.execute(f"CREATE VIEW night_sensitivity AS SELECT * FROM read_csv_auto('{UE_SENS_PATH}')")
    return con


SQL_TEMPLATES = [
    (
        ["night", "profit", "losing", "loss", "make money", "cm2", "day vs night"],
        "Post-Launch Day vs Night Profitability (Scenario A)",
        """SELECT time_window,
       SUM(placed_orders) AS placed_orders,
       SUM(delivered_orders) AS delivered_orders,
       ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
       ROUND(SUM(rider_cost), 2) AS rider_cost_inr,
       ROUND(SUM(packaging_cost), 2) AS packaging_cost_inr,
       ROUND(SUM(cm1_before_fixed), 2) AS cm1_total_inr,
       ROUND(SUM(alloc_night_store_cost), 2) AS fixed_night_cost_inr,
       ROUND(SUM(cm2_after_fixed), 2) AS cm2_total_inr,
       ROUND(SUM(cm2_after_fixed) / SUM(delivered_orders), 2) AS cm2_per_del_ord
FROM orders_cube
WHERE is_post_launch = true
GROUP BY time_window
ORDER BY time_window""",
    ),
    (
        ["city", "cities", "bengaluru", "mumbai", "gurugram", "hyderabad"],
        "Post-Launch Night Profitability by City",
        """SELECT city,
       SUM(delivered_orders) AS delivered_orders,
       ROUND(SUM(delivered_orders) / 224.0, 2) AS avg_del_per_store_night,
       ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
       ROUND(SUM(cm1_before_fixed) / SUM(delivered_orders), 2) AS cm1_per_del_ord,
       ROUND(SUM(alloc_night_store_cost), 2) AS fixed_night_cost_inr,
       ROUND(SUM(cm2_after_fixed), 2) AS cm2_total_inr,
       ROUND(SUM(cm2_after_fixed) / SUM(delivered_orders), 2) AS cm2_per_del_ord
FROM orders_cube
WHERE is_post_launch = true AND is_night = true
GROUP BY city
ORDER BY cm2_total_inr DESC""",
    ),
    (
        ["store", "best store", "worst store", "dark store"],
        "Night Profitability by Night-Enabled Store (16 Stores)",
        """SELECT store_id, city,
       SUM(delivered_orders) AS delivered_orders,
       ROUND(SUM(delivered_orders) / 56.0, 2) AS del_per_night,
       ROUND(SUM(cm1_before_fixed) / SUM(delivered_orders), 2) AS cm1_per_del_ord,
       ROUND(SUM(cm2_after_fixed), 2) AS cm2_total_inr
FROM orders_cube
WHERE is_post_launch = true AND is_night = true
GROUP BY store_id, city
ORDER BY cm2_total_inr DESC""",
    ),
    (
        ["hour", "hourly", "time of day", "peak"],
        "Post-Launch Profitability & Demand by Hour (IST)",
        """SELECT hour_ist, hour_band,
       SUM(delivered_orders) AS delivered_orders,
       ROUND(SUM(cm1_before_fixed) / SUM(delivered_orders), 2) AS cm1_per_del_ord,
       ROUND(SUM(cm2_after_fixed) / SUM(delivered_orders), 2) AS cm2_per_del_ord,
       ROUND(SUM(cm2_after_fixed), 2) AS cm2_total_inr
FROM orders_cube
WHERE is_post_launch = true
GROUP BY hour_ist, hour_band
ORDER BY hour_ist""",
    ),
    (
        ["break even", "break-even", "breakeven"],
        "Break-Even Delivered Orders per Store-Night",
        """SELECT * FROM night_breakeven""",
    ),
    (
        ["sensitivity", "scenario", "refund write-off", "spoilage", "cancel"],
        "Sensitivity Scenarios (Refund & Cancellation Rules)",
        """SELECT * FROM night_sensitivity""",
    ),
    (
        ["novelty", "week by week", "decay", "w1", "w8"],
        "A/B Experiment Weekly Novelty Decay (Post W1-W8)",
        """SELECT post_week,
       ROUND(ctrl_ord_per_cust, 4) AS ctrl_ord_per_cust,
       ROUND(trt_ord_per_cust, 4) AS trt_ord_per_cust,
       ROUND(rel_ord_uplift_pct, 2) AS rel_uplift_pct,
       ROUND(p_ord, 4) AS p_value,
       ROUND(cm1_diff_per_cust, 2) AS cm1_diff_per_cust_inr
FROM ab_weekly_novelty
ORDER BY week_num""",
    ),
    (
        ["experiment", "a/b", "ab test", "free delivery", "treatment", "control", "p-value", "significance", "uplift"],
        "A/B Experiment ITT & Clustered Results Summary",
        """SELECT metric,
       ROUND(control, 4) AS control,
       ROUND(free_delivery, 4) AS free_delivery,
       ROUND(abs_uplift, 4) AS abs_uplift,
       ROUND(rel_uplift_pct, 2) AS rel_uplift_pct,
       ROUND(ci95_low, 4) AS ci95_low,
       ROUND(ci95_high, 4) AS ci95_high,
       ROUND(p_value, 4) AS p_value,
       ROUND(p_fdr_bh, 4) AS p_fdr_bh
FROM ab_results""",
    ),
    (
        ["zero-order", "zero order", "store night", "store-night"],
        "Store-Night Calendar Check (896 Store-Nights)",
        """SELECT COUNT(*) AS total_store_nights,
       SUM(CASE WHEN is_zero_order_night THEN 1 ELSE 0 END) AS zero_order_nights,
       MIN(night_orders) AS min_orders,
       ROUND(AVG(night_orders), 2) AS avg_orders,
       MAX(night_orders) AS max_orders,
       ROUND(SUM(night_store_fixed_cost), 2) AS total_fixed_cost_inr
FROM store_nights""",
    ),
    (
        ["week", "weekly", "trend"],
        "16-Week Order Volume Trend (Day vs Night)",
        """SELECT week_num_overall, week_label, time_window,
       SUM(placed_orders) AS placed_orders,
       ROUND(SUM(gross_gmv_all), 2) AS gross_gmv_inr
FROM orders_cube
GROUP BY week_num_overall, week_label, time_window
ORDER BY week_num_overall, time_window""",
    ),
    (
        ["sla", "on-time", "on time", "delivery time", "late"],
        "On-Time Delivery % & Avg Duration (Day vs Night by City)",
        """SELECT city, time_window,
       SUM(delivered_orders) AS delivered_orders,
       ROUND(SUM(on_time_orders) * 100.0 / SUM(delivered_orders), 2) AS on_time_pct,
       ROUND(SUM(delivered_minutes_sum) / SUM(delivered_orders), 2) AS avg_delivered_minutes
FROM orders_cube
WHERE is_post_launch = true
GROUP BY city, time_window
ORDER BY city, time_window""",
    ),
]


def match_question_to_sql(question: str):
    q = question.lower().strip()
    best_score, best_item = 0, None
    for keywords, title, sql in SQL_TEMPLATES:
        score = sum(1 for kw in keywords if kw in q)
        if score > best_score:
            best_score, best_item = score, (title, sql)
    return best_item if best_score > 0 else None


def run_app():
    st.set_page_config(page_title="Zippto Ask-the-Data Chatbot", page_icon="💬", layout="wide")
    st.markdown(
        f"<div style='background:{NAVY};padding:16px 22px;border-radius:10px;color:#FFF;margin-bottom:14px;'>"
        "<h2 style='margin:0;color:#FFF;'>Zippto Night Owl — Ask-the-Data (Read-Only SQL)</h2>"
        "<p style='margin:4px 0 0 0;color:#CBD5E1;'>Ask questions in plain English or run validated read-only SQL over privacy-safe aggregated views (no customer IDs, no destructive queries).</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    con = build_connection()
    with st.sidebar:
        st.markdown(f"<h3 style='color:{PURPLE};'>Registered Read-Only Views</h3>", unsafe_allow_html=True)
        st.code("orders_cube\nstore_nights\nab_results\nab_weekly_novelty\nnight_breakeven\nnight_sensitivity")
        st.caption("Try asking:")
        for ex in [
            "Is night delivery making or losing money?",
            "Show night profitability by city",
            "Which store performed best at night?",
            "What is the break-even order volume?",
            "Show weekly novelty decay in the A/B test",
            "Check zero-order store-nights",
        ]:
            st.markdown(f"- {ex}")

    tab1, tab2 = st.tabs(["Ask in Plain English", "Advanced: Read-Only SQL Editor"])
    with tab1:
        q = st.text_input("Ask a question about Zippto Night Owl:", placeholder="e.g., Show night profitability by city")
        if st.button("Run Question", type="primary") and q:
            hit = match_question_to_sql(q)
            if hit is None:
                st.warning("I could not confidently map that question to a verified SQL template (and I never fabricate answers!). Try mentioning *profit, city, store, hour, break-even, sensitivity, novelty, experiment, store-night, weekly,* or *SLA* — or write a SELECT query in Tab 2.")
            else:
                title, sql = hit
                ok, safe_sql = validate_readonly_sql(sql)
                if ok:
                    st.subheader(title)
                    st.code(safe_sql, language="sql")
                    res = con.execute(f"SELECT * FROM ({safe_sql}) LIMIT 200").df()
                    st.dataframe(res, use_container_width=True, hide_index=True)
                else:
                    st.error(safe_sql)

    with tab2:
        raw_sql = st.text_area("Write a single read-only SELECT/WITH query:", value="SELECT city, SUM(placed_orders) AS orders FROM orders_cube GROUP BY city ORDER BY orders DESC", height=120)
        if st.button("Execute Read-Only SQL"):
            ok, msg = validate_readonly_sql(raw_sql)
            if not ok:
                st.error(f"Query blocked: {msg}")
            else:
                try:
                    res = con.execute(f"SELECT * FROM ({msg}) LIMIT 200").df()
                    st.dataframe(res, use_container_width=True, hide_index=True)
                except Exception as exc:
                    st.error(f"SQL execution error: {exc}")


if __name__ == "__main__":
    run_app()
