-- Staging layer: one clean row per order, with the customer resolved to the
-- real person (customer_unique_id) and the item, payment and review details
-- collapsed to one value each. Everything downstream reads from here.

DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;

-- Brazil's five official regions, used as a coarser segment than the 27 states.
CREATE TABLE staging.state_regions (state char(2) PRIMARY KEY, region text NOT NULL);
INSERT INTO staging.state_regions (state, region)
SELECT unnest(states), region
FROM (VALUES
    ('North',        ARRAY['AC', 'AP', 'AM', 'PA', 'RO', 'RR', 'TO']),
    ('Northeast',    ARRAY['AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE']),
    ('Center-West',  ARRAY['DF', 'GO', 'MT', 'MS']),
    ('Southeast',    ARRAY['ES', 'MG', 'RJ', 'SP']),
    ('South',        ARRAY['PR', 'RS', 'SC'])
) AS r (region, states);

-- One review per order: the most recently answered one (555 orders have two or more).
CREATE TABLE staging.order_reviews AS
SELECT DISTINCT ON (order_id)
    order_id,
    review_score,
    review_creation_date    AS reviewed_at,
    (review_comment_message IS NOT NULL) AS has_comment
FROM raw.order_reviews
ORDER BY order_id, review_answer_timestamp DESC NULLS LAST, review_id;

-- The payment method that carried most of the order value.
CREATE TABLE staging.order_main_payment AS
SELECT DISTINCT ON (order_id)
    order_id,
    payment_type,
    payment_installments
FROM raw.order_payments
ORDER BY order_id, payment_value DESC, payment_sequential;

-- Item totals plus the category of the first item, in English where a translation exists.
CREATE TABLE staging.order_item_summary AS
WITH items AS (
    SELECT
        i.order_id,
        i.order_item_id,
        i.price,
        i.freight_value,
        COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category
    FROM raw.order_items AS i
    LEFT JOIN raw.products AS p USING (product_id)
    LEFT JOIN raw.category_translation AS t USING (product_category_name)
)
SELECT
    order_id,
    count(*)                                               AS item_count,
    sum(price)                                             AS items_value,
    sum(freight_value)                                     AS freight_value,
    (array_agg(category ORDER BY order_item_id))[1]        AS main_category
FROM items
GROUP BY order_id;

CREATE TABLE staging.orders AS
SELECT
    o.order_id,
    c.customer_unique_id                                   AS customer_id,
    c.customer_state,
    COALESCE(sr.region, 'unknown')                         AS customer_region,
    o.order_status,
    o.order_purchase_timestamp                             AS purchased_at,
    date_trunc('month', o.order_purchase_timestamp)::date  AS purchase_month,
    o.order_approved_at                                    AS approved_at,
    o.order_delivered_carrier_date                         AS shipped_at,
    o.order_delivered_customer_date                        AS delivered_at,
    o.order_estimated_delivery_date                        AS estimated_delivery_at,
    -- Canceled and unavailable orders never turned into a sale.
    (o.order_status NOT IN ('canceled', 'unavailable'))    AS is_valid_purchase,
    COALESCE(pay.payment_type, 'unknown')                  AS payment_type,
    pay.payment_installments,
    COALESCE(items.item_count, 0)                          AS item_count,
    items.items_value,
    items.freight_value,
    COALESCE(items.main_category, 'unknown')               AS main_category,
    rev.review_score,
    rev.has_comment                                        AS review_has_comment
FROM raw.orders AS o
JOIN raw.customers AS c USING (customer_id)
LEFT JOIN staging.state_regions AS sr ON sr.state = c.customer_state
LEFT JOIN staging.order_main_payment AS pay USING (order_id)
LEFT JOIN staging.order_item_summary AS items USING (order_id)
LEFT JOIN staging.order_reviews AS rev USING (order_id);

ALTER TABLE staging.orders ADD PRIMARY KEY (order_id);
CREATE INDEX ON staging.orders (customer_id, purchased_at);
ANALYZE staging.orders;
