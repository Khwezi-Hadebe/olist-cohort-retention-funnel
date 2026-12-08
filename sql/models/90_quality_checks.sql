-- Data-quality checks as one view. Each row is a rule and how many rows break it.
-- 'error' rules stop the pipeline (`make check` exits non-zero); 'warn' rules
-- describe known quirks of the source data that the models already handle.

CREATE OR REPLACE VIEW staging.quality_checks AS
SELECT 'staging.orders keeps every raw order' AS check_name, 'error' AS severity,
       abs((SELECT count(*) FROM raw.orders) - (SELECT count(*) FROM staging.orders)) AS failing_rows
UNION ALL
SELECT 'every order resolves to a customer', 'error',
       count(*) FROM staging.orders WHERE customer_id IS NULL
UNION ALL
SELECT 'every customer state maps to a region', 'error',
       count(*) FROM staging.orders WHERE customer_region = 'unknown'
UNION ALL
SELECT 'review scores are between 1 and 5', 'error',
       count(*) FROM staging.orders WHERE review_score NOT BETWEEN 1 AND 5
UNION ALL
SELECT 'delivery is not before purchase', 'error',
       count(*) FROM staging.orders WHERE delivered_at < purchased_at
UNION ALL
SELECT 'delivered orders have a delivery date', 'warn',
       count(*) FROM staging.orders WHERE order_status = 'delivered' AND delivered_at IS NULL
UNION ALL
SELECT 'carrier pickup is not before purchase', 'warn',
       count(*) FROM staging.orders WHERE shipped_at < purchased_at
UNION ALL
SELECT 'orders have at least one item', 'warn',
       count(*) FROM staging.orders WHERE item_count = 0
UNION ALL
SELECT 'orders have a payment', 'warn',
       count(*) FROM staging.orders WHERE payment_type = 'unknown'
UNION ALL
SELECT 'orders have a review', 'warn',
       count(*) FROM staging.orders WHERE review_score IS NULL;
