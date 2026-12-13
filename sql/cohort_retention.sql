WITH orders_clean AS (
  SELECT c.customer_unique_id,
         DATE(o.order_purchase_timestamp) AS order_date
  FROM orders o
  JOIN customers c ON o.customer_id = c.customer_id
  WHERE o.order_status = 'delivered'
  GROUP BY c.customer_unique_id, DATE(o.order_purchase_timestamp)
),
first_order AS (
  SELECT customer_unique_id, MIN(order_date) AS first_date
  FROM orders_clean
  GROUP BY customer_unique_id
),
activity AS (
  SELECT oc.customer_unique_id,
         strftime('%Y-%m', f.first_date) AS cohort_month,
         (CAST(strftime('%Y', oc.order_date) AS INT) - CAST(strftime('%Y', f.first_date) AS INT)) * 12
       + (CAST(strftime('%m', oc.order_date) AS INT) - CAST(strftime('%m', f.first_date) AS INT)) AS month_number
  FROM orders_clean oc
  JOIN first_order f ON oc.customer_unique_id = f.customer_unique_id
)
SELECT cohort_month, month_number,
       COUNT(DISTINCT customer_unique_id) AS customers
FROM activity
WHERE cohort_month >= '2017-01'
GROUP BY cohort_month, month_number
ORDER BY cohort_month, month_number;
