import sqlite3
import pandas as pd

con = sqlite3.connect("olist.db")

# Har customer ka pehla delivered order + uski delivery/review info
first_orders = pd.read_sql("""
WITH ranked AS (
  SELECT c.customer_unique_id, c.customer_state, o.order_id,
         o.order_purchase_timestamp AS ts,
         o.order_delivered_customer_date AS delivered_ts,
         o.order_estimated_delivery_date AS est_ts,
         ROW_NUMBER() OVER (
           PARTITION BY c.customer_unique_id
           ORDER BY o.order_purchase_timestamp, o.order_id
         ) AS rn
  FROM orders o
  JOIN customers c ON o.customer_id = c.customer_id
  WHERE o.order_status = 'delivered'
)
SELECT r.customer_unique_id, r.customer_state, r.order_id,
       r.ts, r.delivered_ts, r.est_ts,
       (SELECT AVG(review_score) FROM order_reviews rv
        WHERE rv.order_id = r.order_id) AS review_score
FROM ranked r
WHERE rn = 1
""", con, parse_dates=["ts", "delivered_ts", "est_ts"])

# Har customer ki sabhi alag-alag order dates
all_dates = pd.read_sql("""
SELECT DISTINCT c.customer_unique_id, DATE(o.order_purchase_timestamp) AS order_date
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
""", con, parse_dates=["order_date"])

first_orders["first_date"] = first_orders["ts"].dt.normalize()

# Pehle order ke BAAD wali sabse pehli alag date = second_date (same-day excluded)
m = all_dates.merge(first_orders[["customer_unique_id", "first_date"]],
                    on="customer_unique_id")
later = m[m["order_date"] > m["first_date"]]
second = later.groupby("customer_unique_id")["order_date"].min().rename("second_date")

cust = first_orders.merge(second, on="customer_unique_id", how="left")
cust["days_to_repeat"] = (cust["second_date"] - cust["first_date"]).dt.days
cust["repeat_90"] = (cust["days_to_repeat"] <= 90).astype(int)

# Sirf wahi customers eligible jinhe poore 90 din mile
cutoff = pd.Timestamp("2018-08-29")
cust["eligible_90"] = cust["first_date"] <= cutoff - pd.Timedelta(days=90)

# Delivery features
cust["delay_days"] = (cust["delivered_ts"] - cust["est_ts"]).dt.total_seconds() / 86400
cust["is_late"] = (cust["delay_days"] > 0).astype(float).where(cust["delay_days"].notna())

cust.to_csv("customer_features.csv", index=False)

elig = cust[cust["eligible_90"]]
print("Total customers:", len(cust))
print("Eligible for 90-day check:", len(elig))
print("90-day repeat rate (eligible): {:.2%}".format(elig["repeat_90"].mean()))
print("Late delivery share:", round(cust["is_late"].mean(), 3))
print("Missing review score:", cust["review_score"].isna().sum())
print("Missing delay_days:", cust["delay_days"].isna().sum())

con.close()