import pandas as pd
import json

# Load data
orders = pd.read_csv("cleaned_data/delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/refunds.csv")
stores = pd.read_csv("stores.csv")
rider = pd.read_csv("cost_rider_by_hour.csv")

# Convert timestamps
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

refunds["created_at_ist"] = pd.to_datetime(
    refunds["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Filter delivered orders since launch
orders = orders[orders["created_at_ist"] >= launch].copy()

# Match refunds to original orders
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refund_map = refunds.groupby("original_order_id")["gmv"].sum()

orders["refund_gmv"] = (
    orders["order_id"].map(refund_map).fillna(0)
)

# Night and day classification
orders["hour"] = orders["created_at_ist"].dt.hour
orders["period"] = orders["hour"].apply(
    lambda h: "Night" if h < 4 else "Day"
)

# Cost assumptions
with open("cost_sheet.json") as f:
    cost = json.load(f)

margin_rate = cost["gross_margin_on_goods"]
packaging = cost["packaging_cost_per_order"]
store_cost = cost["night_store_cost_per_store_per_night_inr"]

# Rider cost
orders = orders.merge(rider, on="hour", how="left")

# Revenue after refunds and discounts
orders["net_revenue"] = (
    margin_rate * (
        orders["gmv"] + orders["refund_gmv"] - orders["discount"]
    )
    + orders["delivery_fee"]
)

# Contribution before fixed store cost
orders["variable_cm"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - packaging
)

# Calculate all calendar nights
all_data = pd.read_csv("cleaned_data/cleaned_all_orders.csv")

all_data["created_at_ist"] = pd.to_datetime(
    all_data["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

last_date = all_data["created_at_ist"].max().date()
calendar_nights = (last_date - launch.date()).days + 1
night_stores = stores[stores["night_enabled"] == True]

total_store_cost = (
    len(night_stores) * calendar_nights * store_cost
)

# Store-level night fixed cost allocation
orders["store_cost"] = 0.0

night_mask = orders["period"] == "Night"

night_counts = (
    orders[night_mask]
    .groupby("store_id")
    .size()
)

# Charge each store's full 57-night fixed cost,
# including nights with zero orders
store_cost_total = (
    night_stores.set_index("store_id")["night_enabled"]
    .astype(float) * calendar_nights * store_cost
)

# Allocate each store's fixed cost across its night orders
orders.loc[night_mask, "store_cost"] = (
    orders.loc[night_mask, "store_id"]
    .map(store_cost_total)
    / orders.loc[night_mask, "store_id"].map(night_counts)
)

orders["contribution_margin"] = (
    orders["variable_cm"] - orders["store_cost"]
)

# Summary
summary = orders.groupby("period").agg(
    orders=("order_id", "count"),
    gross_gmv=("gmv", "sum"),
    refund_gmv=("refund_gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("variable_cm", "count"),
    contribution_margin=("contribution_margin", "sum")
)

summary["cm_per_order"] = (
    summary["contribution_margin"] / summary["orders"]
)

print("\n===== M2 FINAL UNIT ECONOMICS =====")
print(summary.round(2))

print("\nCalendar nights:", calendar_nights)
print("Night-enabled stores:", len(night_stores))
print("Expected store-nights:", len(night_stores) * calendar_nights)
print("Total night store cost:", total_store_cost)
print("Allocated night store cost:",
      round(orders["store_cost"].sum(), 2))

# Save results
orders.to_csv("cleaned_data/m2_final_orders.csv", index=False)
summary.to_csv("cleaned_data/m2_final_summary.csv")

print("\nM2 FINAL REPORT SAVED!")