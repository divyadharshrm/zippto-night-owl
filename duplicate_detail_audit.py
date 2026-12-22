import pandas as pd

df = pd.read_csv("orders.csv")

# 1. Exact duplicate rows
exact_duplicates = df.duplicated().sum()

# 2. Repeated order IDs
repeated = df[df.duplicated("order_id", keep=False)].copy()
groups = repeated.groupby("order_id")

print("\n===== DETAILED DUPLICATE AUDIT =====")
print("Raw rows:", len(df))
print("Exact duplicate rows:", exact_duplicates)
print("Repeated order IDs:", groups.ngroups)
print("Rows belonging to repeated IDs:", len(repeated))
print("Extra rows from repeated IDs:", len(repeated) - groups.ngroups)

# 3. Number of rows per repeated order ID
print("\nRepeated ID group sizes:")
print(groups.size().value_counts().sort_index())

# 4. Source-system combinations
print("\nSource system combinations:")
print(groups["source_system"].agg(lambda x: " + ".join(sorted(set(x)))).value_counts())

# 5. City variations within repeated IDs
city_variations = groups["city"].nunique()
print("\nRepeated IDs with different city spellings:",
      (city_variations > 1).sum())

# 6. Check timestamp equivalence after converting to IST
def to_ist(row):
    ts = pd.Timestamp(row["created_at"])

    if row["source_system"] == "legacy_pos":
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        else:
            ts = ts.tz_convert("UTC")
        return ts.tz_convert("Asia/Kolkata")

    if ts.tzinfo is None:
        return ts.tz_localize("Asia/Kolkata")

    return ts.tz_convert("Asia/Kolkata")


repeated["created_at_ist"] = repeated.apply(to_ist, axis=1)
timestamp_matches = groups["created_at_ist"].nunique()

print("\nRepeated IDs with matching IST timestamps:",
      (timestamp_matches == 1).sum())
print("Repeated IDs with different IST timestamps:",
      (timestamp_matches > 1).sum())

print("\nAUDIT COMPLETED!")