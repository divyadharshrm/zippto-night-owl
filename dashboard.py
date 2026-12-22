
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="Zippto Night Owl | CFO Dashboard",
    page_icon="🌙",
    layout="wide"
)

BASE = Path(__file__).parent
DATA = BASE / "cleaned_data"

@st.cache_data
def load_data():
    orders = pd.read_csv(
    DATA / "delivered_orders.csv",
    usecols=[
        "order_id",
        "city",
        "created_at_ist",
        "gmv",
        "discount",
        "delivery_fee"
    ],
    dtype={
        "order_id": "string",
        "city": "category"
    }
)
    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"], errors="coerce"
    )
    orders["order_date"] = orders["created_at_ist"].dt.date
    orders["hour"] = orders["created_at_ist"].dt.hour
    orders["week"] = (
        orders["created_at_ist"].dt.to_period("W").astype(str)
    )
    orders["hour_band"] = orders["hour"].apply(
        lambda h: "Night (00–03)" if h in [0, 1, 2, 3] else "Day (04–23)"
    )

    delivered = orders
    delivered["net_revenue"] = (
        0.22 * (delivered["gmv"] - delivered["discount"])
        + delivered["delivery_fee"]
    )
    delivered["rider_cost"] = delivered["hour"].map(
        lambda h: 58 if h <= 3 else (42 if h in [4, 5, 22, 23] else 34)
    )
    delivered["packaging_cost"] = 7
    delivered["variable_cm"] = (
        delivered["net_revenue"]
        - delivered["rider_cost"]
        - delivered["packaging_cost"]
    )

    answers = pd.read_csv(DATA / "m3_answers.csv")
    margins = pd.read_csv(DATA / "m4_margin_summary.csv")
    weekly = pd.read_csv(DATA / "m4_weekly_novelty.csv")
    store_nights = pd.read_csv(DATA / "m3_store_nights.csv")

    return orders, delivered, answers, margins, weekly, store_nights


orders, delivered, answers, margins, weekly, store_nights = load_data()
# Allocate zero-order store-night fixed cost proportionally
unallocated_cost = 36800

total_night_orders = margins["night_orders"].sum()

margins["corrected_store_cost"] = (
    margins["store_cost"]
    + unallocated_cost * margins["night_orders"] / total_night_orders
)

margins["corrected_total_cm"] = (
    margins["variable_cm"] - margins["corrected_store_cost"]
)

margins["corrected_cm_per_order"] = (
    margins["corrected_total_cm"] / margins["night_orders"]
)
st.title("🌙 Zippto Night Owl")
st.caption("Late-night orders: growth, profitability and experiment performance")

# Sidebar filters
st.sidebar.header("Dashboard Filters")

cities = ["All"] + sorted(delivered["city"].dropna().unique().tolist())
city = st.sidebar.selectbox("City", cities)

weeks = sorted(
    delivered[delivered["created_at_ist"] >= "2026-09-28"]["week"]
    .dropna().unique().tolist()
)
selected_weeks = st.sidebar.multiselect(
    "Select weeks", weeks, default=weeks
)
hour_band = st.sidebar.selectbox(
    "Hour band",
    ["All", "Night (00–03)", "Day (04–23)"]
)
experiment_group = st.sidebar.selectbox(
    "Experiment Group",
    ["All", "control", "free_delivery"]
)
experiment_margin = margins.copy()

if experiment_group != "All":
    experiment_margin = experiment_margin[
        experiment_margin["experiment_group"] == experiment_group
    ]
filtered = delivered.copy()

if city != "All":
    filtered = filtered[filtered["city"] == city]

if selected_weeks:
    filtered = filtered[filtered["week"].isin(selected_weeks)]

if hour_band != "All":
    filtered = filtered[filtered["hour_band"] == hour_band]

# KPI calculations
night = filtered[filtered["hour"].isin([0, 1, 2, 3])]
night_share = (
    len(night) / len(filtered) * 100 if len(filtered) else 0
)
avg_night_aov = night["gmv"].mean() if len(night) else 0
avg_day_aov = (
    filtered[~filtered["hour"].isin([0, 1, 2, 3])]["gmv"].mean()
    if len(filtered[~filtered["hour"].isin([0, 1, 2, 3])]) else 0
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Delivered Orders", f"{len(filtered):,}")
k2.metric("Night Order Share", f"{night_share:.2f}%")
k3.metric("Night AOV", f"₹{avg_night_aov:,.2f}")
k4.metric("Day AOV", f"₹{avg_day_aov:,.2f}")

st.divider()

# Day vs Night performance
st.subheader("Day vs Night Performance")

performance = (
    filtered.groupby("hour_band")
    .agg(
        orders=("order_id", "count"),
        average_gmv=("gmv", "mean"),
        variable_cm=("variable_cm", "mean")
    )
    .reset_index()
)

c1, c2 = st.columns(2)

with c1:
    fig = px.bar(
        performance, x="hour_band", y="orders",
        title="Delivered Orders by Hour Band",
        text_auto=True
    )
    st.plotly_chart(fig, use_container_width=True)

with c2:
    fig = px.bar(
        performance, x="hour_band", y="average_gmv",
        title="Average Order Value",
        labels={"average_gmv": "Average GMV (₹)"}
    )
    st.plotly_chart(fig, use_container_width=True)

# City performance
st.subheader("City-wise Performance")

city_data = (
    filtered.groupby("city")
    .agg(
        delivered_orders=("order_id", "count"),
        average_gmv=("gmv", "mean"),
        variable_cm_per_order=("variable_cm", "mean")
    )
    .reset_index()
)

fig = px.bar(
    city_data, x="city", y="variable_cm_per_order",
    color="variable_cm_per_order",
    title="Variable Contribution Margin per Order by City",
    labels={"variable_cm_per_order": "Variable CM (₹)"}
)
st.plotly_chart(fig, use_container_width=True)

st.dataframe(city_data, use_container_width=True)

# Experiment analysis
st.divider()
st.subheader("Free Delivery Experiment")

m1, m2 = st.columns(2)

with m1:
    fig = px.bar(
        experiment_margin, x="experiment_group", y="corrected_cm_per_order",
        title="Fully Loaded Contribution Margin per Order",
        labels={"cm_per_order": "CM per Order (₹)"}
    )
    st.plotly_chart(fig, use_container_width=True)

with m2:
    fig = px.line(
        weekly, x="week_start",
        y="lift_pct", markers=True,
        title="Weekly Night Orders per User Lift (%)"
    )
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(experiment_margin, use_container_width=True)

# M3 answers
st.divider()
st.subheader("Business Questions — M3")
st.dataframe(answers, use_container_width=True)

# Order-level drilldown
st.divider()
st.subheader("Order-level Details")
st.caption("Filtered delivered orders")

st.dataframe(
    filtered[
        [
            "order_id", "city", "created_at_ist",
            "hour", "gmv", "discount",
            "delivery_fee", "net_revenue", "variable_cm"
        ]
    ].sort_values("created_at_ist", ascending=False).head(500),
    use_container_width=True,
    height=350
)

# Download
csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download Filtered Orders CSV",
    data=csv,
    file_name="zippto_filtered_orders.csv",
    mime="text/csv"
)

st.caption(
    "Note: City chart shows variable contribution margin before fixed night-store costs. "
    "Experiment margin includes allocated store costs as documented in M4."
)
experiment_margin = margins.copy()

if experiment_group != "All":
    experiment_margin = experiment_margin[
        experiment_margin["experiment_group"] == experiment_group
    ]