
-- Q1 Delivered orders after cleaning (all weeks)

SELECT COUNT(*) AS delivered_orders
FROM read_csv_auto('cleaned_data/delivered_orders.csv')
;

-- Q2 Net GMV by city since launch

SELECT city,
       ROUND(SUM(gmv + refund_gmv), 2) AS net_gmv
FROM orders
GROUP BY city
ORDER BY net_gmv DESC
;

-- Q3 Night order share (%) since launch

SELECT ROUND(
    100.0 * COUNT(*) FILTER (WHERE period = 'Night')
    / COUNT(*), 2
) AS night_order_share_pct
FROM orders
;

-- Q4 Night and day average order value

SELECT period,
       ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
GROUP BY period
ORDER BY period
;

-- Q5 On-time delivery percentage

SELECT period,
       ROUND(
         100.0 * COUNT(*) FILTER (
           WHERE delivered_minutes <= promised_minutes
         ) / COUNT(*), 2
       ) AS on_time_pct
FROM orders
GROUP BY period
ORDER BY period
;

-- Q6 Contribution margin per order

SELECT period,
       SUM(variable_cm) AS variable_contribution
FROM orders
GROUP BY period

-- Subtract all night-enabled store-night fixed costs from Night.;

-- Q7 City with most negative CM per night order

SELECT city,
       SUM(variable_cm) AS variable_cm,
       COUNT(*) AS night_orders
FROM orders
WHERE period = 'Night'
GROUP BY city
ORDER BY city

-- Subtract 4 * 57 * 2300 fixed cost per city.;

-- Q8 Night repeat rate

WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE period = 'Night'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    ROUND(
      100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
      / COUNT(*), 2
    ) AS night_repeat_rate_pct
FROM customer_nights
;

-- Q9 Refund rate night and day

WITH sales AS (
    SELECT period, SUM(gmv) AS gross_gmv
    FROM orders
    GROUP BY period
),
refunds AS (
    SELECT period, SUM(gmv) AS refund_gmv
    FROM refund_link
    GROUP BY period
)
SELECT sales.period,
       ROUND(sales.gross_gmv, 2) AS gross_gmv,
       ROUND(COALESCE(refunds.refund_gmv, 0), 2) AS refund_gmv,
       ROUND(
         100.0 * ABS(COALESCE(refunds.refund_gmv, 0))
         / NULLIF(sales.gross_gmv, 0), 2
       ) AS refund_rate_pct
FROM sales
LEFT JOIN refunds USING (period)
ORDER BY sales.period
;

-- Q10 Duplicate order rows removed

SELECT COUNT(*) AS extra_duplicate_order_rows
FROM (
    SELECT order_id,
           ROW_NUMBER() OVER (
             PARTITION BY order_id ORDER BY order_id
           ) AS rn
    FROM read_csv_auto('orders.csv')
)
WHERE rn > 1
;

-- Q11 Raw rows with UTC timestamps

SELECT COUNT(*) AS raw_utc_timestamp_rows
FROM read_csv_auto('orders.csv')
WHERE ends_with(CAST(created_at AS VARCHAR), 'Z')
;

-- Q12 Experiment night orders per assigned user and lift

WITH night_orders_per_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE period = 'Night'
    GROUP BY customer_id
),
group_results AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_orders, 0)) AS night_orders
    FROM assignments a
    LEFT JOIN night_orders_per_customer n
      ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(1.0 * night_orders / assigned_users, 4)
        AS night_orders_per_assigned_user
FROM group_results
ORDER BY experiment_group
;
