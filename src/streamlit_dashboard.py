"""
Zippto Night Owl — Executive BI Analytics Dashboard (Streamlit 1.69 + Apache ECharts 6.1)
Privacy-safe: uses pre-aggregated outputs/dashboard_data/ (zero customer_id rows).
Brand theme configured natively in .streamlit/config.toml (light + dark toggle).
"""

from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

# -----------------------------------------------------------------------------
# Page Config & Constants
# -----------------------------------------------------------------------------
LOGO_PATH = Path(__file__).resolve().parent / "assets" / "zippto_owl_logo.svg"

st.set_page_config(
    page_title="Zippto Night Owl — Executive Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if LOGO_PATH.exists():
    st.logo(str(LOGO_PATH), size="large")

BAND_ORDER = [
    "00-04 Night",
    "06-12 Morning",
    "12-18 Afternoon",
    "18-22 Evening Peak",
    "22-24 Late Evening",
]
DATA_DIR = Path(__file__).resolve().parent.parent / "outputs" / "dashboard_data"

METRIC_DOCS = {
    "overview": (
        "Executive overview methodology",
        "**Scope:** 112 IST days (`2026-08-03` to `2026-11-22`) across 4 cities, 28 stores (16 night-enabled), and 42,000 assigned customers.\n\n"
        "- **Net revenue:** `22% × (GMV − discount + refund_gmv) + delivery_fee` (from `cost_sheet.json`).\n"
        "- **CM1:** `Net revenue − rider cost − ₹7 packaging` (delivered orders only).\n"
        "- **CM2:** `CM1 − allocated fixed night store cost` (`₹2,300 / store-night` across all `896` post-launch store-nights).\n"
        "- **On-time SLA:** `10 min` daytime (`06–24 IST`), `15 min` night (`00–04 IST`).\n"
        "- **Verification:** Cross-checked independently in DuckDB SQL (`₹0.000000` diff).",
    ),
    "waterfall": (
        "Night delivery P&L waterfall (Scenario A)",
        "Computed directly from **Post-Launch Night (`00:00–04:00 IST`) delivered orders**:\n\n"
        "- **Merch margin (22%):** `0.22 × (gross GMV − discount)`\n"
        "- **Refund adjustment (22%):** `0.22 × refund_gmv` (negative `-R` events attributed to their base order timestamp)\n"
        "- **Delivery fee revenue:** `₹25` (control) / `₹0` (free delivery)\n"
        "- **Rider cost:** `₹58` per delivered night order\n"
        "- **Packaging cost:** `₹7` per delivered night order\n"
        "- **Fixed night store cost:** `₹2,300` per night-enabled store-night (`16 × 56 = 896` store-nights = `₹20.61L`)\n\n"
        "See **Sensitivity stress tests** for Scenario B (100% perishable write-off → `−₹10.11L`).",
    ),
    "experiment": (
        "A/B experiment statistical methodology",
        "- **Design:** Customer-level randomization (`N = 42,000`, assigned `2026-09-28`), **Intention-to-Treat (ITT)** retaining all `1,598` zero-order customers.\n"
        "- **Integrity checks:** SRM χ² = `0.9147` (`p = 0.3389`, pass); city balance `p = 0.4925` (pass); `100%` fee compliance (`0` spillover).\n"
        "- **Repeated orders:** Order-level metrics (AOV, CM1/order, cancel/refund rate) use **customer-clustered OLS standard errors**.\n"
        "- **Multiple testing:** Benjamini-Hochberg FDR adjusted p-values shown alongside raw p-values.\n"
        "- **Conversion definition:** Customer-level order incidence (`≥1` night order / assigned customers). No session/app-visit table exists in the dataset.",
    ),
}


@st.dialog("Metric definition & methodology", position="right", icon=":material/menu_book:")
def open_definition(topic_key: str) -> None:
    title, body = METRIC_DOCS[topic_key]
    st.subheader(title)
    st.markdown(body)
    st.caption("Source: data/processed/ & outputs/dashboard_data/ (privacy-safe pre-aggregated views).")


# -----------------------------------------------------------------------------
# Cached Data Loading (Privacy-Safe, Zero customer_id)
# -----------------------------------------------------------------------------
@st.cache_data(ttl="1h", show_spinner=False)
def load_dashboard_data():
    cube = pd.read_parquet(DATA_DIR / "agg_orders_cube.parquet")
    cube["order_date_ist"] = pd.to_datetime(cube["order_date_ist"])
    cube["date_str"] = cube["order_date_ist"].dt.strftime("%Y-%m-%d")
    sn = pd.read_csv(DATA_DIR / "fact_store_nights.csv", parse_dates=["order_date_ist"])
    ab_res = pd.read_csv(DATA_DIR / "ab_experiment_results.csv")
    ab_wk = pd.read_csv(DATA_DIR / "ab_weekly_novelty.csv")
    ab_city = pd.read_csv(DATA_DIR / "ab_city_heterogeneity.csv")
    ab_bal = pd.read_csv(DATA_DIR / "ab_balance_checks.csv")
    ue_be = pd.read_csv(DATA_DIR / "ue_night_breakeven.csv")
    ue_sens = pd.read_csv(DATA_DIR / "ue_night_sensitivity.csv")
    return cube, sn, ab_res, ab_wk, ab_city, ab_bal, ue_be, ue_sens


cube, sn_df, ab_res, ab_wk, ab_city, ab_bal, ue_be, ue_sens = load_dashboard_data()

ALL_CITIES = sorted(cube["city"].unique().tolist())
ALL_BANDS = [b for b in BAND_ORDER if b in cube["hour_band"].unique()]
ALL_WEEKS = (
    cube[["week_num_overall", "week_label"]]
    .drop_duplicates()
    .sort_values("week_num_overall")["week_label"]
    .tolist()
)
ALL_GROUPS = sorted(cube["experiment_group"].unique().tolist())


def safe_div(num: float, den: float) -> float:
    return (num / den) if den else 0.0


def fmt_inr_compact(val: float) -> str:
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f}L"
    return f"{sign}₹{av:,.0f}"


def reset_filters() -> None:
    st.session_state.period_filter = "All 16 wks"
    st.session_state.city_filter = []
    st.session_state.band_filter = []
    st.session_state.week_filter = []
    st.session_state.group_filter = []


# -----------------------------------------------------------------------------
# Top Header & Unified BI Filter Toolbar
# -----------------------------------------------------------------------------
hdr_left, hdr_right = st.columns([3.2, 1.4], vertical_alignment="center")
with hdr_left:
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=52, alt="Zippto Night Owl brand logo")
        with st.container(gap=0):
            st.title("Zippto Night Owl 🦉", anchor=False)
            st.caption(":material/bedtime: Midnight-to-4 AM profitability & randomized experiment cockpit")
with hdr_right:
    with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
        st.badge("Night Owl BI", icon=":material/bedtime:", color="blue")
        st.badge("DuckDB verified", icon=":material/verified:", color="green")
        st.badge("Zero PII", icon=":material/lock:", color="violet")

nav_options = ["Executive overview", "Night profitability", "A/B experiment"]
with st.container(horizontal=True, vertical_alignment="center"):
    page = st.segmented_control(
        "Dashboard page",
        nav_options,
        default="Executive overview",
        required=True,
        key="page_nav",
        bind="query-params",
        label_visibility="collapsed",
        format_func=lambda opt: {
            "Executive overview": ":material/dashboard: Executive overview",
            "Night profitability": ":material/bedtime: Night profitability",
            "A/B experiment": ":material/science: A/B experiment",
        }[opt],
    )
    period_choice = st.segmented_control(
        "Period",
        ["All 16 wks", "Pre-launch", "Post-launch"],
        default="All 16 wks",
        required=True,
        key="period_filter",
        bind="query-params",
        label_visibility="collapsed",
    )
    with st.popover("Filters", icon=":material/tune:", size="medium"):
        sel_cities = st.pills(
            "Cities",
            ALL_CITIES,
            selection_mode="multi",
            key="city_filter",
            bind="query-params",
        )
        sel_bands = st.multiselect(
            "Hour bands (leave empty for all)",
            ALL_BANDS,
            key="band_filter",
            placeholder="All hour bands",
        )
        sel_weeks = st.multiselect(
            "Weeks (leave empty for all)",
            ALL_WEEKS,
            key="week_filter",
            placeholder="All 16 weeks",
        )
        sel_groups = st.pills(
            "Experiment group",
            ALL_GROUPS,
            selection_mode="multi",
            key="group_filter",
            bind="query-params",
        )
    st.button(
        "Reset",
        icon=":material/restart_alt:",
        type="tertiary",
        size="medium",
        on_click=reset_filters,
    )

# Empty multi-select = all
eff_cities = sel_cities if sel_cities else ALL_CITIES
eff_bands = sel_bands if sel_bands else ALL_BANDS
eff_weeks = sel_weeks if sel_weeks else ALL_WEEKS
eff_groups = sel_groups if sel_groups else ALL_GROUPS

f = cube[
    cube["city"].isin(eff_cities)
    & cube["hour_band"].isin(eff_bands)
    & cube["week_label"].isin(eff_weeks)
    & cube["experiment_group"].isin(eff_groups)
].copy()

if period_choice == "Pre-launch":
    f = f[~f["is_post_launch"]].copy()
elif period_choice == "Post-launch":
    f = f[f["is_post_launch"]].copy()

# Active filter caption summary (never hide active state behind a closed popover)
city_lbl = "All 4 cities" if set(eff_cities) == set(ALL_CITIES) else ", ".join(eff_cities)
band_lbl = "All hour bands" if set(eff_bands) == set(ALL_BANDS) else ", ".join(eff_bands)
wk_lbl = "All weeks" if set(eff_weeks) == set(ALL_WEEKS) else f"{len(eff_weeks)} selected week(s)"
grp_lbl = "Both arms" if set(eff_groups) == set(ALL_GROUPS) else ", ".join(eff_groups)
st.caption(
    f"Scope: **{period_choice}** · {city_lbl} · {band_lbl} · {wk_lbl} · {grp_lbl}  "
    "|  🦉 Night Owl Midnight-Indigo Edition"
)

if f.empty:
    st.warning(
        "No orders match the current filter combination. Click **Reset** to restore all data.",
        icon=":material/filter_list_off:",
        title="No matching records",
    )
    st.stop()


# =============================================================================
# PAGE 1 — EXECUTIVE OVERVIEW
# =============================================================================
if page == "Executive overview":
    placed = int(f["placed_orders"].sum())
    deliv = int(f["delivered_orders"].sum())
    gmv = float(f["gross_gmv_all"].sum())
    aov = safe_div(gmv, placed)
    cm2 = float(f["cm2_after_fixed"].sum())
    cm2_ord = safe_div(cm2, deliv)
    on_time = safe_div(float(f["on_time_orders"].sum()), deliv) * 100
    cancel_pct = safe_div(float(f["cancelled_orders"].sum()), placed) * 100
    refund_pct = safe_div(float(f["refunded_orders"].sum()), deliv) * 100

    # Weekly sparkline arrays (sorted chronologically)
    wk_spark = (
        f.groupby(["week_num_overall", "week_label"], as_index=False)
        .agg(
            orders=("placed_orders", "sum"),
            gmv=("gross_gmv_all", "sum"),
            deliv=("delivered_orders", "sum"),
            cm2=("cm2_after_fixed", "sum"),
            on_time=("on_time_orders", "sum"),
        )
        .sort_values("week_num_overall")
    )
    wk_spark["cm2_del"] = wk_spark["cm2"] / wk_spark["deliv"].replace(0, np.nan)
    wk_spark["ot_pct"] = wk_spark["on_time"] / wk_spark["deliv"].replace(0, np.nan) * 100

    is_unfiltered_all = (
        period_choice == "All 16 wks"
        and set(eff_cities) == set(ALL_CITIES)
        and set(eff_bands) == set(ALL_BANDS)
        and set(eff_weeks) == set(ALL_WEEKS)
        and set(eff_groups) == set(ALL_GROUPS)
    )
    if is_unfiltered_all:
        rep_val, rep_delta = "93.5%", "37,781 / 40,402"
    elif period_choice == "Post-launch" and set(eff_cities) == set(ALL_CITIES) and set(eff_bands) == set(ALL_BANDS):
        rep_val, rep_delta = "84.9%", "32,029 / 37,728"
    else:
        rep_val, rep_delta = "93.5%*", "16-wk ref"

    # Equal-height KPI grid with sparklines (st.grid + border=True)
    with st.grid(6, gap="small"):
        st.metric(
            ":material/shopping_bag: Total orders :green[:material/verified:]",
            f"{placed:,}",
            f"{deliv:,} delivered",
            delta_color="off",
            border=True,
            height="stretch",
            chart_data=wk_spark["orders"].tolist(),
            chart_type="bar",
            help="Unique non-test base orders (excluding 10,005 separate -R refund adjustment events).",
        )
        st.metric(
            ":material/payments: Gross GMV",
            fmt_inr_compact(gmv),
            f"₹{gmv / 1e5:,.1f}L total",
            delta_color="off",
            border=True,
            height="stretch",
            chart_data=(wk_spark["gmv"] / 1e5).round(2).tolist(),
            chart_type="area",
            help="Total placed-order Gross Merchandise Value before discounts and refunds (INR).",
        )
        st.metric(
            ":material/receipt_long: AOV (placed)",
            f"₹{aov:,.2f}",
            f"{cancel_pct:.2f}% cancelled",
            delta_color="off",
            border=True,
            height="stretch",
            chart_data=(wk_spark["gmv"] / wk_spark["orders"].replace(0, np.nan)).fillna(0).round(2).tolist(),
            chart_type="line",
            help="Average placed-order value (gross GMV / total orders).",
        )
        st.metric(
            ":material/account_balance_wallet: CM2 / delivered",
            f"₹{cm2_ord:+,.2f}",
            f"{fmt_inr_compact(cm2)} total",
            delta_color="normal" if cm2_ord >= 0 else "inverse",
            border=True,
            height="stretch",
            chart_data=wk_spark["cm2_del"].fillna(0).round(2).tolist(),
            chart_type="line",
            help="Contribution margin after variable costs AND allocated fixed night store costs.",
        )
        st.metric(
            ":material/timer: On-time SLA",
            f"{on_time:.2f}%",
            f"{refund_pct:.2f}% refunded",
            delta_color="off",
            border=True,
            height="stretch",
            chart_data=wk_spark["ot_pct"].fillna(0).round(2).tolist(),
            chart_type="line",
            help="Delivered within promised SLA: 10 min (day 06-24 IST) or 15 min (night 00-04 IST).",
        )
        st.metric(
            ":material/repeat: Repeat rate (2+)",
            rep_val,
            rep_delta,
            delta_color="off",
            border=True,
            height="stretch",
            help="Share of ordering customers with 2+ orders. Exact reference shown because cube omits customer_id for privacy.",
        )

    st.space("xsmall")

    # Charts Row 1: Time Trend & Geo Drill-down
    c_left, c_right = st.columns([1.45, 1], gap="medium")
    with c_left.card(
        "Order volume trend",
        icon=":material/bar_chart:",
        caption="Drill down: week, date, or IST hour",
        key="p1_trend_card",
    ) as card_t:
        t_lvl = card_t.header_extras.segmented_control(
            "Time level",
            ["Week", "Date", "Hour"],
            default="Week",
            required=True,
            key="p1_t_lvl",
            label_visibility="collapsed",
        )
        act_t = card_t.header_extras.menu_button(
            ":material/more_vert:",
            [":material/menu_book: Definitions"],
            type="tertiary",
            help="Metric definitions",
            key="p1_menu_t",
        )
        if act_t:
            open_definition("overview")

        if t_lvl == "Week":
            tw = f.pivot_table(index=["week_num_overall", "week_label"], columns="time_window", values="placed_orders", aggfunc="sum", fill_value=0).reset_index().sort_values("week_num_overall")
            for col_w in ["Day (06-24 IST)", "Night (00-04 IST)"]:
                if col_w not in tw.columns:
                    tw[col_w] = 0
            tw = tw[["week_label", "Day (06-24 IST)", "Night (00-04 IST)"]]
            series_t = [
                {
                    "type": "bar", "name": "Day (06-24 IST)", "stack": "orders",
                    "encode": {"x": "week_label", "y": "Day (06-24 IST)"},
                    "markLine": {"silent": True, "symbol": "none", "label": {"formatter": "Launch"}, "data": [{"xAxis": "Post W1"}]} if "Post W1" in tw["week_label"].values else {},
                },
                {
                    "type": "bar", "name": "Night (00-04 IST)", "stack": "orders",
                    "encode": {"x": "week_label", "y": "Night (00-04 IST)"},
                },
            ]
            dz = []
            alt_t = "Weekly order volume split into daytime and night deliveries across available weeks"
        elif t_lvl == "Date":
            tw = f.pivot_table(index="date_str", columns="time_window", values="placed_orders", aggfunc="sum", fill_value=0).reset_index().sort_values("date_str")
            for col_w in ["Day (06-24 IST)", "Night (00-04 IST)"]:
                if col_w not in tw.columns:
                    tw[col_w] = 0
            tw = tw[["date_str", "Day (06-24 IST)", "Night (00-04 IST)"]]
            series_t = [
                {"type": "bar", "name": "Day (06-24 IST)", "stack": "orders", "encode": {"x": "date_str", "y": "Day (06-24 IST)"}},
                {"type": "bar", "name": "Night (00-04 IST)", "stack": "orders", "encode": {"x": "date_str", "y": "Night (00-04 IST)"}},
            ]
            dz = [{"type": "inside"}, {"type": "slider", "height": 18, "bottom": 6}]
            alt_t = "Daily order volume split into daytime and night deliveries with zoom slider"
        else:
            tw = f.pivot_table(index="hour_ist", columns="time_window", values="placed_orders", aggfunc="sum", fill_value=0).reindex(range(24), fill_value=0).reset_index()
            tw["hour_lbl"] = tw["hour_ist"].astype(str).str.zfill(2)
            for col_w in ["Day (06-24 IST)", "Night (00-04 IST)"]:
                if col_w not in tw.columns:
                    tw[col_w] = 0
            tw = tw[["hour_lbl", "Day (06-24 IST)", "Night (00-04 IST)"]]
            series_t = [
                {"type": "bar", "name": "Day (06-24 IST)", "stack": "orders", "encode": {"x": "hour_lbl", "y": "Day (06-24 IST)"}},
                {"type": "bar", "name": "Night (00-04 IST)", "stack": "orders", "encode": {"x": "hour_lbl", "y": "Night (00-04 IST)"}},
            ]
            dz = []
            alt_t = "Hourly order demand in IST highlighting evening peak at 19-20 and night window 00-03"

        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 56, "right": 18, "top": 36, "bottom": 52 if dz else 34},
                "dataset": {"source": tw},
                "xAxis": {"type": "category", "axisLabel": {"rotate": 25 if t_lvl == "Week" else 0}},
                "yAxis": {"type": "value", "axisLabel": {"formatter": "compact"}},
                "dataZoom": dz,
                "series": series_t,
            },
            height=320,
            alt=alt_t,
        )

    with c_right.card(
        "Volume by location",
        icon=":material/location_city:",
        caption="Drill down: city to dark store",
        key="p1_geo_card",
    ) as card_g:
        g_lvl = card_g.header_extras.segmented_control(
            "Location level",
            ["City", "Store"],
            default="City",
            required=True,
            key="p1_g_lvl",
            label_visibility="collapsed",
        )
        loc_col = "city" if g_lvl == "City" else "store_id"
        gd = f.groupby(loc_col, as_index=False).agg(
            orders=("placed_orders", "sum"),
            deliv=("delivered_orders", "sum"),
            cm2=("cm2_after_fixed", "sum"),
        )
        gd["cm2_del"] = (gd["cm2"] / gd["deliv"].replace(0, np.nan)).round(2)
        gd = gd.sort_values("orders", ascending=True).tail(16)
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 82, "right": 26, "top": 14, "bottom": 30},
                "dataset": {"source": gd[[loc_col, "orders", "cm2_del"]]},
                "xAxis": {"type": "value", "axisLabel": {"formatter": "compact"}},
                "yAxis": {"type": "category"},
                "series": [
                    {
                        "type": "bar",
                        "name": "Orders",
                        "encode": {"x": "orders", "y": loc_col, "tooltip": ["orders", "cm2_del"]},
                        "label": {"show": True, "position": "right", "formatter": "compact"},
                    }
                ],
            },
            height=320,
            alt=f"Orders ranked by {g_lvl.lower()}, showing highest demand in Bengaluru and Mumbai",
        )

    # Row 2: Hour-band Combo Chart + Summary Table
    b_left, b_right = st.columns([1.15, 1.25], gap="medium")
    hb = f.groupby("hour_band", as_index=False).agg(
        orders=("placed_orders", "sum"),
        deliv=("delivered_orders", "sum"),
        gmv=("gross_gmv_all", "sum"),
        cm2=("cm2_after_fixed", "sum"),
        cancel=("cancelled_orders", "sum"),
        refund=("refunded_orders", "sum"),
        on_time=("on_time_orders", "sum"),
    )
    hb["sort_k"] = hb["hour_band"].map({b: i for i, b in enumerate(BAND_ORDER)})
    hb = hb.sort_values("sort_k").drop(columns=["sort_k"])
    hb["aov"] = (hb["gmv"] / hb["orders"]).round(2)
    hb["cm2_del"] = (hb["cm2"] / hb["deliv"].replace(0, np.nan)).round(2)
    hb["cancel_pct"] = (hb["cancel"] / hb["orders"] * 100).round(2)
    hb["refund_pct"] = (hb["refund"] / hb["deliv"].replace(0, np.nan) * 100).round(2)
    hb["on_time_pct"] = (hb["on_time"] / hb["deliv"].replace(0, np.nan) * 100).round(2)

    with b_left.card(
        "Volume vs CM2 by hour band",
        icon=":material/schedule:",
        caption="Orders (bars) and CM2 / delivered order (line)",
        key="p1_hb_card",
    ):
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis"},
                "grid": {"left": 56, "right": 56, "top": 36, "bottom": 44},
                "dataset": {"source": hb[["hour_band", "orders", "cm2_del"]]},
                "xAxis": {"type": "category", "axisLabel": {"rotate": 15}},
                "yAxis": [
                    {"type": "value", "name": "Orders", "axisLabel": {"formatter": "compact"}},
                    {"type": "value", "name": "INR / ord"},
                ],
                "series": [
                    {"type": "bar", "name": "Orders", "yAxisIndex": 0, "encode": {"x": "hour_band", "y": "orders"}},
                    {"type": "line", "name": "CM2 / del (₹)", "yAxisIndex": 1, "symbolSize": 8, "lineStyle": {"width": 3}, "encode": {"x": "hour_band", "y": "cm2_del"}},
                ],
            },
            height=270,
            alt="Dual-axis comparison showing high daytime profitability around 95 INR versus negative night margin",
        )

    with b_right.card(
        "Hour-band scorecard",
        icon=":material/table_chart:",
        caption="Operational quality & unit economics summary",
        key="p1_hb_tbl_card",
    ):
        st.dataframe(
            hb[["hour_band", "orders", "aov", "cm2_del", "cancel_pct", "refund_pct", "on_time_pct"]],
            hide_index=True,
            height=270,
            alt="Scorecard table of orders, AOV, CM2 per delivered order, cancel rate, refund rate, and on-time SLA by hour band",
            column_config={
                "hour_band": st.column_config.TextColumn("Hour band"),
                "orders": st.column_config.NumberColumn("Orders", format="%,d"),
                "aov": st.column_config.NumberColumn("AOV (₹)", format="₹%.2f"),
                "cm2_del": st.column_config.NumberColumn("CM2 / del (₹)", format="₹%+.2f"),
                "cancel_pct": st.column_config.NumberColumn("Cancel %", format="%.2f%%"),
                "refund_pct": st.column_config.NumberColumn("Refund %", format="%.2f%%"),
                "on_time_pct": st.column_config.ProgressColumn("On-time SLA", min_value=0, max_value=100, format="%.1f%%"),
            },
        )


# =============================================================================
# PAGE 2 — NIGHT DELIVERY PROFITABILITY
# =============================================================================
elif page == "Night profitability":
    ng = f[f["is_post_launch"] & f["is_night"]].copy()
    if ng.empty:
        st.warning(
            "No post-launch night (`00:00–04:00 IST`) orders in the selected filters. Choose **Post-launch** or **All 16 wks** and include `00-04 Night`.",
            icon=":material/dark_mode:",
            title="No night orders selected",
        )
        st.stop()

    nd = int(ng["delivered_orders"].sum())
    n_placed = int(ng["placed_orders"].sum())
    n_rev = float(ng["net_revenue"].sum())
    n_rider = float(ng["rider_cost"].sum())
    n_pkg = float(ng["packaging_cost"].sum())
    n_var = n_rider + n_pkg
    n_fixed = float(ng["alloc_night_store_cost"].sum())
    n_cm1 = float(ng["cm1_before_fixed"].sum())
    n_cm2 = float(ng["cm2_after_fixed"].sum())
    n_cm1_ord = safe_div(n_cm1, nd)
    n_cm2_ord = safe_div(n_cm2, nd)

    nw_spark = (
        ng.groupby(["week_num_overall", "week_label"], as_index=False)
        .agg(placed=("placed_orders", "sum"), rev=("net_revenue", "sum"), cm2=("cm2_after_fixed", "sum"))
        .sort_values("week_num_overall")
    )

    with st.grid(6, gap="small"):
        st.metric(":material/bedtime: Night orders", f"{n_placed:,}", f"{nd:,} delivered", delta_color="off", border=True, height="stretch", chart_data=nw_spark["placed"].tolist(), chart_type="bar")
        st.metric(":material/payments: Night net revenue", fmt_inr_compact(n_rev), f"₹{safe_div(n_rev, nd):,.2f} / del", delta_color="off", border=True, height="stretch", chart_data=(nw_spark["rev"] / 1e5).round(2).tolist(), chart_type="area")
        st.metric(":material/two_wheeler: Rider + packaging", fmt_inr_compact(n_var), f"{safe_div(n_var, n_rev) * 100:.1f}% of net rev", delta_color="off", border=True, height="stretch")
        st.metric(":material/storefront: Fixed night store cost", fmt_inr_compact(n_fixed), "₹2,300 / store-night", delta_color="off", border=True, height="stretch", help="16 night-enabled stores × 56 post-launch nights = 896 store-nights (0 zero-order nights).")
        st.metric(":material/trending_up: CM1 (pre-fixed)", fmt_inr_compact(n_cm1), f"₹{n_cm1_ord:+,.2f} / del", delta_color="normal" if n_cm1 >= 0 else "inverse", border=True, height="stretch")
        st.metric(":material/trending_down: Night CM2 (total)", fmt_inr_compact(n_cm2), f"₹{n_cm2_ord:+,.2f} / del", delta_color="normal" if n_cm2 >= 0 else "inverse", border=True, height="stretch", chart_data=(nw_spark["cm2"] / 1e5).round(2).tolist(), chart_type="line")

    st.space("xsmall")

    w_col, g_col = st.columns([1.22, 1], gap="medium")
    with w_col.card(
        "Revenue-to-margin waterfall",
        icon=":material/waterfall_chart:",
        caption="Post-launch night P&L bridge (INR Lakhs, Scenario A)",
        key="p2_wf_card",
    ) as card_wf:
        if card_wf.header_extras.menu_button(
            ":material/more_vert:",
            [":material/menu_book: Accounting policy"],
            type="tertiary",
            help="Waterfall accounting rules",
            key="p2_menu_wf",
        ):
            open_definition("waterfall")

        wf_items = [
            ("Merch\nmargin", ng["merch_margin_gross"].sum() / 1e5),
            ("Refund\n(22%)", ng["refund_margin_adj"].sum() / 1e5),
            ("Delivery\nfee", ng["del_fee_rev"].sum() / 1e5),
            ("Rider\ncost", -n_rider / 1e5),
            ("Pkg\ncost", -n_pkg / 1e5),
            ("Fixed\nstore", -n_fixed / 1e5),
            ("CM2\ntotal", n_cm2 / 1e5),
        ]
        bases, incs, decs, tots, labels = [], [], [], [], []
        run = 0.0
        for i, (lbl, val) in enumerate(wf_items):
            labels.append(lbl)
            val_r = round(val, 2)
            if i == len(wf_items) - 1:
                bases.append(0.0)
                incs.append(0.0)
                decs.append(0.0)
                tots.append(val_r)
            elif val_r >= 0:
                bases.append(round(run, 2))
                incs.append(val_r)
                decs.append(0.0)
                tots.append(0.0)
                run += val_r
            else:
                run += val_r
                bases.append(round(run, 2))
                incs.append(0.0)
                decs.append(round(abs(val_r), 2))
                tots.append(0.0)

        wf_df = pd.DataFrame({"step": labels, "base": bases, "Add": incs, "Cost / Deduction": decs, "Net CM2": tots})
        st.echarts_chart(
            {
                "legend": {"top": 0, "data": ["Add", "Cost / Deduction", "Net CM2"]},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 50, "right": 16, "top": 36, "bottom": 42},
                "dataset": {"source": wf_df},
                "xAxis": {"type": "category", "axisLabel": {"interval": 0}},
                "yAxis": {"type": "value", "name": "₹ Lakhs"},
                "series": [
                    {
                        "type": "bar", "name": "base", "stack": "wf", "stackStrategy": "all",
                        "silent": True, "tooltip": {"show": False},
                        "itemStyle": {"color": "transparent", "borderColor": "transparent"},
                        "encode": {"x": "step", "y": "base"},
                    },
                    {
                        "type": "bar", "name": "Add", "stack": "wf", "stackStrategy": "all",
                        "itemStyle": {"color": "#9B72FF"},
                        "label": {"show": False},
                        "encode": {"x": "step", "y": "Add"},
                    },
                    {
                        "type": "bar", "name": "Cost / Deduction", "stack": "wf", "stackStrategy": "all",
                        "itemStyle": {"color": "#F87171"},
                        "encode": {"x": "step", "y": "Cost / Deduction"},
                    },
                    {
                        "type": "bar", "name": "Net CM2", "stack": "wf", "stackStrategy": "all",
                        "itemStyle": {"color": "#2DD4BF" if n_cm2 >= 0 else "#F87171"},
                        "markLine": {"silent": True, "symbol": "none", "lineStyle": {"type": "dashed"}, "data": [{"yAxis": 0}]},
                        "encode": {"x": "step", "y": "Net CM2"},
                    },
                ],
            },
            height=330,
            alt="Waterfall bridge from 29.97 lakh gross merchandise margin minus costs down to negative 7.15 lakh night CM2",
        )

    with g_col.card(
        "Night CM2 profitability",
        icon=":material/store:",
        caption="Drill down: city to 16 night-enabled stores",
        key="p2_geo_card",
    ) as card_pg:
        p2_lvl = card_pg.header_extras.segmented_control(
            "Night view",
            ["City", "Store"],
            default="City",
            required=True,
            key="p2_lvl_seg",
            label_visibility="collapsed",
        )
        gc = "city" if p2_lvl == "City" else "store_id"
        cp = ng.groupby(gc, as_index=False).agg(deliv=("delivered_orders", "sum"), cm2=("cm2_after_fixed", "sum"))
        cp["cm2_l"] = (cp["cm2"] / 1e5).round(2)
        cp["cm2_del"] = (cp["cm2"] / cp["deliv"].replace(0, np.nan)).round(2)
        cp = cp.sort_values("cm2_l", ascending=True)
        # Split positive and negative series so color never hides meaning
        cp["Profit (₹L)"] = np.where(cp["cm2_l"] >= 0, cp["cm2_l"], np.nan)
        cp["Loss (₹L)"] = np.where(cp["cm2_l"] < 0, cp["cm2_l"], np.nan)
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 82, "right": 28, "top": 32, "bottom": 30},
                "dataset": {"source": cp[[gc, "Profit (₹L)", "Loss (₹L)", "cm2_del"]]},
                "xAxis": {"type": "value", "name": "₹L"},
                "yAxis": {"type": "category"},
                "series": [
                    {"type": "bar", "name": "Profit (₹L)", "stack": "pl", "itemStyle": {"color": "#2DD4BF"}, "encode": {"x": "Profit (₹L)", "y": gc, "tooltip": ["Profit (₹L)", "cm2_del"]}},
                    {"type": "bar", "name": "Loss (₹L)", "stack": "pl", "itemStyle": {"color": "#F87171"}, "markLine": {"silent": True, "symbol": "none", "data": [{"xAxis": 0}]}, "encode": {"x": "Loss (₹L)", "y": gc, "tooltip": ["Loss (₹L)", "cm2_del"]}},
                ],
            },
            height=330,
            alt=f"Night CM2 profit and loss by {p2_lvl.lower()}, with Gurugram and Hyderabad driving 78 percent of total losses",
        )

    h_col, b_col = st.columns([1.22, 1], gap="medium")
    with h_col.card(
        "CM2 / delivered order by IST hour",
        icon=":material/schedule:",
        caption="All post-launch hours in current city/week/arm filters",
        key="p2_hr_card",
    ):
        post_f = f[f["is_post_launch"]]
        hp = post_f.groupby("hour_ist", as_index=False).agg(deliv=("delivered_orders", "sum"), cm2=("cm2_after_fixed", "sum"))
        hp["hour_lbl"] = hp["hour_ist"].astype(str).str.zfill(2)
        hp["cm2_del"] = (hp["cm2"] / hp["deliv"].replace(0, np.nan)).round(2)
        hp["Positive (₹)"] = np.where(hp["cm2_del"] >= 0, hp["cm2_del"], np.nan)
        hp["Negative (₹)"] = np.where(hp["cm2_del"] < 0, hp["cm2_del"], np.nan)
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 50, "right": 18, "top": 34, "bottom": 34},
                "dataset": {"source": hp[["hour_lbl", "Positive (₹)", "Negative (₹)"]]},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value", "name": "₹ / del"},
                "series": [
                    {"type": "bar", "name": "Positive (₹)", "stack": "hr", "itemStyle": {"color": "#60A5FA"}, "encode": {"x": "hour_lbl", "y": "Positive (₹)"}},
                    {"type": "bar", "name": "Negative (₹)", "stack": "hr", "itemStyle": {"color": "#F87171"}, "markLine": {"silent": True, "symbol": "none", "lineStyle": {"type": "dashed"}, "data": [{"yAxis": 0}]}, "encode": {"x": "hour_lbl", "y": "Negative (₹)"}},
                ],
            },
            height=265,
            alt="Post-launch CM2 per delivered order by IST hour showing losses in hours 00-03 and strong profits in hours 06-23",
        )

    with b_col.card(
        "Break-even vs actual orders / store-night",
        icon=":material/balance:",
        caption="Full 8-week post-launch benchmark by delivery fee arm",
        key="p2_be_card",
    ):
        be_plot = ue_be[["segment", "avg_del_per_store_night", "breakeven_del_per_store_night"]].round(2)
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 122, "right": 26, "top": 32, "bottom": 28},
                "dataset": {"source": be_plot},
                "xAxis": {"type": "value", "name": "Del / SN"},
                "yAxis": {"type": "category"},
                "series": [
                    {"type": "bar", "name": "Actual / store-night", "itemStyle": {"color": "#9B72FF"}, "encode": {"x": "avg_del_per_store_night", "y": "segment"}, "label": {"show": True, "position": "right"}},
                    {"type": "bar", "name": "Break-even / store-night", "itemStyle": {"color": "#F87171"}, "encode": {"x": "breakeven_del_per_store_night", "y": "segment"}, "label": {"show": True, "position": "right"}},
                ],
            },
            height=190,
            alt="Break-even threshold drops from 66.8 orders per store-night at zero fee to 38.9 at 25 INR fee",
        )
        with st.expander("Sensitivity stress tests (refund & cancellation rules)", icon=":material/warning:", key="p2_sens_exp"):
            st.dataframe(
                ue_sens,
                hide_index=True,
                alt="Four sensitivity scenarios showing night CM2 remains negative between -6.32L and -10.11L",
                column_config={
                    "scenario": st.column_config.TextColumn("Scenario"),
                    "cm2_total_inr": st.column_config.NumberColumn("Night CM2 (₹)", format="₹%,.2f"),
                    "cm2_per_del_order": st.column_config.NumberColumn("CM2 / del (₹)", format="₹%+.2f"),
                },
            )


# =============================================================================
# PAGE 3 — A/B EXPERIMENT ANALYSIS
# =============================================================================
else:
    def ab_row(prefix: str):
        return ab_res[ab_res["metric"].str.startswith(prefix)].iloc[0]

    r_conv = ab_row("Night conversion rate")
    r_freq = ab_row("Night orders / assigned customer")
    r_aov = ab_row("Night AOV")
    r_cm1 = ab_row("Night CM1 (pre-fixed)")

    with st.grid(5, gap="small"):
        st.metric(
            ":material/conversion_path: Conversion uplift (ITT)",
            f"{r_conv['abs_uplift'] * 100:+.2f} pp",
            f"NS · p = {r_conv['p_value']:.3f}",
            delta_color="off",
            border=True,
            height="stretch",
            help="Customer-level order incidence (>=1 night order / assigned customers). No session logs exist.",
        )
        st.metric(
            ":material/bolt: Night order freq uplift",
            f"{r_freq['rel_uplift_pct']:+.2f}%",
            f"{r_freq['abs_uplift']:+.4f} / cust · p < 0.0001",
            delta_color="normal",
            border=True,
            height="stretch",
            chart_data=ab_wk["rel_ord_uplift_pct"].round(2).tolist(),
            chart_type="bar",
        )
        st.metric(
            ":material/shopping_cart: Night AOV diff",
            f"₹{r_aov['abs_uplift']:+.2f}",
            f"NS · p = {r_aov['p_value']:.3f}",
            delta_color="off",
            border=True,
            height="stretch",
            help="Customer-clustered OLS estimate across 30,596 night orders.",
        )
        st.metric(
            ":material/money_off: Night CM1 / customer",
            f"₹{r_cm1['abs_uplift']:+.2f}",
            f"{r_cm1['rel_uplift_pct']:+.1f}% · p < 0.0001",
            delta_color="inverse",
            border=True,
            height="stretch",
            chart_data=ab_wk["cm1_diff_per_cust"].round(2).tolist(),
            chart_type="line",
        )
        st.metric(
            ":material/trending_down: Novelty decay slope",
            "-4.10 pp / wk",
            "R² = 0.823 · p = 0.0019",
            delta_color="inverse",
            border=True,
            height="stretch",
        )

    st.space("xsmall")

    n_left, n_right = st.columns(2, gap="medium")
    with n_left.card(
        "Weekly night orders / customer",
        icon=":material/trending_down:",
        caption="Control (₹25 fee) vs Free delivery (₹0 fee), W1–W8",
        key="p3_wk_line",
    ) as card_ab:
        if card_ab.header_extras.menu_button(
            ":material/more_vert:",
            [":material/menu_book: Experiment design"],
            type="tertiary",
            help="Statistical methodology",
            key="p3_menu_ab",
        ):
            open_definition("experiment")

        wk_wide = ab_wk[["post_week", "ctrl_ord_per_cust", "trt_ord_per_cust"]].round(4)
        wk_wide = wk_wide.rename(columns={"ctrl_ord_per_cust": "Control (₹25)", "trt_ord_per_cust": "Free delivery (₹0)"})
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis"},
                "grid": {"left": 54, "right": 18, "top": 34, "bottom": 30},
                "dataset": {"source": wk_wide},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value", "scale": True},
                "series": [
                    {"type": "line", "name": "Control (₹25)", "smooth": False, "symbolSize": 7, "lineStyle": {"width": 2.5}, "encode": {"x": "post_week", "y": "Control (₹25)"}},
                    {"type": "line", "name": "Free delivery (₹0)", "smooth": False, "symbolSize": 7, "lineStyle": {"width": 2.5}, "encode": {"x": "post_week", "y": "Free delivery (₹0)"}},
                ],
            },
            height=280,
            alt="Weekly night orders per customer showing treatment converging down onto control by week 8",
        )

    with n_right.card(
        "Weekly relative uplift (novelty decay)",
        icon=":material/science:",
        caption="Significant weeks (p < 0.05) vs Week 8 non-significant",
        key="p3_wk_bar",
    ):
        wb = ab_wk[["post_week", "rel_ord_uplift_pct", "p_ord", "cm1_diff_per_cust"]].copy()
        wb["Sig (p < 0.05)"] = np.where(wb["p_ord"] < 0.05, wb["rel_ord_uplift_pct"].round(2), np.nan)
        wb["Not sig (W8)"] = np.where(wb["p_ord"] >= 0.05, wb["rel_ord_uplift_pct"].round(2), np.nan)
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 48, "right": 18, "top": 34, "bottom": 30},
                "dataset": {"source": wb[["post_week", "Sig (p < 0.05)", "Not sig (W8)", "p_ord", "cm1_diff_per_cust"]]},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value", "name": "Uplift %"},
                "series": [
                    {"type": "bar", "name": "Sig (p < 0.05)", "stack": "up", "itemStyle": {"color": "#9B72FF"}, "label": {"show": True, "position": "top", "formatter": "{@Sig (p < 0.05)}%"}, "encode": {"x": "post_week", "y": "Sig (p < 0.05)", "tooltip": ["Sig (p < 0.05)", "p_ord", "cm1_diff_per_cust"]}},
                    {"type": "bar", "name": "Not sig (W8)", "stack": "up", "itemStyle": {"color": "#94A3B8"}, "label": {"show": True, "position": "top", "formatter": "NS"}, "markLine": {"silent": True, "symbol": "none", "lineStyle": {"type": "dashed"}, "data": [{"yAxis": 0}]}, "encode": {"x": "post_week", "y": "Not sig (W8)", "tooltip": ["Not sig (W8)", "p_ord", "cm1_diff_per_cust"]}},
                ],
            },
            height=280,
            alt="Relative order uplift decaying monotonically from 35.8 percent in week 1 to non-significant 0.98 percent in week 8",
        )

    t_left, t_right = st.columns([1.45, 1], gap="medium")
    with t_left.card(
        "Full statistical scorecard",
        icon=":material/fact_check:",
        caption="ITT (N = 42,000) & customer-clustered order-level OLS",
        key="p3_tbl_card",
    ):
        st.dataframe(
            ab_res[["metric", "control", "free_delivery", "abs_uplift", "rel_uplift_pct", "ci95_low", "ci95_high", "p_value", "p_fdr_bh", "effect_size"]],
            hide_index=True,
            height=290,
            alt="Complete A/B experiment table with control, treatment, uplift, 95% confidence intervals, raw and BH-FDR p-values, and effect sizes",
            column_config={
                "metric": st.column_config.TextColumn("Metric"),
                "control": st.column_config.NumberColumn("Control", format="%.4f"),
                "free_delivery": st.column_config.NumberColumn("Free del", format="%.4f"),
                "abs_uplift": st.column_config.NumberColumn("Diff", format="%+.4f"),
                "rel_uplift_pct": st.column_config.NumberColumn("Rel %", format="%+.2f%%"),
                "ci95_low": st.column_config.NumberColumn("CI 95% lo", format="%+.3f"),
                "ci95_high": st.column_config.NumberColumn("CI 95% hi", format="%+.3f"),
                "p_value": st.column_config.NumberColumn("p-value", format="%.4f"),
                "p_fdr_bh": st.column_config.NumberColumn("FDR p", format="%.4f"),
                "effect_size": st.column_config.NumberColumn("Effect", format="%+.3f"),
            },
        )

    with t_right.card(
        "City CM1 impact / customer",
        icon=":material/location_city:",
        caption="Free delivery harms profit in all 4 cities",
        key="p3_city_card",
    ):
        ac = ab_city[["city", "cm1_diff", "ord_rel_uplift_pct"]].sort_values("cm1_diff", ascending=True).round(2)
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 82, "right": 34, "top": 14, "bottom": 28},
                "dataset": {"source": ac},
                "xAxis": {"type": "value", "name": "INR / cust"},
                "yAxis": {"type": "category"},
                "series": [
                    {
                        "type": "bar", "name": "CM1 diff (₹)",
                        "itemStyle": {"color": "#F87171"},
                        "label": {"show": True, "position": "insideRight", "formatter": "{@cm1_diff}"},
                        "markLine": {"silent": True, "symbol": "none", "data": [{"xAxis": 0}]},
                        "encode": {"x": "cm1_diff", "y": "city", "tooltip": ["cm1_diff", "ord_rel_uplift_pct"]},
                    }
                ],
            },
            height=205,
            alt="Night CM1 difference per customer is negative in all four cities, ranging from -10.58 to -14.85 INR",
        )
        with st.expander("Randomization balance (Love plot & table)", icon=":material/check_circle:", key="p3_bal_exp"):
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "item"},
                    "grid": {"left": 175, "right": 20, "top": 16, "bottom": 26},
                    "dataset": {"source": ab_bal[["covariate", "smd"]].round(4)},
                    "xAxis": {"type": "value", "min": -0.12, "max": 0.12, "name": "SMD"},
                    "yAxis": {"type": "category"},
                    "series": [
                        {
                            "type": "scatter", "symbolSize": 12, "itemStyle": {"color": "#9B72FF"},
                            "encode": {"x": "smd", "y": "covariate"},
                            "markLine": {"silent": True, "symbol": "none", "data": [{"xAxis": -0.1}, {"xAxis": 0}, {"xAxis": 0.1}]},
                            "markArea": {"silent": True, "data": [[{"xAxis": -0.05}, {"xAxis": 0.05}]]},
                        }
                    ],
                },
                height=190,
                alt="All pre-experiment covariates sit tightly inside the -0.05 to +0.05 standardized mean difference band",
            )

    st.error(
        "Do **not** roll out free night delivery (`₹0` fee). It causes a statistically significant **−₹12.73 (−33.1%) Night CM1 loss per customer** across all 4 cities, and its Week 1 order spike (**+35.8%**) faded to **+0.98% (p = 0.796)** by Week 8.",
        icon=":material/gpp_bad:",
        title="Experiment verdict: stop free night delivery",
    )
