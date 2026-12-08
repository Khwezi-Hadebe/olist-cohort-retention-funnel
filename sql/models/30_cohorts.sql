-- Monthly acquisition cohorts and retention.
--
-- A customer is the real person (customer_unique_id). Only valid purchases
-- count (canceled and unavailable orders are excluded). A customer's cohort is
-- the month of their first valid purchase; they are "active" in month N if they
-- made a valid purchase N calendar months after that.

-- Every valid purchase, numbered per customer, with the gap to the previous one.
CREATE TABLE analytics.customer_orders AS
WITH valid_orders AS (
    SELECT order_id, customer_id, purchased_at, purchase_month
    FROM staging.orders
    WHERE is_valid_purchase
),
numbered AS (
    SELECT
        order_id,
        customer_id,
        purchased_at,
        purchase_month,
        ROW_NUMBER() OVER customer_timeline                     AS order_number,
        MIN(purchase_month) OVER (PARTITION BY customer_id)     AS cohort_month,
        purchased_at::date
            - LAG(purchased_at::date) OVER customer_timeline    AS days_since_previous_order
    FROM valid_orders
    WINDOW customer_timeline AS (PARTITION BY customer_id ORDER BY purchased_at, order_id)
)
SELECT
    *,
    -- Whole calendar months between the cohort month and this purchase's month.
    ((EXTRACT(YEAR FROM purchase_month) - EXTRACT(YEAR FROM cohort_month)) * 12
     + EXTRACT(MONTH FROM purchase_month) - EXTRACT(MONTH FROM cohort_month))::integer
        AS month_number
FROM numbered;

CREATE INDEX ON analytics.customer_orders (customer_id, purchased_at);
ANALYZE analytics.customer_orders;

-- Retention matrix: one row per cohort and month offset, including months with
-- zero returning customers, so the heatmap has no gaps.
CREATE TABLE analytics.cohort_retention AS
WITH window_bounds AS (
    SELECT first_cohort_month, last_month FROM analytics.analysis_window
),
cohort_sizes AS (
    SELECT co.cohort_month, count(DISTINCT co.customer_id) AS cohort_size
    FROM analytics.customer_orders AS co
    CROSS JOIN window_bounds AS w
    WHERE co.cohort_month BETWEEN w.first_cohort_month AND w.last_month
    GROUP BY co.cohort_month
),
grid AS (
    SELECT cs.cohort_month, cs.cohort_size, offs.month_number
    FROM cohort_sizes AS cs
    CROSS JOIN window_bounds AS w
    CROSS JOIN LATERAL generate_series(
        0,
        (EXTRACT(YEAR FROM age(w.last_month, cs.cohort_month)) * 12
         + EXTRACT(MONTH FROM age(w.last_month, cs.cohort_month)))::integer
    ) AS offs (month_number)
),
activity AS (
    SELECT cohort_month, month_number, count(DISTINCT customer_id) AS active_customers
    FROM analytics.customer_orders
    GROUP BY cohort_month, month_number
)
SELECT
    g.cohort_month,
    g.month_number,
    (g.cohort_month + make_interval(months => g.month_number))::date  AS activity_month,
    g.cohort_size,
    COALESCE(a.active_customers, 0)                                     AS active_customers,
    round(100.0 * COALESCE(a.active_customers, 0) / g.cohort_size, 2)   AS retention_pct
FROM grid AS g
LEFT JOIN activity AS a USING (cohort_month, month_number)
ORDER BY g.cohort_month, g.month_number;

-- One row per cohort with the headline numbers. A value is NULL when the
-- cohort has not been observed long enough to measure it.
CREATE TABLE analytics.cohort_summary AS
WITH returners AS (
    SELECT
        cohort_month,
        count(DISTINCT customer_id) FILTER (WHERE month_number BETWEEN 1 AND 6) AS returned_6m
    FROM analytics.customer_orders
    GROUP BY cohort_month
),
pivoted AS (
    SELECT
        cohort_month,
        max(cohort_size)                                   AS cohort_size,
        max(month_number)                                  AS months_observed,
        max(retention_pct) FILTER (WHERE month_number = 1) AS m1_retention_pct,
        max(retention_pct) FILTER (WHERE month_number = 3) AS m3_retention_pct,
        max(retention_pct) FILTER (WHERE month_number = 6) AS m6_retention_pct
    FROM analytics.cohort_retention
    GROUP BY cohort_month
)
SELECT
    p.cohort_month,
    p.cohort_size,
    p.months_observed,
    p.m1_retention_pct,
    p.m3_retention_pct,
    p.m6_retention_pct,
    CASE WHEN p.months_observed >= 6
         THEN round(100.0 * r.returned_6m / p.cohort_size, 2)
    END AS returned_within_6m_pct
FROM pivoted AS p
JOIN returners AS r USING (cohort_month)
ORDER BY p.cohort_month;

-- How many customers ever bought again, and how long it took.
-- A second order on the same day as the first is a split basket, not a return
-- visit, so a repeat purchase must be on a later calendar day.
CREATE TABLE analytics.repeat_purchase_summary AS
WITH window_customers AS (
    SELECT co.customer_id, min(co.purchased_at::date) AS first_purchase_date
    FROM analytics.customer_orders AS co
    CROSS JOIN analytics.analysis_window AS w
    GROUP BY co.customer_id, w.first_cohort_month, w.last_month
    HAVING min(co.purchase_month) BETWEEN w.first_cohort_month AND w.last_month
),
second_visits AS (
    SELECT wc.customer_id, min(co.purchased_at::date) - wc.first_purchase_date AS days_to_return
    FROM window_customers AS wc
    JOIN analytics.customer_orders AS co
      ON co.customer_id = wc.customer_id
     AND co.purchased_at::date > wc.first_purchase_date
    GROUP BY wc.customer_id, wc.first_purchase_date
)
SELECT
    (SELECT count(*) FROM window_customers)                                AS customers,
    count(*)                                                               AS repeat_customers,
    round(100.0 * count(*) / NULLIF((SELECT count(*) FROM window_customers), 0), 2)
                                                                           AS repeat_rate_pct,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY days_to_return)            AS median_days_to_return,
    round(100.0 * count(*) FILTER (WHERE days_to_return <= 30) / NULLIF(count(*), 0), 2)
                                                                           AS returned_within_30d_pct_of_repeaters,
    round(100.0 * count(*) FILTER (WHERE days_to_return <= 90) / NULLIF(count(*), 0), 2)
                                                                           AS returned_within_90d_pct_of_repeaters
FROM second_visits;
