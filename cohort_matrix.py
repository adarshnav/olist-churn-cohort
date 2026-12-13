import sqlite3
import pandas as pd

pd.set_option("display.width", 200)
con = sqlite3.connect("olist.db")

df = pd.read_sql(open("sql/cohort_retention.sql").read(), con)
pivot = df.pivot(index="cohort_month", columns="month_number", values="customers")

# Observable window ke andar jo cells NaN hain unhe 0 karo (koi wapas nahi aaya)
# Window ke bahar ke cells NaN hi rehne do (data hi nahi hai)
last = pd.Period("2018-08")
for cm in pivot.index:
    max_obs = (last - pd.Period(cm)).n
    for m in pivot.columns:
        if m <= max_obs and pd.isna(pivot.loc[cm, m]):
            pivot.loc[cm, m] = 0

retention = pivot.divide(pivot[0], axis=0)
retention.to_csv("retention_matrix.csv")

print(pivot[0].head())
print((retention.iloc[:, :7] * 100).round(2))
con.close()
