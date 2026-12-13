import sqlite3
import pandas as pd

con = sqlite3.connect("olist.db")

query = """
WITH cust_orders AS (
  SELECT c.customer_unique_id,
         o.order_purchase_timestamp AS ts,
         ROW_NUMBER() OVER (
           PARTITION BY c.customer_unique_id
           ORDER BY o.order_purchase_timestamp
         ) AS rn
  FROM orders o
  JOIN customers c ON o.customer_id = c.customer_id
  WHERE o.order_status = 'delivered'
)
SELECT customer_unique_id,
       MIN(CASE WHEN rn = 1 THEN ts END) AS first_ts,
       MIN(CASE WHEN rn = 2 THEN ts END) AS second_ts
FROM cust_orders
GROUP BY customer_unique_id
"""

df = pd.read_sql(query, con, parse_dates=["first_ts", "second_ts"])
df["days"] = (df["second_ts"] - df["first_ts"]).dt.days
cutoff = df[["first_ts", "second_ts"]].max().max()

print("Data cutoff:", cutoff)

print("\n--- Cohort sizes (first order month) ---")
print(df.groupby(df["first_ts"].dt.to_period("M")).size())

print("\n--- Days to 2nd order (repeaters only) ---")
print(df["days"].describe(percentiles=[0.25, 0.5, 0.75, 0.9]))

print("\n--- Repeat rate within N days (eligible customers only) ---")
for w in [30, 60, 90, 180, 365]:
    elig = df[df["first_ts"] <= cutoff - pd.Timedelta(days=w)]
    rate = (elig["days"] <= w).mean()
    print(f"{w:>3} days: eligible={len(elig):>6}, repeat rate={rate:.2%}")

con.close()


df["days_cal"] = (df["second_ts"].dt.normalize() - df["first_ts"].dt.normalize()).dt.days
print("\n--- Same-day check ---")
print("Repeaters:", df["days_cal"].notna().sum())
print("Same-day 2nd orders:", (df["days_cal"] == 0).sum())

for w in [90, 180]:
    elig = df[df["first_ts"] <= cutoff - pd.Timedelta(days=w)]
    rate = ((elig["days_cal"] >= 1) & (elig["days_cal"] <= w)).mean()
    print(f"{w} days (excluding same-day): repeat rate={rate:.2%}")