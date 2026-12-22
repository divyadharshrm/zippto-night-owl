
import pandas as pd

df = pd.read_csv("orders.csv")

dup = df[df.duplicated("order_id", keep=False)].copy()

compare_cols = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

checks = dup.groupby("order_id")[compare_cols].nunique(
    dropna=False
)

mismatches = checks[(checks > 1).any(axis=1)]

print("\n===== DUPLICATE AUDIT =====")
print("Repeated order IDs:", len(checks))
print("Matching order IDs:", len(checks) - len(mismatches))
print("Mismatched order IDs:", len(mismatches))

if len(mismatches) > 0:
    bad_ids = mismatches.index
    print(dup[dup["order_id"].isin(bad_ids)].to_string(index=False))
else:
    print("No business-field mismatches found.")

print("\nAUDIT COMPLETED!")
