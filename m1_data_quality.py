import pandas as pd

raw = pd.read_csv("orders.csv")
clean = pd.read_csv("cleaned_data/cleaned_all_orders.csv")

# Raw data quality metrics
raw_rows = len(raw)
exact_duplicates = raw.duplicated().sum()
repeated_ids = raw["order_id"].duplicated().sum()

utc_rows = raw["created_at"].astype(str).str.endswith("Z").sum()
missing_values = raw.isna().sum()

# Cleaned data metrics
clean_rows = len(clean)
test_remaining = clean["is_test"].sum()
duplicate_remaining = clean["order_id"].duplicated().sum()

print("\n===== M1: DATA QUALITY REPORT =====")
print("Raw rows:", raw_rows)
print("Exact duplicate rows:", exact_duplicates)
print("Extra repeated order ID rows:", repeated_ids)
print("Total duplicate rows removed:", raw_rows - len(
    raw.drop_duplicates(subset="order_id")
))
print("Raw UTC timestamp rows:", utc_rows)
print("Missing values in raw data:")
print(missing_values[missing_values > 0])
print("\nCleaned rows:", clean_rows)
print("Test orders remaining:", test_remaining)
print("Duplicate order IDs remaining:", duplicate_remaining)
print("\nM1 REPORT COMPLETED!")