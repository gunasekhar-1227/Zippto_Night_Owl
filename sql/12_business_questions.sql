-- =============================================================================
-- Zippto Night Owl: 12 Official Business Questions (M3 - 20 Marks)
-- Dataset: zippto_night_owl_v1.1 (data files byte-for-byte identical to v1)
-- Engine: DuckDB SQL (run from repository root: c:\Users\gunas\OneDrive\Desktop\Zippto_Night_Owl)
--
-- Official Definitions (from questions.md):
--   - Night        = orders placed between 00:00 (inclusive) and 04:00 (exclusive) IST.
--                    Everything else is day.
--   - Since launch = orders placed on or after 2026-09-28 00:00 IST (post_launch, W9-W16).
--   - Scope        = cleaned, DELIVERED orders only (duplicates, test orders, and city
--                    spellings fixed; timestamps converted to IST; separate negative -R
--                    refund rows linked by base order_id).
--   - Costs        = cost_sheet.json (22% gross margin, Rs.7/order packaging,
--                    Rs.2,300/night-enabled store/night fixed cost) and cost_rider_by_hour.csv
--                    (Rs.58 hours 0-3, Rs.42 hours 4-5 & 22-23, Rs.34 hours 6-21).
--
-- Note: Every query below is independently cross-validated in Python/pandas with 0 diff.
--       See outputs/reports/m3_12_business_questions_answer_table.md for the full Answer Table.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- Answer: 316,981 delivered orders (out of 325,642 total cleaned base orders;
--         8,661 cancelled; 10,005 separate -R refund events excluded from order count)
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_cleaned_base_orders,
    SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_orders
FROM read_csv_auto('data/processed/fact_orders_economics.csv');


-- -----------------------------------------------------------------------------
-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
-- Answer (Delivered, Post-Launch, Ranked):
--   1. Bengaluru : INR 32,123,771.74
--   2. Mumbai    : INR 29,164,027.49
--   3. Gurugram  : INR 17,017,372.66
--   4. Hyderabad : INR 16,815,852.52
-- (Total post-launch delivered Net GMV = INR 95,121,024.41)
-- -----------------------------------------------------------------------------
SELECT
    ROW_NUMBER() OVER (ORDER BY (SUM(gmv) + SUM(COALESCE(refund_gmv, 0))) DESC) AS city_rank,
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(ABS(SUM(COALESCE(refund_gmv, 0))), 2) AS refunded_gmv_inr,
    ROUND(SUM(gmv) + SUM(COALESCE(refund_gmv, 0)), 2) AS net_gmv_inr
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = TRUE
  AND status = 'DELIVERED'
GROUP BY city
ORDER BY net_gmv_inr DESC;


-- -----------------------------------------------------------------------------
-- Q3: What share of orders since launch are night orders (%)?
-- Answer: 16.89% of delivered orders (29,343 / 173,726)
--         [Reference — placed orders incl. cancelled: 17.13% (30,596 / 178,663)]
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS post_launch_delivered_orders,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_delivered_orders,
    SUM(CASE WHEN NOT is_night THEN 1 ELSE 0 END) AS day_delivered_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct_4dp
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = TRUE
  AND status = 'DELIVERED';


-- -----------------------------------------------------------------------------
-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
-- Answer (Delivered, Post-Launch, Gross GMV):
--   Night (00:00-04:00 IST): INR 475.08  (29,343 orders, INR 13,940,154.26 GMV)
--   Day   (04:00-24:00 IST): INR 575.30  (144,383 orders, INR 83,063,651.18 GMV)
-- [Reference — placed orders: Night INR 475.10, Day INR 575.11]
-- -----------------------------------------------------------------------------
SELECT
    CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS time_window,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(AVG(gmv), 2) AS aov_gmv_inr
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = TRUE
  AND status = 'DELIVERED'
GROUP BY is_night
ORDER BY is_night DESC;


-- -----------------------------------------------------------------------------
-- Q5: What is the on-time % (delivered within the promised minutes) for night and
--     for day orders since launch?
-- Answer (Delivered, Post-Launch):
--   Night (15 min SLA): 80.31% (23,566 / 29,343 delivered; avg 12.51 min)
--   Day   (10 min SLA): 66.58% (96,136 / 144,383 delivered; avg 9.12 min)
-- -----------------------------------------------------------------------------
SELECT
    CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS time_window,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_min,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = TRUE
  AND status = 'DELIVERED'
GROUP BY is_night
ORDER BY is_night DESC;


-- -----------------------------------------------------------------------------
-- Q6: What is the contribution margin per order for night and for day orders since
--     launch (net revenue after discounts, minus rider cost, packaging and night
--     store cost, including store-nights with no orders)?
-- Answer (Scenario A primary, Delivered, Post-Launch; 896 store-nights, 0 zero-order nights):
--   Night: -INR 24.36 / order  (CM1 +INR 45.87 - fixed night store cost INR 70.23; total CM2 -INR 714,893.05)
--   Day  : +INR 94.88 / order  (total CM2 +INR 13,699,481.55)
-- [Sensitivity Scenario B, 100% perishable refund write-off: Night -INR 34.44, Day +INR 86.76]
-- -----------------------------------------------------------------------------
WITH store_nights AS (
    -- Includes ALL night-enabled stores x ALL 56 post-launch nights (even 0-order nights!)
    SELECT
        COUNT(*) AS total_store_nights,
        SUM(CASE WHEN COALESCE(night_delivered_orders, 0) = 0 THEN 1 ELSE 0 END) AS zero_order_store_nights,
        SUM(night_store_fixed_cost) AS total_fixed_night_cost
    FROM read_csv_auto('data/processed/fact_store_nights.csv')
),
orders_agg AS (
    SELECT
        is_night,
        COUNT(*) AS delivered_orders,
        SUM(0.22 * (gmv - discount + COALESCE(refund_gmv, 0)) + delivery_fee) AS net_revenue_inr,
        SUM(rider_cost) AS rider_cost_inr,
        SUM(packaging_cost) AS packaging_cost_inr,
        SUM(cm1_before_fixed) AS cm1_inr
    FROM read_csv_auto('data/processed/fact_orders_economics.csv')
    WHERE is_post_launch = TRUE
      AND status = 'DELIVERED'
    GROUP BY is_night
)
SELECT
    CASE WHEN o.is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS time_window,
    o.delivered_orders,
    ROUND(o.net_revenue_inr, 2) AS net_revenue_inr,
    ROUND(o.rider_cost_inr, 2) AS rider_cost_inr,
    ROUND(o.packaging_cost_inr, 2) AS packaging_cost_inr,
    ROUND(o.cm1_inr, 2) AS cm1_before_fixed_inr,
    ROUND(CASE WHEN o.is_night THEN sn.total_fixed_night_cost ELSE 0.0 END, 2) AS fixed_night_store_cost_inr,
    CASE WHEN o.is_night THEN sn.zero_order_store_nights ELSE 0 END AS zero_order_store_nights,
    ROUND(o.cm1_inr - CASE WHEN o.is_night THEN sn.total_fixed_night_cost ELSE 0.0 END, 2) AS cm2_total_inr,
    ROUND(o.cm1_inr / o.delivered_orders, 2) AS cm1_per_order_inr,
    ROUND((o.cm1_inr - CASE WHEN o.is_night THEN sn.total_fixed_night_cost ELSE 0.0 END) / o.delivered_orders, 2) AS cm2_per_order_inr
FROM orders_agg o
CROSS JOIN store_nights sn
ORDER BY o.is_night DESC;


-- -----------------------------------------------------------------------------
-- Q7: Which city has the most negative contribution margin per night order?
-- Answer: Hyderabad at -INR 54.67 / delivered night order (total CM2 -INR 276,700.42)
--   Rank (most negative per order):
--     1. Hyderabad : -INR 54.67 / order  (5,061 del, CM2 -INR 276,700.42)
--     2. Gurugram  : -INR 53.49 / order  (5,239 del, CM2 -INR 280,221.90)  <-- largest TOTAL loss
--     3. Mumbai    : -INR 12.34 / order  (8,973 del, CM2 -INR 110,717.87)
--     4. Bengaluru : -INR  4.69 / order (10,070 del, CM2 -INR  47,252.86)
-- -----------------------------------------------------------------------------
WITH city_fixed AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(night_store_fixed_cost) AS fixed_night_cost_inr
    FROM read_csv_auto('data/processed/fact_store_nights.csv')
    GROUP BY city
),
city_night AS (
    SELECT
        city,
        COUNT(*) AS night_delivered_orders,
        SUM(cm1_before_fixed) AS cm1_inr
    FROM read_csv_auto('data/processed/fact_orders_economics.csv')
    WHERE is_post_launch = TRUE
      AND status = 'DELIVERED'
      AND is_night = TRUE
    GROUP BY city
)
SELECT
    n.city,
    n.night_delivered_orders,
    f.store_nights,
    ROUND(n.cm1_inr, 2) AS cm1_inr,
    ROUND(f.fixed_night_cost_inr, 2) AS fixed_night_store_cost_inr,
    ROUND(n.cm1_inr - f.fixed_night_cost_inr, 2) AS cm2_total_inr,
    ROUND((n.cm1_inr - f.fixed_night_cost_inr) / n.night_delivered_orders, 2) AS cm2_per_night_order_inr
FROM city_night n
JOIN city_fixed f USING (city)
ORDER BY cm2_per_night_order_inr ASC;


-- -----------------------------------------------------------------------------
-- Q8: What is the night repeat rate: of customers with at least one night order
--     since launch, what % placed 2 or more?
-- Answer: 85.72% of delivered night customers (7,687 / 8,968)
--         [Reference — placed night orders incl. cancelled: 86.92% (7,844 / 9,024)]
-- -----------------------------------------------------------------------------
WITH cust_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_delivered_orders
    FROM read_csv_auto('data/processed/fact_orders_economics.csv')
    WHERE is_post_launch = TRUE
      AND status = 'DELIVERED'
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers_delivered,
    SUM(CASE WHEN night_delivered_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
    ROUND(100.0 * SUM(CASE WHEN night_delivered_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN night_delivered_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct_4dp
FROM cust_night;


-- -----------------------------------------------------------------------------
-- Q9: What is the refund rate (refunded GMV as % of GMV) for night and for day
--     orders since launch?
-- Answer (Delivered, Post-Launch, value-based = ABS(refund_gmv) / gross_gmv):
--   Night: 2.72%  (INR 378,998.28 / INR 13,940,154.26)   [order-count %: 4.62% (1,357 / 29,343)]
--   Day  : 1.81%  (INR 1,503,782.75 / INR 83,063,651.18) [order-count %: 2.99% (4,320 / 144,383)]
-- -----------------------------------------------------------------------------
SELECT
    CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS time_window,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN COALESCE(refund_gmv, 0) <> 0 THEN 1 ELSE 0 END) AS refunded_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(ABS(SUM(COALESCE(refund_gmv, 0))), 2) AS refunded_gmv_abs_inr,
    ROUND(100.0 * ABS(SUM(COALESCE(refund_gmv, 0))) / SUM(gmv), 2) AS refund_rate_gmv_pct,
    ROUND(100.0 * SUM(CASE WHEN COALESCE(refund_gmv, 0) <> 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refunded_order_count_pct
FROM read_csv_auto('data/processed/fact_orders_economics.csv')
WHERE is_post_launch = TRUE
  AND status = 'DELIVERED'
GROUP BY is_night
ORDER BY is_night DESC;


-- -----------------------------------------------------------------------------
-- Q10: How many duplicate order rows did you remove?
-- Answer: 3,685 non-test duplicate order rows removed during deduplication
--         (339,332 -> 335,647 unique events: 1,127 raw-exact + 1,015 same-source
--          city-variant + 1,543 dual-source UTC/IST pairs).
--         [Note: 917 QA test rows were removed separately in Step 1; 17 of those
--          test rows were also duplicate order_ids -> 3,702 total duplicate
--          order_ids across all 340,249 raw rows.]
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS raw_total_rows,
    COUNT(DISTINCT order_id) AS raw_distinct_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS total_dup_order_ids_incl_test,
    SUM(CASE WHEN LOWER(is_test) IN ('true', '1') THEN 1 ELSE 0 END) AS test_rows_removed_step1,
    SUM(CASE WHEN LOWER(is_test) IN ('true', '1') THEN 1 ELSE 0 END)
        - COUNT(DISTINCT CASE WHEN LOWER(is_test) IN ('true', '1') THEN order_id END) AS test_dup_order_ids,
    SUM(CASE WHEN LOWER(is_test) NOT IN ('true', '1') THEN 1 ELSE 0 END) AS non_test_rows,
    COUNT(DISTINCT CASE WHEN LOWER(is_test) NOT IN ('true', '1') THEN order_id END) AS non_test_unique_events,
    SUM(CASE WHEN LOWER(is_test) NOT IN ('true', '1') THEN 1 ELSE 0 END)
        - COUNT(DISTINCT CASE WHEN LOWER(is_test) NOT IN ('true', '1') THEN order_id END) AS non_test_duplicates_removed
FROM read_csv('data/raw/orders.csv', all_varchar=true, header=true);


-- -----------------------------------------------------------------------------
-- Q11: How many raw rows have timestamps stamped in UTC?
-- Answer: 102,224 raw rows have UTC timestamps (ending in 'Z', all source_system='legacy_pos')
--         [Breakdown: 101,970 non-test rows + 254 QA test rows; 0 'app' rows end in 'Z'.]
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS raw_total_rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END) AS raw_utc_rows_incl_test,
    SUM(CASE WHEN created_at LIKE '%Z' AND LOWER(is_test) NOT IN ('true', '1') THEN 1 ELSE 0 END) AS raw_utc_rows_excl_test,
    SUM(CASE WHEN created_at LIKE '%Z' AND LOWER(is_test) IN ('true', '1') THEN 1 ELSE 0 END) AS raw_utc_test_rows,
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS legacy_pos_rows_incl_test,
    SUM(CASE WHEN created_at NOT LIKE '%Z' THEN 1 ELSE 0 END) AS raw_ist_app_rows
FROM read_csv('data/raw/orders.csv', all_varchar=true, header=true);


-- -----------------------------------------------------------------------------
-- Q12: Experiment: how many night orders per assigned user did the free-delivery
--      group and the control group place since launch, and what is the % lift?
-- Answer (Intention-to-Treat, Delivered Night Orders, N = 42,000 assigned users):
--   control       (Rs.25 fee): 13,589 / 20,902 = 0.6501 night delivered orders / user
--   free_delivery (Rs.0 fee) : 15,754 / 21,098 = 0.7467 night delivered orders / user
--   Absolute diff            : +0.0966 orders / user
--   Relative % lift          : +14.85% (exact 14.8550%, 14.854997% rounds to 14.85%)
-- [Reference — all placed night orders incl. cancelled: 0.6767 vs 0.7797 = +15.22%]
-- -----------------------------------------------------------------------------
WITH users AS (
    SELECT customer_id, experiment_group
    FROM read_csv_auto('data/cleaned/experiment_assignment_clean.csv')
),
night_del_by_user AS (
    SELECT customer_id, COUNT(*) AS night_del_orders
    FROM read_csv_auto('data/processed/fact_orders_economics.csv')
    WHERE is_post_launch = TRUE
      AND status = 'DELIVERED'
      AND is_night = TRUE
    GROUP BY customer_id
),
arm_stats AS (
    SELECT
        u.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_del_orders, 0)) AS night_delivered_orders,
        AVG(COALESCE(n.night_del_orders, 0)) AS night_del_per_user
    FROM users u
    LEFT JOIN night_del_by_user n USING (customer_id)
    GROUP BY u.experiment_group
),
control_ref AS (
    SELECT night_del_per_user AS ctrl_rate
    FROM arm_stats
    WHERE experiment_group = 'control'
)
SELECT
    a.experiment_group,
    a.assigned_users,
    a.night_delivered_orders,
    ROUND(a.night_del_per_user, 4) AS night_del_orders_per_user,
    ROUND(a.night_del_per_user - c.ctrl_rate, 4) AS abs_diff_vs_control,
    ROUND(100.0 * (a.night_del_per_user / c.ctrl_rate - 1.0), 2) AS pct_lift_vs_control
FROM arm_stats a
CROSS JOIN control_ref c
ORDER BY a.experiment_group;
