import sqlite3
import pandas as pd
from pathlib import Path

con = sqlite3.connect("olist.db")

for f in sorted(Path("data/raw").glob("*.csv")):
    table = f.stem.replace("olist_", "").replace("_dataset", "")
    df = pd.read_csv(f)
    df.to_sql(table, con, if_exists="replace", index=False)
    print(f"{table}: {len(df)} rows loaded")

print()
print(pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", con))
con.close()