import sqlite3
import pandas as pd

pd.set_option("display.width", 200)
con = sqlite3.connect("olist.db")

def run(title, query):
    print(f"\n--- {title} ---")
    print(pd.read_sql(query, con))

run("1. Orders vs unique customers", """
SELECT COUNT(*) AS orders,
       COUNT(DISTINCT o.customer_id) AS customer_ids,
       COUNT(DISTINCT c.customer_unique_id) AS unique_customers
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
""")

run("2. Order status distribution", """
SELECT order_status, COUNT(*) AS orders
FROM orders
GROUP BY order_status
ORDER BY orders DESC
""")

run("3. Date range", """
SELECT MIN(order_purchase_timestamp) AS first_order,
       MAX(order_purchase_timestamp) AS last_order
FROM orders
""")

run("4. Orders per unique customer (delivered only)", """
WITH per_cust AS (
  SELECT c.customer_unique_id, COUNT(*) AS n_orders
  FROM orders o
  JOIN customers c ON o.customer_id = c.customer_id
  WHERE o.order_status = 'delivered'
  GROUP BY c.customer_unique_id
)
SELECT n_orders, COUNT(*) AS customers
FROM per_cust
GROUP BY n_orders
ORDER BY n_orders
""")

con.close()