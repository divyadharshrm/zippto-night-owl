import pandas as pd

delivered = pd.read_csv("cleaned_data/delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/refunds.csv")

delivered["created_at_ist"] = pd.to_datetime(
    delivered["created_at_ist"], utc=True
)

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Create original order lookup
order_dates = dict(zip(
    delivered["order_id"],
    delivered["created_at_ist"]
))

# Link refund to original order
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refunds["original_order_date"] = refunds["original_order_id"].map(
    order_dates
)

# Classify refunds
refunds["match_category"] = "Original order missing"

refunds.loc[
    refunds["original_order_date"] < launch,
    "match_category"
] = "Original order before launch"

refunds.loc[
    refunds["original_order_date"] >= launch,
    "match_category"
] = "Original order since launch"

print("===== REFUND MATCH AUDIT =====")
print(refunds["match_category"].value_counts())

print("\nRefund GMV by category:")
print(
    refunds.groupby("match_category")["gmv"]
    .agg(["count", "sum"]).round(2)
)

print("\nUnmatched refund samples:")
print(
    refunds.loc[
        refunds["match_category"] == "Original order missing",
        ["order_id", "gmv"]
    ].head(10).to_string(index=False)
)

print("\nAUDIT COMPLETED!")