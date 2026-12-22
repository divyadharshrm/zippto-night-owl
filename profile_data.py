
import pandas as pd

df = pd.read_csv("orders.csv")

print("\n========== STATUS COUNTS ==========")
print(df["status"].value_counts(dropna=False))

print("\n========== CITY COUNTS ==========")
print(df["city"].value_counts(dropna=False))

print("\n========== SOURCE SYSTEM ==========")
print(df["source_system"].value_counts(dropna=False))

print("\n========== TEST ORDERS ==========")
print(df["is_test"].value_counts(dropna=False))

print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

print("\n========== DUPLICATE ORDER IDs ==========")
print(df.duplicated(subset=["order_id"]).sum())

print("\n========== DATE SAMPLE ==========")
print(df["created_at"].head(20))

print("\n========== DATA TYPES ==========")
print(df.dtypes)

print("\nPROFILE COMPLETED!")
