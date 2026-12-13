-- =====================================================================
-- Olist churn & cohort analysis (MySQL 8)
-- Order: 1 raw tables -> 2 customer view -> 3 cohort table -> 4 driver views -> 5 checks
-- Note: edit the LOAD DATA file paths to match your machine.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS olist;
USE olist;

-- ---------------------------------------------------------------------
-- 1. RAW TABLES (all text columns; cast later in views)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
  customer_id VARCHAR(64),
  customer_unique_id VARCHAR(64),
  customer_zip_code_prefix VARCHAR(16),
  customer_city VARCHAR(64),
  customer_state VARCHAR(8)
);

LOAD DATA LOCAL INFILE 'C:/Users/my/Desktop/olist-churn-cohort/data/raw/olist_customers_dataset.csv'
INTO TABLE customers
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES;

DROP TABLE IF EXISTS orders;
CREATE TABLE orders (
  order_id VARCHAR(64),
  customer_id VARCHAR(64),
  order_status VARCHAR(16),
  order_purchase_timestamp VARCHAR(32),
  order_approved_at VARCHAR(32),
  order_delivered_carrier_date VARCHAR(32),
  order_delivered_customer_date VARCHAR(32),
  order_estimated_delivery_date VARCHAR(32)
);

LOAD DATA LOCAL INFILE 'C:/Users/my/Desktop/olist-churn-cohort/data/raw/olist_orders_dataset.csv'
INTO TABLE orders
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES;

CREATE INDEX idx_customers_id ON customers(customer_id);
CREATE INDEX idx_orders_cust ON orders(customer_id);

-- Customer-level feature table (built in Python: build_customer_table.py)
DROP TABLE IF EXISTS customer_features;
CREATE TABLE customer_features (
  customer_unique_id VARCHAR(64),
  customer_state     VARCHAR(8),
  order_id           VARCHAR(64),
  ts                 VARCHAR(32),
  delivered_ts       VARCHAR(32),
  est_ts             VARCHAR(32),
  review_score       VARCHAR(16),
  first_date         VARCHAR(32),
  second_date        VARCHAR(32),
  days_to_repeat     VARCHAR(16),
  repeat_90          VARCHAR(8),
  eligible_90        VARCHAR(8),
  delay_days         VARCHAR(32),
  is_late            VARCHAR(8)
);

LOAD DATA LOCAL INFILE 'C:/Users/my/Desktop/olist-churn-cohort/customer_features.csv'
INTO TABLE customer_features
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES;

-- ---------------------------------------------------------------------
-- 2. CLEAN CUSTOMER VIEW (text -> numbers, True/False -> 1/0)
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS cust;
CREATE VIEW cust AS
SELECT customer_unique_id,
       customer_state,
       CAST(repeat_90 AS SIGNED) AS repeat_90,
       CASE WHEN eligible_90 IN ('True', 'true', '1') THEN 1 ELSE 0 END AS eligible,
       CAST(NULLIF(delay_days, '') AS DECIMAL(20,10)) AS delay_days,
       CAST(NULLIF(review_score, '') AS DECIMAL(6,2)) AS review_score
FROM customer_features;

-- ---------------------------------------------------------------------
-- 3. COHORT RETENTION TABLE (zero-filled, only observable months)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS cohort_retention;
CREATE TABLE cohort_retention AS
WITH RECURSIVE
orders_clean AS (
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
         DATE_FORMAT(f.first_date, '%Y-%m') AS cohort_month,
         (YEAR(oc.order_date) - YEAR(f.first_date)) * 12
       + (MONTH(oc.order_date) - MONTH(f.first_date)) AS month_number
  FROM orders_clean oc
  JOIN first_order f ON oc.customer_unique_id = f.customer_unique_id
),
counts AS (
  SELECT cohort_month, month_number,
         COUNT(DISTINCT customer_unique_id) AS customers
  FROM activity
  WHERE cohort_month >= '2017-01'
  GROUP BY cohort_month, month_number
),
sizes AS (
  SELECT cohort_month, customers AS cohort_size
  FROM counts
  WHERE month_number = 0
),
nums AS (
  SELECT 0 AS n
  UNION ALL
  SELECT n + 1 FROM nums WHERE n < 19
)
SELECT s.cohort_month,
       nums.n AS month_number,
       COALESCE(c.customers, 0) AS customers,
       s.cohort_size,
       ROUND(100.0 * COALESCE(c.customers, 0) / s.cohort_size, 3) AS retention_pct
FROM sizes s
JOIN nums
  ON nums.n <= TIMESTAMPDIFF(MONTH,
       STR_TO_DATE(CONCAT(s.cohort_month, '-01'), '%Y-%m-%d'), '2018-08-01')
LEFT JOIN counts c
  ON c.cohort_month = s.cohort_month AND c.month_number = nums.n;

-- ---------------------------------------------------------------------
-- 4. DRIVER VIEWS (90-day repeat rate; eligible customers only)
--    margin_pm = approx 95% margin of error in percentage points
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS vw_kpi;
CREATE VIEW vw_kpi AS
SELECT COUNT(*) AS customers,
       SUM(eligible) AS eligible_customers,
       SUM(CASE WHEN eligible = 1 THEN repeat_90 END) AS repeaters,
       ROUND(100.0 * SUM(CASE WHEN eligible = 1 THEN repeat_90 END) / SUM(eligible), 2) AS repeat_rate_pct
FROM cust;

DROP VIEW IF EXISTS vw_late_vs_ontime;
CREATE VIEW vw_late_vs_ontime AS
SELECT CASE WHEN delay_days > 0 THEN 'Late' ELSE 'On time' END AS delivery,
       COUNT(*) AS customers,
       SUM(repeat_90) AS repeaters,
       ROUND(100.0 * AVG(repeat_90), 2) AS repeat_rate_pct,
       ROUND(196 * SQRT(AVG(repeat_90) * (1 - AVG(repeat_90)) / COUNT(*)), 2) AS margin_pm
FROM cust
WHERE eligible = 1 AND delay_days IS NOT NULL
GROUP BY 1;

DROP VIEW IF EXISTS vw_delay_buckets;
CREATE VIEW vw_delay_buckets AS
SELECT CASE WHEN delay_days <= 0 THEN '1. On time / early'
            WHEN delay_days <= 3 THEN '2. 1-3 days late'
            WHEN delay_days <= 7 THEN '3. 4-7 days late'
            ELSE '4. 8+ days late' END AS delay_bucket,
       COUNT(*) AS customers,
       SUM(repeat_90) AS repeaters,
       ROUND(100.0 * AVG(repeat_90), 2) AS repeat_rate_pct,
       ROUND(196 * SQRT(AVG(repeat_90) * (1 - AVG(repeat_90)) / COUNT(*)), 2) AS margin_pm
FROM cust
WHERE eligible = 1 AND delay_days IS NOT NULL
GROUP BY 1;

DROP VIEW IF EXISTS vw_review_score;
CREATE VIEW vw_review_score AS
SELECT ROUND(review_score) AS review_score,
       COUNT(*) AS customers,
       SUM(repeat_90) AS repeaters,
       ROUND(100.0 * AVG(repeat_90), 2) AS repeat_rate_pct,
       ROUND(196 * SQRT(AVG(repeat_90) * (1 - AVG(repeat_90)) / COUNT(*)), 2) AS margin_pm
FROM cust
WHERE eligible = 1 AND review_score IS NOT NULL
GROUP BY 1;

-- ---------------------------------------------------------------------
-- 5. SANITY CHECKS (expected values in comments)
-- ---------------------------------------------------------------------
-- SELECT * FROM vw_kpi;                       -- 93358, 75387, 978, 1.30
-- SELECT COUNT(*) AS total_rows,
--        SUM(CASE WHEN month_number = 0 THEN customers END) AS month0_total,
--        COUNT(DISTINCT cohort_month) AS cohorts
-- FROM cohort_retention;                      -- 210, 93094, 20
-- SELECT * FROM vw_late_vs_ontime;            -- On time 1.32%, Late 1.06%
-- SELECT * FROM vw_review_score ORDER BY 1;   -- 1-star 1.00% ... 5-star 1.43%