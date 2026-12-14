# phase4_window_check.py
# Compares 30/60/90/180/365-day repeat windows on customer_features.csv
# (run build_customer_table.py first). Same-day orders are excluded.
import pandas as pd

cf = pd.read_csv("customer_features.csv", parse_dates=["first_date"])
cutoff_date = pd.Timestamp("2018-08-29")

print("--- Repeat rate within N days (calendar dates, same-day orders excluded) ---")
for w in [30, 60, 90, 180, 365]:
    elig = cf[cf["first_date"] <= cutoff_date - pd.Timedelta(days=w)]
    rep = (elig["days_to_repeat"] >= 1) & (elig["days_to_repeat"] <= w)
    print(f"{w:>3} days: eligible={len(elig):>6}, repeaters={rep.sum():>4}, repeat rate={rep.mean():.2%}")