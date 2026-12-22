
import pandas as pd
import duckdb
import json
from pathlib import Path

OUT = Path("cleaned_data")

# -------------------------------
# 1. LOAD DATA
# -------------------------------

orders = pd.read_csv(OUT / "delivered_orders.csv")
refunds = pd.read_csv(OUT / "refunds.csv")
assignments = pd.read_csv("experiment_assignment.csv")
raw = pd.read_csv("orders.csv")
stores = pd.read_csv("stores.csv")
rider = pd.read_csv("cost_rider_by_hour.csv")

# Convert timestamps to IST
for df in [orders, refunds]:
    df["created_at_ist"] = (
        pd.to_datetime(df["created_at_ist"], utc=True)
        .dt.tz_convert("Asia/Kolkata")
    )

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# -------------------------------
# 2. PREPARE ORDERS
# -------------------------------

orders = orders[
    orders["created_at_ist"] >= launch
].copy()

orders["hour"] = orders["created_at_ist"].dt.hour
orders["order_date"] = orders["created_at_ist"].dt.date
orders["period"] = orders["hour"].apply(
    lambda h: "Night" if h < 4 else "Day"
)

# Attach refunds to original delivered orders
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refund_map = refunds.groupby("original_order_id")["gmv"].sum()

orders["refund_gmv"] = (
    orders["order_id"].map(refund_map).fillna(0)
)

# Attach rider cost
orders = orders.merge(rider, on="hour", how="left")

# Revenue and variable costs
with open("cost_sheet.json") as f:
    costs = json.load(f)

margin_rate = costs["gross_margin_on_goods"]
packaging = costs["packaging_cost_per_order"]
night_store_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

orders["net_revenue"] = (
    margin_rate * (
        orders["gmv"] + orders["refund_gmv"]
        - orders["discount"]
    ) + orders["delivery_fee"]
)

orders["variable_cm"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - packaging
)

# -------------------------------
# 3. STORE-NIGHT COST ALLOCATION
# -------------------------------

night_stores = stores[
    stores["night_enabled"] == True
].copy()

all_data = pd.read_csv(
    OUT / "cleaned_all_orders.csv"
)

all_data["created_at_ist"] = pd.to_datetime(
    all_data["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

last_date = all_data["created_at_ist"].max().date()

calendar_dates = pd.date_range(
    launch.date(),
    last_date,
    freq="D"
).date

print("Calendar nights:", len(calendar_dates))

# Every enabled store incurs cost every calendar night
store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"],
        calendar_dates
    ],
    names=["store_id", "order_date"]
).to_frame(index=False)

store_nights["fixed_cost"] = night_store_cost

night_orders = orders[
    orders["period"] == "Night"
].copy()

# Count orders per store per night
daily_counts = (
    night_orders.groupby(["store_id", "order_date"])
    .size()
    .rename("night_orders")
    .reset_index()
)

store_nights = store_nights.merge(
    daily_counts,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["night_orders"] = (
    store_nights["night_orders"].fillna(0)
)

store_nights["cost_per_order"] = (
    store_nights["fixed_cost"]
    / store_nights["night_orders"].replace(0, float("nan"))
)

night_orders = night_orders.merge(
    store_nights[
        ["store_id", "order_date", "cost_per_order"]
    ],
    on=["store_id", "order_date"],
    how="left"
)

night_orders["store_cost"] = (
    night_orders["cost_per_order"].fillna(0)
)

orders = orders.merge(
    night_orders[["order_id", "store_cost"]],
    on="order_id",
    how="left"
)

orders["store_cost"] = orders["store_cost"].fillna(0)

orders["contribution_margin"] = (
    orders["variable_cm"] - orders["store_cost"]
)

# -------------------------------
# 4. REFUND RATE DATA
# -------------------------------

# Refunds classified by original order date and city
original_lookup = orders[
    ["order_id", "created_at_ist", "city", "period", "gmv"]
].copy()

# For refund rate, include original orders from all dates
all_delivered = pd.read_csv(OUT / "delivered_orders.csv")
all_delivered["created_at_ist"] = (
    pd.to_datetime(all_delivered["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

all_delivered["hour"] = all_delivered["created_at_ist"].dt.hour
all_delivered["period"] = all_delivered["hour"].apply(
    lambda h: "Night" if h < 4 else "Day"
)

# Use a separate original-order timestamp name
original_lookup = all_delivered[
    ["order_id", "created_at_ist", "period", "city"]
].rename(columns={
    "created_at_ist": "original_order_date",
    "period": "original_period",
    "city": "original_city"
})

refund_link = refunds.merge(
    original_lookup,
    left_on="original_order_id",
    right_on="order_id",
    how="inner"
)

refund_link = refund_link[
    refund_link["original_order_date"] >= launch
].copy()

# Use original order's day/night classification
refund_link["period"] = refund_link["original_period"]

# -------------------------------
# 5. DUCKDB TABLES
# -------------------------------

con = duckdb.connect()

con.register("orders", orders)
con.register("refund_link", refund_link)
con.register("assignments", assignments)
con.register("raw", raw)
con.register("store_nights", store_nights)

answers = []

def add_answer(question, answer, sql):
    answers.append({
        "question": question,
        "answer": str(answer),
        "sql_query": sql
    })
    print(f"\n{question}\nAnswer: {answer}")

# Q1
sql1 = """
SELECT COUNT(*) AS delivered_orders
FROM read_csv_auto('cleaned_data/delivered_orders.csv')
"""
r = con.execute(sql1).fetchone()[0]
add_answer("Q1 Delivered orders after cleaning (all weeks)", r, sql1)
# Q2
sql2 = """
SELECT city,
       ROUND(SUM(gmv + refund_gmv), 2) AS net_gmv
FROM orders
GROUP BY city
ORDER BY net_gmv DESC
"""
r = con.execute(sql2).df()
add_answer("Q2 Net GMV by city since launch", r.to_dict("records"), sql2)

# Q3
sql3 = """
SELECT ROUND(
    100.0 * COUNT(*) FILTER (WHERE period = 'Night')
    / COUNT(*), 2
) AS night_order_share_pct
FROM orders
"""
r = con.execute(sql3).fetchone()[0]
add_answer("Q3 Night order share (%) since launch", r, sql3)

# Q4
sql4 = """
SELECT period,
       ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
GROUP BY period
ORDER BY period
"""
r = con.execute(sql4).df()
add_answer("Q4 Night and day average order value", r.to_dict("records"), sql4)

# Q5
sql5 = """
SELECT period,
       ROUND(
         100.0 * COUNT(*) FILTER (
           WHERE delivered_minutes <= promised_minutes
         ) / COUNT(*), 2
       ) AS on_time_pct
FROM orders
GROUP BY period
ORDER BY period
"""
r = con.execute(sql5).df()
add_answer("Q5 On-time delivery percentage", r.to_dict("records"), sql5)

# Q6
# Q6 - Correct contribution margin including zero-order store-nights

total_night_store_cost = (
    len(night_stores) * len(calendar_dates) * night_store_cost
)

night_variable_cm = orders.loc[
    orders["period"] == "Night", "variable_cm"
].sum()

day_variable_cm = orders.loc[
    orders["period"] == "Day", "variable_cm"
].sum()

night_order_count = (orders["period"] == "Night").sum()
day_order_count = (orders["period"] == "Day").sum()

night_total_cm = night_variable_cm - total_night_store_cost
day_total_cm = day_variable_cm

q6_result = pd.DataFrame([
    {
        "period": "Day",
        "orders": day_order_count,
        "total_cm": day_total_cm,
        "cm_per_order": day_total_cm / day_order_count
    },
    {
        "period": "Night",
        "orders": night_order_count,
        "total_cm": night_total_cm,
        "cm_per_order": night_total_cm / night_order_count
    }
])

sql6 = """
SELECT period,
       SUM(variable_cm) AS variable_contribution
FROM orders
GROUP BY period
"""
add_answer(
    "Q6 Contribution margin per order",
    q6_result.round(2).to_dict("records"),
    sql6 + "\n-- Subtract all night-enabled store-night fixed costs from Night."
)

# Q7 - City with most negative night contribution margin per order

city_store_counts = (
    night_stores.groupby("city")["store_id"].nunique()
)

city_night = orders[orders["period"] == "Night"].groupby(
    "city"
).agg(
    orders=("order_id", "count"),
    variable_cm=("variable_cm", "sum")
)

city_night["fixed_store_cost"] = (
    city_store_counts * len(calendar_dates) * night_store_cost
)

city_night["total_night_cm"] = (
    city_night["variable_cm"] - city_night["fixed_store_cost"]
)

city_night["cm_per_night_order"] = (
    city_night["total_night_cm"] / city_night["orders"]
)

city_night = city_night.sort_values("cm_per_night_order")

sql7 = """
SELECT city,
       SUM(variable_cm) AS variable_cm,
       COUNT(*) AS night_orders
FROM orders
WHERE period = 'Night'
GROUP BY city
ORDER BY city
"""
add_answer(
    "Q7 City with most negative CM per night order",
    city_night.reset_index().round(2).to_dict("records"),
    sql7 + "\n-- Subtract 4 * 57 * 2300 fixed cost per city."
)
# Q8
sql8 = """
WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE period = 'Night'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    ROUND(
      100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
      / COUNT(*), 2
    ) AS night_repeat_rate_pct
FROM customer_nights
"""
r = con.execute(sql8).df()
add_answer("Q8 Night repeat rate", r.to_dict("records"), sql8)

# Q9
sql9 = """
WITH sales AS (
    SELECT period, SUM(gmv) AS gross_gmv
    FROM orders
    GROUP BY period
),
refunds AS (
    SELECT period, SUM(gmv) AS refund_gmv
    FROM refund_link
    GROUP BY period
)
SELECT sales.period,
       ROUND(sales.gross_gmv, 2) AS gross_gmv,
       ROUND(COALESCE(refunds.refund_gmv, 0), 2) AS refund_gmv,
       ROUND(
         100.0 * ABS(COALESCE(refunds.refund_gmv, 0))
         / NULLIF(sales.gross_gmv, 0), 2
       ) AS refund_rate_pct
FROM sales
LEFT JOIN refunds USING (period)
ORDER BY sales.period
"""
r = con.execute(sql9).df()
add_answer("Q9 Refund rate night and day", r.to_dict("records"), sql9)

# Q10
duplicate_rows_removed = int(raw.duplicated("order_id").sum())
sql10 = """
SELECT COUNT(*) AS extra_duplicate_order_rows
FROM (
    SELECT order_id,
           ROW_NUMBER() OVER (
             PARTITION BY order_id ORDER BY order_id
           ) AS rn
    FROM read_csv_auto('orders.csv')
)
WHERE rn > 1
"""
add_answer(
    "Q10 Duplicate order rows removed",
    duplicate_rows_removed,
    sql10
)

# Q11
utc_count = int(
    raw["created_at"].astype(str).str.endswith("Z").sum()
)
sql11 = """
SELECT COUNT(*) AS raw_utc_timestamp_rows
FROM read_csv_auto('orders.csv')
WHERE ends_with(CAST(created_at AS VARCHAR), 'Z')
"""
add_answer("Q11 Raw rows with UTC timestamps", utc_count, sql11)

# Q12
# Count night orders per assigned user
sql12 = """
WITH night_orders_per_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE period = 'Night'
    GROUP BY customer_id
),
group_results AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_orders, 0)) AS night_orders
    FROM assignments a
    LEFT JOIN night_orders_per_customer n
      ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(1.0 * night_orders / assigned_users, 4)
        AS night_orders_per_assigned_user
FROM group_results
ORDER BY experiment_group
"""
r = con.execute(sql12).df()

free = r[r["experiment_group"] == "free_delivery"]
control = r[r["experiment_group"] == "control"]

if len(free) and len(control):
    free_rate = free.iloc[0]["night_orders_per_assigned_user"]
    control_rate = control.iloc[0]["night_orders_per_assigned_user"]
    lift = (
        (free_rate - control_rate) / control_rate * 100
        if control_rate else None
    )
else:
    lift = None

add_answer(
    "Q12 Experiment night orders per assigned user and lift",
    {"groups": r.to_dict("records"), "lift_pct": lift},
    sql12
)

# -------------------------------
# 6. SAVE ANSWERS AND SQL
# -------------------------------

pd.DataFrame(answers).to_csv(
    OUT / "m3_answers.csv", index=False
)

with open(OUT / "m3_queries.sql", "w", encoding="utf-8") as f:
    for item in answers:
        f.write(f"\n-- {item['question']}\n")
        f.write(item["sql_query"] + ";\n")

store_nights.to_csv(
    OUT / "m3_store_nights.csv", index=False
)

print("\n================================")
print("M3 ANALYSIS COMPLETED")
print("Answers: cleaned_data/m3_answers.csv")
print("SQL: cleaned_data/m3_queries.sql")
print("================================")
