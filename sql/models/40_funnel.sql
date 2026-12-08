-- Order funnel: from checkout to a happy customer who comes back.
--
-- Olist's public data has no web sessions or cart events, so the funnel starts
-- at a placed order (the end of checkout) and follows what the data does show:
--
--   1 placed           every order
--   2 approved         payment approved
--   3 shipped          handed to the carrier
--   4 delivered        reached the customer
--   5 positive review  delivered and rated 4 or 5 stars
--   6 repurchased      ...and the same customer bought again within the window
--
-- Stages are cumulative: an order counts at a stage only if it passed all the
-- earlier ones. Later evidence implies earlier stages (a delivered order with a
-- missing approval timestamp still counts as approved).
--
-- Only orders old enough to have a full repurchase window are included.

CREATE TABLE analytics.order_funnel_flags AS
WITH population AS (
    SELECT o.*, w.repurchase_window_days
    FROM staging.orders AS o
    CROSS JOIN analytics.analysis_window AS w
    WHERE o.purchase_month >= w.first_cohort_month
      AND o.purchased_at::date
          < (w.last_month + interval '1 month')::date - w.repurchase_window_days
),
flags AS (
    SELECT
        p.*,
        (p.order_status = 'delivered')                               AS is_delivered,
        (p.order_status IN ('shipped', 'delivered') OR p.shipped_at IS NOT NULL)
                                                                     AS is_shipped,
        (p.approved_at IS NOT NULL OR p.shipped_at IS NOT NULL
         OR p.order_status IN ('shipped', 'delivered'))              AS is_approved,
        COALESCE(p.review_score >= 4, false)                         AS is_positive_review,
        COALESCE(
            next_visit.purchase_date - p.purchased_at::date <= p.repurchase_window_days,
            false
        )                                                            AS is_repurchased,
        p.delivered_at::date - p.estimated_delivery_at::date         AS days_late
    FROM population AS p
    -- The customer's next valid purchase on a later calendar day, if any.
    LEFT JOIN LATERAL (
        SELECT later.purchased_at::date AS purchase_date
        FROM analytics.customer_orders AS later
        WHERE later.customer_id = p.customer_id
          AND later.purchased_at >= p.purchased_at::date + 1
        ORDER BY later.purchased_at
        LIMIT 1
    ) AS next_visit ON true
)
SELECT
    order_id,
    customer_id,
    purchase_month,
    customer_region,
    customer_state,
    payment_type,
    main_category,
    review_score,
    days_late,
    CASE
        WHEN NOT is_delivered THEN 'not delivered'
        WHEN days_late IS NULL THEN 'delivery date missing'
        WHEN days_late <= 0 THEN 'on time'
        WHEN days_late <= 3 THEN '1-3 days late'
        WHEN days_late <= 7 THEN '4-7 days late'
        ELSE '8+ days late'
    END                                                              AS delivery_status,
    true                                                             AS stage_placed,
    is_approved                                                      AS stage_approved,
    is_approved AND is_shipped                                       AS stage_shipped,
    is_approved AND is_shipped AND is_delivered                      AS stage_delivered,
    is_approved AND is_shipped AND is_delivered AND is_positive_review
                                                                     AS stage_positive_review,
    is_approved AND is_shipped AND is_delivered AND is_positive_review AND is_repurchased
                                                                     AS stage_repurchased,
    is_repurchased
FROM flags;

-- The funnel itself: one row per stage, with conversion from the top and from
-- the previous stage, and how many orders were lost at each step.
CREATE TABLE analytics.order_funnel AS
WITH counts AS (
    SELECT
        count(*) FILTER (WHERE stage_placed)          AS placed,
        count(*) FILTER (WHERE stage_approved)        AS approved,
        count(*) FILTER (WHERE stage_shipped)         AS shipped,
        count(*) FILTER (WHERE stage_delivered)       AS delivered,
        count(*) FILTER (WHERE stage_positive_review) AS positive_review,
        count(*) FILTER (WHERE stage_repurchased)     AS repurchased
    FROM analytics.order_funnel_flags
),
stages AS (
    SELECT s.stage_number, s.stage, s.orders
    FROM counts AS c
    CROSS JOIN LATERAL (VALUES
        (1, 'placed',          c.placed),
        (2, 'approved',        c.approved),
        (3, 'shipped',         c.shipped),
        (4, 'delivered',       c.delivered),
        (5, 'positive review', c.positive_review),
        (6, 'repurchased',     c.repurchased)
    ) AS s (stage_number, stage, orders)
)
SELECT
    stage_number,
    stage,
    orders,
    round(100.0 * orders / NULLIF(FIRST_VALUE(orders) OVER w, 0), 2)   AS pct_of_placed,
    round(100.0 * orders / NULLIF(LAG(orders) OVER w, 0), 2)           AS pct_of_previous,
    LAG(orders) OVER w - orders                                        AS lost_at_step
FROM stages
WINDOW w AS (ORDER BY stage_number)
ORDER BY stage_number;

-- The same funnel broken down by segment, so drop-off can be traced to a cause.
-- GROUPING SETS computes all four breakdowns in one pass over the data.
CREATE TABLE analytics.funnel_by_segment AS
WITH segmented AS (
    SELECT
        CASE
            WHEN GROUPING(customer_region) = 0 THEN 'customer_region'
            WHEN GROUPING(payment_type) = 0    THEN 'payment_type'
            WHEN GROUPING(main_category) = 0   THEN 'main_category'
            ELSE 'delivery_status'
        END                                                 AS dimension,
        COALESCE(customer_region, payment_type, main_category, delivery_status) AS segment,
        count(*)                                            AS orders,
        count(*) FILTER (WHERE stage_delivered)             AS delivered,
        count(*) FILTER (WHERE stage_positive_review)       AS positive_reviews,
        count(*) FILTER (WHERE stage_delivered AND is_repurchased) AS delivered_and_repurchased,
        round(avg(review_score), 2)                         AS avg_review_score
    FROM analytics.order_funnel_flags
    GROUP BY GROUPING SETS ((customer_region), (payment_type), (main_category), (delivery_status))
)
SELECT
    dimension,
    segment,
    orders,
    round(100.0 * delivered / orders, 2)                               AS delivered_pct,
    round(100.0 * positive_reviews / NULLIF(delivered, 0), 2)          AS positive_review_pct_of_delivered,
    round(100.0 * delivered_and_repurchased / NULLIF(delivered, 0), 2) AS repurchase_pct_of_delivered,
    avg_review_score,
    RANK() OVER (PARTITION BY dimension ORDER BY orders DESC)          AS size_rank
FROM segmented
ORDER BY dimension, size_rank;
