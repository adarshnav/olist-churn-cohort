import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

ret = pd.read_csv("retention_matrix.csv", index_col="cohort_month")
ret.columns = ret.columns.astype(int)
ret = (ret * 100).round(2)

# Month 0 hata do aur poori khali rows (2018-08) bhi
plot_df = ret.loc[:, 1:12].dropna(how="all")

plt.figure(figsize=(14, 8))
sns.heatmap(plot_df, annot=True, fmt=".2f", cmap="Blues",
            cbar_kws={"label": "% of cohort active"})
plt.title("Olist: Monthly Repeat-Purchase Rate by Acquisition Cohort (%)")
plt.xlabel("Months since first order")
plt.ylabel("Cohort (first order month)")
plt.tight_layout()
plt.savefig("cohort_heatmap.png", dpi=150)
plt.close()