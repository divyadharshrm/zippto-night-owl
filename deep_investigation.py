
import pandas as pd

df = pd.read_csv("orders.csv")

# UTC investigation
df["has_utc_marker"] = df["created_at"].astype(str).str.endswith("Z")

print("\n===== UTC COUNTS =====")
print(df["has_utc_marker"].value_counts())

print("\n===== SOURCE VS UTC =====")
print(pd.crosstab(df["source_system"], df["has_utc_marker"]))

# Duplicate investigation
duplicate_ids = df[df.duplicated("order_id", keep=False)]

print("\n===== DUPLICATE IDs =====")
print("Repeated ID rows:", len(duplicate_ids))
print("Unique repeated IDs:", duplicate_ids["order_id"].nunique())

print(duplicate_ids.sort_values("order_id").head(15).to_string(index=False))

# Status and GMV
print("\n===== STATUS VS GMV =====")
print(df.groupby("status")["gmv"].agg(["count", "sum", "min", "max"]))

# Missing delivery time
print("\n===== MISSING DELIVERY TIME =====")
print(df.groupby("status")["delivered_minutes"].apply(lambda x: x.isna().sum()))

# Cities
print("\n===== CITY VALUES =====")
print(sorted(df["city"].dropna().unique()))

# Negative GMV
print("\n===== NEGATIVE GMV =====")
print(df[df["gmv"] < 0][
    ["order_id", "status", "gmv", "discount"]
].head(15).to_string(index=False))

print("\nDEEP INVESTIGATION COMPLETED!")
