# significance_test.py
import math
import pandas as pd

df = pd.read_csv("customer_features.csv")

def to_bool(s):
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0"])

df["eligible_90"] = to_bool(df["eligible_90"])
df["repeat_90"] = to_bool(df["repeat_90"]).astype(int)

d = df[df["eligible_90"]].copy()

# ---------- sanity checks (README se match hone chahiye) ----------
print("Eligible customers:", len(d), "(expected 75,387)")
print("Repeaters:", d["repeat_90"].sum(), "(expected 978)")
print(f"Repeat rate: {d['repeat_90'].mean():.2%} (expected 1.30%)")
print("Missing is_late among eligible:", d["is_late"].isna().sum())
print("Missing review_score among eligible:", d["review_score"].isna().sum())
print()

# ---------- helpers ----------
def ztest(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se
    p = math.erfc(abs(z) / math.sqrt(2))   # two-sided
    return p1, p2, z, p

def wilson_ci(x, n, z=1.96):
    p = x / n
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centre - half, centre + half

# ---------- 1) overall 95% CI ----------
x, n = d["repeat_90"].sum(), len(d)
lo, hi = wilson_ci(x, n)
print(f"Overall 90-day repeat rate: {x}/{n} = {x/n:.2%}, 95% CI {lo:.2%} to {hi:.2%}")
print()

# ---------- 2) late vs on-time ----------
dl = d.dropna(subset=["is_late"])
late = dl[dl["is_late"] == 1]["repeat_90"]
ontime = dl[dl["is_late"] == 0]["repeat_90"]
p1, p2, z, p = ztest(late.sum(), len(late), ontime.sum(), len(ontime))
print("LATE vs ON-TIME")
print(f"  late share of eligible: {len(late)/len(dl):.1%}  (README says 8.8%)")
print(f"  late:    {late.sum()}/{len(late)} = {p1:.2%}")
print(f"  on-time: {ontime.sum()}/{len(ontime)} = {p2:.2%}")
print(f"  z = {z:.2f}, two-sided p = {p:.3f}")
print()

# ---------- 3) review 1-2 star vs 4-5 star ----------
dr = d.dropna(subset=["review_score"])
low = dr[dr["review_score"] <= 2]["repeat_90"]
high = dr[dr["review_score"] >= 4]["repeat_90"]
p1, p2, z, p = ztest(low.sum(), len(low), high.sum(), len(high))
print("REVIEW: 1-2 star vs 4-5 star")
print(f"  4-5 star share of eligible: {len(high)/len(dr):.1%}  (README says 77%)")
print(f"  1-2 star: {low.sum()}/{len(low)} = {p1:.2%}")
print(f"  4-5 star: {high.sum()}/{len(high)} = {p2:.2%}")
print(f"  z = {z:.2f}, two-sided p ={p:.3f}")