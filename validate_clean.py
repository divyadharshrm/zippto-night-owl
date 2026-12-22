import pandas as pd

folder = "cleaned_data"

all_orders = pd.read_csv(f"{folder}/cleaned_all_orders.csv")
delivered = pd.read_csv(f"{folder}/delivered_orders.csv")
refunds = pd.read_csv(f"{folder}/refunds.csv")

print("===== CLEANED DATA VALIDATION =====")

# 1. Check duplicate order IDs
print("\nDuplicate order IDs:",
      all_orders["order_id"].duplicated().sum())

# 2. Check test orders
print("Test orders remaining:",
      all_orders["is_test"].sum())

# 3. Check statuses
print("\nOrder status counts:")
print(all_orders["status"].value_counts())

# 4. Check refund links
refund_base_ids = refunds["order_id"].astype(str).str.replace(
    r"-R$", "", regex=True
)
delivered_ids = set(delivered["order_id"].astype(str))

print("\nRefund rows:", len(refunds))
print("Refunds linked to delivered orders:",
      refund_base_ids.isin(delivered_ids).sum())
print("Refunds without delivered order link:",
      (~refund_base_ids.isin(delivered_ids)).sum())

# 5. Check timestamp range
all_orders["created_at_ist"] = pd.to_datetime(
    all_orders["created_at_ist"], utc=True
)

print("\nDate range:")
print("Start:", all_orders["created_at_ist"].min())
print("End:", all_orders["created_at_ist"].max())

# 6. Check city values
print("\nCity values:")
print(sorted(all_orders["city"].dropna().unique()))

print("\nVALIDATION COMPLETED!")