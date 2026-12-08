-- Questions I answer in the README, each as one query over the analytics schema.
-- Run with: make findings   (or: psql -d olist_cohort_retention_funnel -f sql/analysis/findings.sql)

\echo '\n1. How many customers ever come back?'
SELECT customers,
       repeat_customers,
       repeat_rate_pct,
       median_days_to_return,
       returned_within_90d_pct_of_repeaters
FROM analytics.repeat_purchase_summary;

\echo '\n2. Average retention curve: share of a cohort active N months after its first purchase'
\echo '   (pooled over every cohort observed for at least N months)'
SELECT month_number,
       count(*)                                                 AS cohorts,
       sum(cohort_size)                                         AS customers,
       round(100.0 * sum(active_customers) / sum(cohort_size), 2) AS retention_pct
FROM analytics.cohort_retention
WHERE month_number BETWEEN 1 AND 12
GROUP BY month_number
ORDER BY month_number;

\echo '\n3. The order funnel'
SELECT stage_number, stage, orders, pct_of_placed, pct_of_previous, lost_at_step
FROM analytics.order_funnel;

\echo '\n4. Review outcome by delivery timeliness (delivered orders only)'
SELECT segment AS delivery_status,
       orders,
       round(100.0 * orders / sum(orders) OVER (), 2) AS share_of_delivered_pct,
       positive_review_pct_of_delivered,
       avg_review_score,
       repurchase_pct_of_delivered
FROM analytics.funnel_by_segment
WHERE dimension = 'delivery_status' AND segment NOT IN ('not delivered', 'delivery date missing')
ORDER BY positive_review_pct_of_delivered DESC;

\echo '\n5. Of the delivered orders that did not get a 4 or 5 star review, how many were late?'
SELECT count(*)                                                   AS delivered_without_positive_review,
       count(*) FILTER (WHERE days_late > 0)                      AS of_which_late,
       round(100.0 * count(*) FILTER (WHERE days_late > 0) / count(*), 2) AS late_share_pct
FROM analytics.order_funnel_flags
WHERE stage_delivered AND NOT stage_positive_review;

\echo '\n6. Late delivery rate and review outcome by region'
SELECT customer_region,
       count(*) FILTER (WHERE stage_delivered)                                    AS delivered,
       round(100.0 * count(*) FILTER (WHERE stage_delivered AND days_late > 0)
             / NULLIF(count(*) FILTER (WHERE stage_delivered), 0), 2)             AS late_pct,
       round(100.0 * count(*) FILTER (WHERE stage_positive_review)
             / NULLIF(count(*) FILTER (WHERE stage_delivered), 0), 2)             AS positive_review_pct
FROM analytics.order_funnel_flags
GROUP BY customer_region
ORDER BY late_pct DESC;

\echo '\n7. Categories with at least 1,000 orders, ranked by repurchase rate'
SELECT segment AS category, orders, repurchase_pct_of_delivered, positive_review_pct_of_delivered
FROM analytics.funnel_by_segment
WHERE dimension = 'main_category' AND orders >= 1000
ORDER BY repurchase_pct_of_delivered DESC
LIMIT 10;
