-- =============================================================================
-- Zippto Night Owl — Supplemental Verification SQL Pack (DuckDB)
-- =============================================================================
-- IMPORTANT:
-- These 6 queries are SUPPLEMENTAL analytical verification queries built on
-- data/processed/fact_orders_economics.csv and data/cleaned/*.csv.
-- They DO NOT replace the official 12 competition business questions (M3),
-- because no business-questions file was included inside zippto_night_owl_v1.zip.
-- Once the user supplies the exact 12 questions, they will be added to
-- sql/12_business_questions.sql and validated independently.
-- =============================================================================

-- Q-S1: Raw vs Cleaned Reconciliation & Status Breakdown
SELECT
    status,
    COUNT(*) AS base_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv), 2) AS refund_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    ROUND(SUM(delivery_fee), 2) AS placed_delivery_fee
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
GROUP BY status
ORDER BY status;

-- Q-S2: Post-Launch Day vs Night P&L Summary (Scenario A)
SELECT
    time_window,
    COUNT(*) AS placed_orders,
    SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END) AS delivered_orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(rider_cost), 2) AS rider_cost,
    ROUND(SUM(packaging_cost), 2) AS packaging_cost,
    ROUND(SUM(cm1_before_fixed), 2) AS cm1_total,
    ROUND(SUM(alloc_night_store_cost), 2) AS fixed_night_store_cost,
    ROUND(SUM(cm2_after_fixed), 2) AS cm2_total,
    ROUND(SUM(cm2_after_fixed) / SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END), 2) AS cm2_per_delivered_order
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = true
GROUP BY time_window
ORDER BY time_window;

-- Q-S3: Post-Launch Night Profitability & SLA by City
SELECT
    city,
    COUNT(*) AS placed_night_orders,
    SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END) AS delivered_night_orders,
    ROUND(SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END) / 224.0, 2) AS del_orders_per_store_night,
    ROUND(SUM(cm1_before_fixed) / SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END), 2) AS cm1_per_del_ord,
    ROUND(SUM(alloc_night_store_cost), 2) AS fixed_night_cost,
    ROUND(SUM(cm2_after_fixed), 2) AS cm2_total,
    ROUND(AVG(CASE WHEN is_delivered THEN CAST(is_on_time AS DOUBLE) END) * 100, 2) AS on_time_pct
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = true AND is_night = true
GROUP BY city
ORDER BY cm2_total DESC;

-- Q-S4: Top & Bottom Night-Enabled Stores (CM2)
SELECT
    store_id,
    city,
    SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END) AS del_night_orders,
    ROUND(SUM(cm1_before_fixed) / SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END), 2) AS cm1_per_del_ord,
    ROUND(SUM(cm2_after_fixed), 2) AS cm2_total
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = true AND is_night = true
GROUP BY store_id, city
ORDER BY cm2_total DESC;

-- Q-S5: Hourly Profitability (Post-Launch IST)
SELECT
    hour_ist,
    hour_band,
    SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END) AS del_orders,
    ROUND(AVG(rider_cost_per_order), 2) AS rider_cost_rate,
    ROUND(SUM(cm1_before_fixed) / SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END), 2) AS cm1_per_del_ord,
    ROUND(SUM(cm2_after_fixed) / SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END), 2) AS cm2_per_del_ord,
    ROUND(SUM(cm2_after_fixed), 2) AS cm2_total
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = true
GROUP BY hour_ist, hour_band
ORDER BY hour_ist;

-- Q-S6: Customer-Level A/B Experiment ITT Summary (Including Zero-Order Customers)
WITH night_cust AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders,
        SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END) AS night_del_orders,
        SUM(gmv) AS night_gmv,
        SUM(cm1_before_fixed) AS night_cm1
    FROM read_csv_auto('data/processed/fact_orders_economics.csv')
    WHERE is_post_launch = true AND is_night = true
    GROUP BY customer_id
)
SELECT
    c.experiment_group,
    COUNT(*) AS assigned_customers,
    SUM(CASE WHEN COALESCE(n.night_orders, 0) > 0 THEN 1 ELSE 0 END) AS night_buyers,
    ROUND(AVG(CASE WHEN COALESCE(n.night_orders, 0) > 0 THEN 1.0 ELSE 0.0 END) * 100, 3) AS night_conv_pct,
    ROUND(AVG(COALESCE(n.night_orders, 0)), 4) AS night_orders_per_cust,
    ROUND(AVG(COALESCE(n.night_gmv, 0.0)), 2) AS night_gmv_per_cust,
    ROUND(AVG(COALESCE(n.night_cm1, 0.0)), 2) AS night_cm1_per_cust
FROM read_csv_auto('data/processed/dim_customer.csv') c
LEFT JOIN night_cust n ON c.customer_id = n.customer_id
GROUP BY c.experiment_group
ORDER BY c.experiment_group;
