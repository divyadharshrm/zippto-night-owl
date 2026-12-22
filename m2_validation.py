import pandas as pd

orders = pd.read_csv("cleaned_data/delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/refunds.csv")
stores = pd.read_csv("stores.csv")
all_orders = pd.read_csv("cleaned_data/cleaned_all_orders.csv")

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
refunds["created_at_ist"] = pd.to_datetime(refunds["created_at_ist"])
all_orders["created_at_ist"] = pd.to_datetime(all_orders["created_at_ist"])

# Delivered orders since launch
orders = orders[orders["created_at_ist"] >= launch].copy()

# Match refunds to original delivered orders
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refund_match = refunds.merge(
    orders[["order_id", "created_at_ist", "store_id", "city"]],
    left_on="original_order_id",
    right_on="order_id",
    how="inner"
)

print("===== M2 VALIDATION =====")
print("Delivered orders since launch:", len(orders))
print("Refund rows matched to launch-period delivered orders:", len(refund_match))
print("Refund rows not matched:", len(refunds) - len(refund_match))

# Calendar range using all cleaned records
launch_date = launch.date()
last_date = all_orders["created_at_ist"].max().date()
calendar_nights = (last_date - launch_date).days + 1

night_stores = stores[stores["night_enabled"] == True]

expected_store_nights = len(night_stores) * calendar_nights
total_fixed_cost = expected_store_nights * 2300

print("\nNight-enabled stores:", len(night_stores))
print("Calendar nights:", calendar_nights)
print("Expected store-nights:", expected_store_nights)
print("Total fixed night store cost: ₹", total_fixed_cost)

# City-wise store-night allocation
print("\nNight-enabled stores by city:")
print(night_stores.groupby("city")["store_id"].nunique())

print("\nM2 VALIDATION COMPLETED!")