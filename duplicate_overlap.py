import pandas as pd

df = pd.read_csv("orders.csv")

exact_mask = df.duplicated(keep="first")
repeated_id_mask = df.duplicated("order_id", keep=False)

exact_ids = set(df.loc[exact_mask, "order_id"])
repeated_ids = set(df.loc[repeated_id_mask, "order_id"])

print("Exact duplicate rows:", exact_mask.sum())
print("Repeated order IDs:", len(repeated_ids))
print("Exact duplicate IDs also in repeated IDs:",
      len(exact_ids & repeated_ids))
print("Exact duplicate IDs outside repeated IDs:",
      len(exact_ids - repeated_ids))

print("\nAUDIT COMPLETED!")