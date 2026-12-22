
import pandas as pd
from pathlib import Path

DATA = Path(".")

experiment = pd.read_csv(DATA / "experiment_assignment.csv")
orders = pd.read_csv(DATA / "cleaned_data" / "delivered_orders.csv")

# Convert timestamps to IST
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

experiment["assigned_at"] = pd.to_datetime(experiment["assigned_at"])

# Keep night orders after experiment assignment
orders = orders[
    (orders["created_at_ist"] >= pd.Timestamp("2026-09-28", tz="Asia/Kolkata")) &
    (orders["created_at_ist"].dt.hour < 4)
].copy()

# Match orders with assigned customers
data = orders.merge(
    experiment,
    on="customer_id",
    how="inner"
)

# Customer-level experiment metrics
summary = data.groupby("experiment_group").agg(
    night_orders=("order_id", "count"),
    converted_customers=("customer_id", "nunique"),
    total_gmv=("gmv", "sum")
).reset_index()

# Include all assigned users, including those with zero orders
users = experiment.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique")
).reset_index()

summary = users.merge(summary, on="experiment_group", how="left")
summary[["night_orders", "converted_customers", "total_gmv"]] = (
    summary[["night_orders", "converted_customers", "total_gmv"]].fillna(0)
)

summary["conversion_pct"] = (
    summary["converted_customers"] / summary["assigned_users"] * 100
)

summary["orders_per_user"] = (
    summary["night_orders"] / summary["assigned_users"]
)

summary["average_order_value"] = (
    summary["total_gmv"] / summary["night_orders"]
)

print("\nM4 EXPERIMENT PERFORMANCE")
print(summary.round(2).to_string(index=False))

# Calculate percentage lift
control = summary.loc[
    summary["experiment_group"] == "control", "orders_per_user"
].iloc[0]

treatment = summary.loc[
    summary["experiment_group"] == "free_delivery", "orders_per_user"
].iloc[0]

lift = ((treatment - control) / control) * 100

print(f"\nNight orders per user lift: {lift:.2f}%")

import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep

# Count night orders for every assigned customer
customer_orders = (
    data.groupby("customer_id")
    .size()
    .rename("night_orders")
)

user_level = experiment.merge(
    customer_orders,
    on="customer_id",
    how="left"
)

user_level["night_orders"] = user_level["night_orders"].fillna(0)

control_data = user_level[
    user_level["experiment_group"] == "control"
]

treatment_data = user_level[
    user_level["experiment_group"] == "free_delivery"
]

# 1. Welch's t-test: orders per assigned user
control_values = control_data["night_orders"]
treatment_values = treatment_data["night_orders"]

t_stat, p_value_orders = stats.ttest_ind(
    treatment_values,
    control_values,
    equal_var=False
)

# Confidence interval for difference in average orders per user
difference = treatment_values.mean() - control_values.mean()

n1 = len(treatment_values)
n0 = len(control_values)

var1 = treatment_values.var(ddof=1)
var0 = control_values.var(ddof=1)

se = np.sqrt(var1 / n1 + var0 / n0)

df = (var1 / n1 + var0 / n0) ** 2 / (
    (var1 / n1) ** 2 / (n1 - 1) +
    (var0 / n0) ** 2 / (n0 - 1)
)

critical = stats.t.ppf(0.975, df)

lower = difference - critical * se
upper = difference + critical * se

# 2. Conversion rate significance test
control_converted = (control_values > 0).sum()
treatment_converted = (treatment_values > 0).sum()

successes = np.array([
    treatment_converted,
    control_converted
])

sample_sizes = np.array([
    n1,
    n0
])

z_stat, p_value_conversion = proportions_ztest(
    successes,
    sample_sizes
)

conversion_ci = confint_proportions_2indep(
    treatment_converted,
    n1,
    control_converted,
    n0,
    method="newcomb"
)

print("\nM4 STATISTICAL SIGNIFICANCE")
print("--------------------------------")
print(f"Orders/user difference: {difference:.4f}")
print(f"95% CI: ({lower:.4f}, {upper:.4f})")
print(f"Orders/user p-value: {p_value_orders:.6f}")

print(f"\nConversion difference: "
      f"{(treatment_converted/n1 - control_converted/n0)*100:.3f} percentage points")
print(f"Conversion 95% CI: "
      f"({conversion_ci[0]*100:.3f}, {conversion_ci[1]*100:.3f}) percentage points")
print(f"Conversion p-value: {p_value_conversion:.6f}")

print("\nCONCLUSION")
if p_value_orders < 0.05:
    print("Night orders per user: statistically significant.")
else:
    print("Night orders per user: not statistically significant.")

if p_value_conversion < 0.05:
    print("Conversion rate: statistically significant.")
else:
    print("Conversion rate: not statistically significant.")

# Inspect cost inputs for experiment margin analysis

import json

rider_costs = pd.read_csv(DATA / "cost_rider_by_hour.csv")

with open(DATA / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

print("\nRIDER COST DATA")
print(rider_costs.head(10).to_string(index=False))
print("\nRIDER COST COLUMNS:", rider_costs.columns.tolist())

print("\nCOST SHEET")
print(cost_sheet)

stores = pd.read_csv(DATA / "stores.csv")
refunds = pd.read_csv(DATA / "cleaned_data" / "refunds.csv")

print("\nSTORE DATA")
print("Columns:", stores.columns.tolist())
print(stores.head().to_string(index=False))

print("\nREFUND DATA")
print("Columns:", refunds.columns.tolist())
print(refunds.head().to_string(index=False))

# -----------------------------------------
# M4: CONTRIBUTION MARGIN BY EXPERIMENT GROUP
# -----------------------------------------

# Load all cleaned delivered orders
all_orders = pd.read_csv(
    DATA / "cleaned_data" / "delivered_orders.csv"
)

all_orders["created_at_ist"] = pd.to_datetime(
    all_orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

# Keep all night orders since experiment launch
launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

all_night = all_orders[
    (all_orders["created_at_ist"] >= launch) &
    (all_orders["created_at_ist"].dt.hour < 4)
].copy()

all_night["night_date"] = all_night["created_at_ist"].dt.date

# Link refunds to their original orders
refunds["original_order_id"] = refunds["order_id"].str.replace(
    "-R", "", regex=False
)

refund_map = refunds.groupby("original_order_id")["gmv"].sum()

all_night["refund_gmv"] = (
    all_night["order_id"].map(refund_map).fillna(0)
)

# Load cost assumptions
gross_margin = cost_sheet["gross_margin_on_goods"]
packaging_cost = cost_sheet["packaging_cost_per_order"]
night_store_cost = cost_sheet[
    "night_store_cost_per_store_per_night_inr"
]

# Rider costs
all_night["hour"] = all_night["created_at_ist"].dt.hour

all_night = all_night.merge(
    rider_costs,
    on="hour",
    how="left"
)

# Calculate variable contribution margin
all_night["net_revenue"] = (
    gross_margin *
    (all_night["gmv"] + all_night["refund_gmv"] - all_night["discount"])
    + all_night["delivery_fee"]
)

all_night["variable_cm"] = (
    all_night["net_revenue"]
    - all_night["rider_cost_per_order"]
    - packaging_cost
)

# Allocate fixed store cost across ALL night orders
night_stores = stores[
    stores["night_enabled"] == True
][["store_id"]]

# Keep ALL night orders, including non-night-enabled stores
all_night = all_night.merge(
    night_stores.assign(night_enabled=True),
    on="store_id",
    how="left"
)

all_night["night_enabled"] = (
    all_night["night_enabled"].fillna(False)
)

# Count orders only within night-enabled store-nights
store_night_counts = all_night[
    all_night["night_enabled"]
].groupby(
    ["store_id", "night_date"]
)["order_id"].transform("count")

all_night["allocated_store_cost"] = 0.0

all_night.loc[
    all_night["night_enabled"],
    "allocated_store_cost"
] = night_store_cost / store_night_counts

all_night["contribution_margin"] = (
    all_night["variable_cm"] -
    all_night["allocated_store_cost"]
)

store_night_counts = all_night.groupby(
    ["store_id", "night_date"]
)["order_id"].transform("count")

all_night["allocated_store_cost"] = (
    night_store_cost / store_night_counts
)

all_night["contribution_margin"] = (
    all_night["variable_cm"] -
    all_night["allocated_store_cost"]
)

# Match experiment groups
experiment_margin = all_night.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

# Group-level results
margin_summary = experiment_margin.groupby(
    "experiment_group"
).agg(
    night_orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    variable_cm=("variable_cm", "sum"),
    store_cost=("allocated_store_cost", "sum"),
    total_contribution_margin=("contribution_margin", "sum")
).reset_index()

margin_summary["cm_per_order"] = (
    margin_summary["total_contribution_margin"] /
    margin_summary["night_orders"]
)

margin_summary["cm_per_user"] = (
    margin_summary["total_contribution_margin"] /
    margin_summary["experiment_group"].map(
        experiment.groupby("experiment_group")["customer_id"].nunique()
    )
)

print("\nM4 CONTRIBUTION MARGIN BY EXPERIMENT GROUP")
print(margin_summary.round(2).to_string(index=False))

margin_summary.to_csv(
    DATA / "cleaned_data" / "m4_margin_summary.csv",
    index=False
)

print("\nSaved: cleaned_data/m4_margin_summary.csv")

# Validate fixed store cost allocation

total_fixed_cost = (
    stores["night_enabled"].sum()
    * 57
    * night_store_cost
)

allocated_cost = all_night["allocated_store_cost"].sum()

print("\nSTORE COST VALIDATION")
print("Expected fixed store cost:", total_fixed_cost)
print("Allocated store cost:", round(allocated_cost, 2))
print("Unallocated cost:", round(total_fixed_cost - allocated_cost, 2))

# Check store-nights with zero orders
all_data = pd.read_csv(
    DATA / "cleaned_data" / "cleaned_all_orders.csv"
)

all_data["created_at_ist"] = pd.to_datetime(
    all_data["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

last_date = all_data["created_at_ist"].max().date()

calendar_dates = pd.date_range(
    "2026-09-28",
    last_date,
    freq="D"
).date

print("Correct calendar nights:", len(calendar_dates))

expected_store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"].unique(),
        calendar_dates
    ],
    names=["store_id", "night_date"]
)

actual_store_nights = pd.MultiIndex.from_frame(
    all_night[["store_id", "night_date"]].drop_duplicates()
)

zero_order_nights = expected_store_nights.difference(
    actual_store_nights
)

print("Expected store-nights:", len(expected_store_nights))
print("Store-nights with orders:", len(actual_store_nights))
print("Store-nights without orders:", len(zero_order_nights))

# Allocate zero-order store-night overhead proportionally

zero_order_cost = (
    len(zero_order_nights) * night_store_cost
)

group_order_counts = experiment_margin.groupby(
    "experiment_group"
)["order_id"].count()

total_experiment_orders = group_order_counts.sum()

zero_cost_allocation = (
    group_order_counts / total_experiment_orders
) * zero_order_cost

margin_summary["zero_night_cost"] = (
    margin_summary["experiment_group"]
    .map(zero_cost_allocation)
    .fillna(0)
)

margin_summary["corrected_store_cost"] = (
    margin_summary["store_cost"] +
    margin_summary["zero_night_cost"]
)

margin_summary["corrected_total_cm"] = (
    margin_summary["variable_cm"] -
    margin_summary["corrected_store_cost"]
)

margin_summary["corrected_cm_per_order"] = (
    margin_summary["corrected_total_cm"] /
    margin_summary["night_orders"]
)

margin_summary["corrected_cm_per_user"] = (
    margin_summary["corrected_total_cm"] /
    margin_summary["experiment_group"].map(
        experiment.groupby("experiment_group")["customer_id"].nunique()
    )
)

print("\nCORRECTED M4 CONTRIBUTION MARGIN")
print(
    margin_summary[
        [
            "experiment_group",
            "night_orders",
            "corrected_store_cost",
            "corrected_total_cm",
            "corrected_cm_per_order",
            "corrected_cm_per_user"
        ]
    ].round(2).to_string(index=False)
)

print(
    "\nTotal allocated store cost:",
    round(margin_summary["corrected_store_cost"].sum(), 2)
)

# -----------------------------------------
# WEEKLY NOVELTY EFFECT ANALYSIS
# -----------------------------------------

# Create week starting dates
all_night["week_start"] = (
    all_night["created_at_ist"]
    .dt.tz_localize(None)
    .dt.to_period("W")
    .dt.start_time
)

# Count night orders by week and experiment group
weekly = all_night.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

weekly_summary = weekly.groupby(
    ["week_start", "experiment_group"]
).agg(
    night_orders=("order_id", "count"),
    active_customers=("customer_id", "nunique")
).reset_index()

# Add assigned-user denominator
assigned_users = experiment.groupby(
    "experiment_group"
)["customer_id"].nunique()

weekly_summary["assigned_users"] = (
    weekly_summary["experiment_group"].map(assigned_users)
)

weekly_summary["orders_per_user"] = (
    weekly_summary["night_orders"] /
    weekly_summary["assigned_users"]
)

# Compare weekly treatment and control
weekly_pivot = weekly_summary.pivot(
    index="week_start",
    columns="experiment_group",
    values="orders_per_user"
).fillna(0)

weekly_pivot["lift_pct"] = (
    (weekly_pivot["free_delivery"] - weekly_pivot["control"])
    / weekly_pivot["control"] * 100
)

print("\nWEEKLY NOVELTY EFFECT")
print(weekly_pivot.round(4).to_string())

weekly_pivot.to_csv(
    DATA / "cleaned_data" / "m4_weekly_novelty.csv"
)

print("\nSaved: cleaned_data/m4_weekly_novelty.csv")
customers = pd.read_csv(DATA / "customers.csv")

print("\nCUSTOMER DATA")
print("Shape:", customers.shape)
print("Columns:", customers.columns.tolist())
print(customers.head().to_string(index=False))

# -----------------------------------------
# M4: RANDOMIZATION BALANCE CHECK
# -----------------------------------------

# Merge customer details with experiment assignment
balance = experiment.merge(
    customers,
    on="customer_id",
    how="left"
)

balance["signup_date"] = pd.to_datetime(balance["signup_date"])

# Calculate customer tenure at assignment
balance["assigned_at"] = pd.to_datetime(balance["assigned_at"])

balance["customer_tenure_days"] = (
    balance["assigned_at"] - balance["signup_date"]
).dt.days

print("\nCUSTOMER BALANCE BY EXPERIMENT GROUP")

# City distribution
city_balance = pd.crosstab(
    balance["city"],
    balance["experiment_group"],
    normalize="columns"
) * 100

print("\nCITY DISTRIBUTION (%)")
print(city_balance.round(2).to_string())

# Customer tenure distribution
tenure_balance = balance.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    average_tenure_days=("customer_tenure_days", "mean"),
    median_tenure_days=("customer_tenure_days", "median")
)

print("\nCUSTOMER TENURE")
print(tenure_balance.round(2).to_string())

# Save balance results
city_balance.to_csv(
    DATA / "cleaned_data" / "m4_city_balance.csv"
)

tenure_balance.to_csv(
    DATA / "cleaned_data" / "m4_tenure_balance.csv"
)

print("\nSaved randomization balance reports.")
# Verify orders from night-enabled and non-night-enabled stores

store_check = all_night.groupby("night_enabled").agg(
    night_orders=("order_id", "count"),
    total_variable_cm=("variable_cm", "sum")
).reset_index()

print("\nNIGHT ORDERS BY STORE TYPE")
print(store_check.to_string(index=False))

print(
    "\nTotal night orders:",
    len(all_night)
)

print(
    "Night-enabled orders:",
    all_night["night_enabled"].sum()
)

print(
    "Non-night-enabled orders:",
    (~all_night["night_enabled"]).sum()
)