import pandas as pd
from pathlib import Path

# Load raw data
df = pd.read_csv("orders.csv")

print("Raw rows:", len(df))

# 1. Remove exact duplicate rows
df = df.drop_duplicates()

# 2. Standardize city names
city_map = {
    "blr": "Bengaluru",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

df["city"] = (
    df["city"].str.strip().str.lower().map(city_map)
)

# 3. Convert timestamps to IST
def convert_to_ist(row):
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


df["created_at_ist"] = df.apply(convert_to_ist, axis=1)

# 4. Remove repeated order IDs
df = df.drop_duplicates(subset="order_id", keep="first")

# 5. Exclude test orders
df = df[df["is_test"] == False].copy()

# 6. Separate delivered orders and refunds
delivered = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"].copy()

# Save cleaned datasets
output = Path("cleaned_data")
output.mkdir(exist_ok=True)

df.to_csv(output / "cleaned_all_orders.csv", index=False)
delivered.to_csv(output / "delivered_orders.csv", index=False)
refunds.to_csv(output / "refunds.csv", index=False)

print("\n===== CLEANING SUMMARY =====")
print("Rows after deduplication and test removal:", len(df))
print("Delivered orders:", len(delivered))
print("Refund rows:", len(refunds))
print("Unknown city values:", df["city"].isna().sum())
print("\nCleaned files saved in:", output)