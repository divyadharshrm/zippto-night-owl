
import pandas as pd
import json

files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]

for file in files:
    print("\n" + "=" * 50)
    print("FILE:", file)

    df = pd.read_csv(file)

    print("Rows:", len(df))
    print("Columns:", df.columns.tolist())
    print("Missing values:", df.isnull().sum().sum())
    print("Duplicate rows:", df.duplicated().sum())

print("\nCOST SHEET:")
with open("cost_sheet.json", "r") as f:
    print(json.dumps(json.load(f), indent=4))

print("\nDATA INSPECTION COMPLETED!")
