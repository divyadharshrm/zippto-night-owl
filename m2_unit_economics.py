import pandas as pd
import json

# Load cleaned data
orders = pd.read_csv("cleaned_data/delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/refunds.csv")
stores = pd.read_csv("stores.csv")
rider_cost = pd.read_csv("cost_rider_by_hour.csv")

# Parse timestamps
orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
refunds["created_at_ist"] = pd.to_datetime(refunds["created_at_ist"])

# Launch date
launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Filter delivered orders since launch
orders = orders[orders["created_at_ist"] >= launch].copy()

# Identify original order ID for each refund
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

# Attach refunds to original delivered orders
refund_totals = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .rename("refund_gmv")
)

orders = orders.merge(
    refund_totals,
    left_on="order_id",
    right_index=True,
    how="left"
)

orders["refund_gmv"] = orders["refund_gmv"].fillna(0)

# Night / day classification using original order time
orders["hour"] = orders["created_at_ist"].dt.hour
orders["period"] = orders["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

# Load cost assumptions
with open("cost_sheet.json") as f:
    cost = json.load(f)

gross_margin = cost["gross_margin_on_goods"]
packaging_cost = cost["packaging_cost_per_order"]
night_store_cost = cost["night_store_cost_per_store_per_night_inr"]

# Rider cost by hour
orders = orders.merge(rider_cost, on="hour", how="left")

# Revenue after discounts and refunds
orders["net_revenue"] = (
    gross_margin * (
        orders["gmv"] + orders["refund_gmv"] - orders["discount"]
    )
    + orders["delivery_fee"]
)

# Variable costs
orders["packaging_cost"] = packaging_cost
orders["contribution_before_store_cost"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
)

# Night store cost across every calendar night since launch
night_stores = stores[stores["night_enabled"] == True]
latest_date = orders["created_at_ist"].max().date()
number_of_nights = (
    latest_date - launch.date()
).days + 1

total_store_cost = (
    len(night_stores) * number_of_nights * night_store_cost
)

# Allocate fixed store cost across night orders for total CM
night_order_count = (orders["period"] == "Night").sum()
night_store_cost_per_order = (
    total_store_cost / night_order_count
    if night_order_count else 0
)

orders["contribution_margin"] = orders[
    "contribution_before_store_cost"
]

orders.loc[
    orders["period"] == "Night", "contribution_margin"
] -= night_store_cost_per_order

# Summary
summary = orders.groupby("period").agg(
    orders=("order_id", "count"),
    gross_gmv=("gmv", "sum"),
    refund_gmv=("refund_gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    contribution_margin=("contribution_margin", "sum")
)

summary["cm_per_order"] = (
    summary["contribution_margin"] / summary["orders"]
)

print("\n===== M2: UNIT ECONOMICS =====")
print(summary.round(2))

print("\nNight-enabled stores:", len(night_stores))
print("Calendar nights since launch:", number_of_nights)
print("Total night store cost:", round(total_store_cost, 2))
print("Night orders:", night_order_count)
print("Night store cost per night order:",
      round(night_store_cost_per_order, 2))

# Save output
orders.to_csv("cleaned_data/m2_order_economics.csv", index=False)
summary.to_csv("cleaned_data/m2_summary.csv")

print("\nM2 REPORT SAVED!")