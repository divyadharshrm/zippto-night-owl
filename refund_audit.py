import pandas as pd

folder = "cleaned_data"

orders = pd.read_csv(f"{folder}/delivered_orders.csv")
refunds = pd.read_csv(f"{folder}/refunds.csv")

print("===== REFUND FINANCIAL AUDIT =====")

print("\nRefund sample:")
print(refunds[
    ["order_id", "gmv", "discount", "delivery_fee", "created_at_ist"]
].head(10).to_string(index=False))

print("\nRefund totals:")
print("Refund rows:", len(refunds))
print("Refund GMV total:", refunds["gmv"].sum())
print("Refund discount total:", refunds["discount"].sum())
print("Refund delivery fee total:", refunds["delivery_fee"].sum())

print("\nRefund GMV sign counts:")
print("Negative:", (refunds["gmv"] < 0).sum())
print("Zero:", (refunds["gmv"] == 0).sum())
print("Positive:", (refunds["gmv"] > 0).sum())

print("\nDelivered GMV total:", orders["gmv"].sum())

print("\nAUDIT COMPLETED!")