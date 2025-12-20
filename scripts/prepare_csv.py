import os
import glob
import pandas as pd

RAW_DIR = "data/raw"
OUT = "data/processed/amazon_reviews.csv"

os.makedirs("data/processed", exist_ok=True)

candidates = glob.glob(os.path.join(RAW_DIR, "*.csv"))
if not candidates:
    raise FileNotFoundError("No CSV found in data/raw")

path = max(candidates, key=lambda p: os.path.getsize(p))
print(f"Using: {path}")

df = pd.read_csv(
    path,
    header=None,
    names=["user_id", "product_id", "rating", "ts_unix"]
)

df["user_id"] = df["user_id"].astype(str)
df["product_id"] = df["product_id"].astype(str)
df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
df["ts_unix"] = pd.to_numeric(df["ts_unix"], errors="coerce")

df = df.dropna()
df["ts_unix"] = df["ts_unix"].astype(int)

df.to_csv(OUT, index=False)

print(f"Saved {len(df)} rows to {OUT}")
print(df.head())
