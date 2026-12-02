"""
Executive BI Dashboard — Egypt Retail
BIDM Assignment 3 — Build & Deploy Your Executive BI Dashboard

Author: Mina Emil Soliman Salih
Student ID: MIS (AR)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import statsmodels.api as sm

# --------------------------------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="Egypt Retail | Executive BI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_PATH = "data/egypt_retail_sales.csv"


# --------------------------------------------------------------------------
# DATA LOADING (cached)
# --------------------------------------------------------------------------
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Date"])
    df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    df["Quarter"] = df["Date"].dt.to_period("Q").astype(str)
    df["Year"] = df["Date"].dt.year
    return df


df_raw = load_data(DATA_PATH)

# --------------------------------------------------------------------------
# SIDEBAR — FILTERS
# --------------------------------------------------------------------------
st.sidebar.title("📊 Egypt Retail BI")
st.sidebar.caption("Executive Decision Intelligence Dashboard")
st.sidebar.markdown("---")

st.sidebar.subheader("Filters")

min_date, max_date = df_raw["Date"].min().date(), df_raw["Date"].max().date()
date_range = st.sidebar.date_input(
    "📅 Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

branch_filter = st.sidebar.multiselect(
    "🏬 Branch",
    options=sorted(df_raw["Branch"].unique()),
    default=sorted(df_raw["Branch"].unique()),
)

category_filter = st.sidebar.multiselect(
    "🏷️ Category",
    options=sorted(df_raw["Category"].unique()),
    default=sorted(df_raw["Category"].unique()),
)

channel_filter = st.sidebar.multiselect(
    "🛒 Channel",
    options=sorted(df_raw["Channel"].unique()),
    default=sorted(df_raw["Channel"].unique()),
)

st.sidebar.markdown("---")
st.sidebar.caption("Built by **Mina Emil Soliman Salih** · MIS (AR)")
st.sidebar.caption("BIDM Section 5 — Assignment 3")

# --------------------------------------------------------------------------
# APPLY FILTERS (with empty-state handling)
# --------------------------------------------------------------------------
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

mask = (
    (df_raw["Date"].dt.date >= start_date)
    & (df_raw["Date"].dt.date <= end_date)
    & (df_raw["Branch"].isin(branch_filter) if branch_filter else False)
    & (df_raw["Category"].isin(category_filter) if category_filter else False)
    & (df_raw["Channel"].isin(channel_filter) if channel_filter else False)
)
df = df_raw[mask].copy()

st.title("🧊 Egypt Retail — Executive BI Dashboard")
st.caption(
    "From OLAP cubes to live decisions — slice, dice, drill down, and act. "
    "Data auto-refreshes on every GitHub push."
)

if df.empty:
    st.warning(
        "⚠️ No data matches the current filters. "
        "Try widening the date range or selecting at least one Branch, Category, and Channel."
    )
    st.stop()

# --------------------------------------------------------------------------
# KPI METRIC CARDS (with period-over-period deltas)
# --------------------------------------------------------------------------
period_days = (end_date - start_date).days + 1
prev_start = start_date - pd.Timedelta(days=period_days)
prev_end = start_date - pd.Timedelta(days=1)

prev_mask = (
    (df_raw["Date"].dt.date >= prev_start)
    & (df_raw["Date"].dt.date <= prev_end)
    & (df_raw["Branch"].isin(branch_filter) if branch_filter else False)
    & (df_raw["Category"].isin(category_filter) if category_filter else False)
    & (df_raw["Channel"].isin(channel_filter) if channel_filter else False)
)
df_prev = df_raw[prev_mask]


def pct_delta(curr, prev):
    if prev == 0 or pd.isna(prev):
        return None
    return (curr - prev) / prev * 100


total_revenue = df["Revenue_EGP"].sum()
total_profit = df["Profit_EGP"].sum()
avg_margin = (total_profit / total_revenue * 100) if total_revenue else 0
total_units = df["Units_Sold"].sum()
total_orders = len(df)

prev_revenue = df_prev["Revenue_EGP"].sum()
prev_profit = df_prev["Profit_EGP"].sum()
prev_margin = (prev_profit / prev_revenue * 100) if prev_revenue else np.nan
prev_units = df_prev["Units_Sold"].sum()
prev_orders = len(df_prev)

k1, k2, k3, k4, k5 = st.columns(5)

k1.metric(
    "💰 Total Revenue (EGP)",
    f"{total_revenue / 1e6:,.2f}M",
    delta=(f"{pct_delta(total_revenue, prev_revenue):+.1f}% vs prev. period"
           if pct_delta(total_revenue, prev_revenue) is not None else "n/a"),
)
k2.metric(
    "📈 Total Profit (EGP)",
    f"{total_profit / 1e6:,.2f}M",
    delta=(f"{pct_delta(total_profit, prev_profit):+.1f}% vs prev. period"
           if pct_delta(total_profit, prev_profit) is not None else "n/a"),
)
k3.metric(
    "🎯 Avg. Profit Margin",
    f"{avg_margin:,.1f}%",
    delta=(f"{(avg_margin - prev_margin):+.1f} pts vs prev. period"
           if not pd.isna(prev_margin) else "n/a"),
)
k4.metric(
    "📦 Units Sold",
    f"{total_units:,.0f}",
    delta=(f"{pct_delta(total_units, prev_units):+.1f}% vs prev. period"
           if pct_delta(total_units, prev_units) is not None else "n/a"),
)
k5.metric(
    "🧾 Orders (rows)",
    f"{total_orders:,.0f}",
    delta=(f"{pct_delta(total_orders, prev_orders):+.1f}% vs prev. period"
           if pct_delta(total_orders, prev_orders) is not None else "n/a"),
)

st.markdown("---")

# --------------------------------------------------------------------------
# AUTOMATED INSIGHT CALLOUT
# --------------------------------------------------------------------------
branch_perf = df.groupby("Branch")["Revenue_EGP"].sum().sort_values(ascending=False)
category_perf = df.groupby("Category")["Profit_Margin_Pct"].mean().sort_values()

insight_bits = []
if len(branch_perf) >= 2:
    top_branch, low_branch = branch_perf.index[0], branch_perf.index[-1]
    insight_bits.append(
        f"**{top_branch}** leads revenue at **{branch_perf.iloc[0] / 1e6:,.2f}M EGP**, "
        f"while **{low_branch}** trails at **{branch_perf.iloc[-1] / 1e6:,.2f}M EGP**."
    )
if len(category_perf) >= 1:
    thin_cat = category_perf.index[0]
    insight_bits.append(
        f"**{thin_cat}** has the thinnest average margin ({category_perf.iloc[0]:.1f}%) "
        "in the current selection — worth a cost review."
    )
if pct_delta(total_revenue, prev_revenue) is not None and pct_delta(total_revenue, prev_revenue) < -5:
    insight_bits.append(
        f"⚠️ Revenue is down **{abs(pct_delta(total_revenue, prev_revenue)):.1f}%** "
        "versus the prior period of equal length — flag for review."
    )

st.info("💡 **Automated Insight**  \n" + "  \n".join(insight_bits) if insight_bits else "No notable signals in this slice.")

# --------------------------------------------------------------------------
# TABS — Trend | Comparison | Relationship & Drilldown
# --------------------------------------------------------------------------
tab1, tab2, tab3 = st.tabs(["📈 Trend", "📊 Comparison", "🔎 Relationship & Drilldown"])

# ---- TAB 1: TREND (dual-axis combo) ----
with tab1:
    st.subheader("Monthly Revenue vs. Profit Margin")
    monthly = (
        df.groupby("Month")
        .agg(Revenue_EGP=("Revenue_EGP", "sum"), Profit_EGP=("Profit_EGP", "sum"))
        .reset_index()
    )
    monthly["Margin_Pct"] = (monthly["Profit_EGP"] / monthly["Revenue_EGP"] * 100).round(2)

    fig_trend = go.Figure()
    fig_trend.add_trace(
        go.Bar(
            x=monthly["Month"], y=monthly["Revenue_EGP"] / 1e6,
            name="Revenue (M EGP)", marker_color="#3b82f6",
            hovertemplate="%{x|%b %Y}<br>Revenue: %{y:.2f}M EGP<extra></extra>",
        )
    )
    fig_trend.add_trace(
        go.Scatter(
            x=monthly["Month"], y=monthly["Margin_Pct"],
            name="Profit Margin (%)", mode="lines+markers",
            line=dict(color="#f59e0b", width=3), yaxis="y2",
            hovertemplate="%{x|%b %Y}<br>Margin: %{y:.1f}%%<extra></extra>",
        )
    )
    fig_trend.update_layout(
        yaxis=dict(title="Revenue (M EGP)"),
        yaxis2=dict(title="Profit Margin (%)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        height=460,
        margin=dict(t=30, l=10, r=10, b=10),
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    st.subheader("Daily Revenue with Trendline")
    daily = df.groupby("Date")["Revenue_EGP"].sum().reset_index()
    fig_daily = px.area(
        daily, x="Date", y="Revenue_EGP",
        labels={"Revenue_EGP": "Revenue (EGP)"},
    )
    fig_daily.update_traces(line_color="#10b981", fillcolor="rgba(16,185,129,0.15)")
    fig_daily.update_layout(height=320, margin=dict(t=10, l=10, r=10, b=10))
    st.plotly_chart(fig_daily, use_container_width=True)

# ---- TAB 2: COMPARISON (sorted horizontal bar) ----
with tab2:
    st.subheader("Revenue by Category — Ranked, Colored by Margin %")
    cat_perf = (
        df.groupby("Category")
        .agg(Revenue_EGP=("Revenue_EGP", "sum"), Profit_EGP=("Profit_EGP", "sum"))
        .reset_index()
    )
    cat_perf["Margin_Pct"] = (cat_perf["Profit_EGP"] / cat_perf["Revenue_EGP"] * 100).round(1)
    cat_perf = cat_perf.sort_values("Revenue_EGP", ascending=True)

    fig_cat = px.bar(
        cat_perf, x="Revenue_EGP", y="Category", orientation="h",
        color="Margin_Pct", color_continuous_scale="Teal",
        labels={"Revenue_EGP": "Revenue (EGP)", "Margin_Pct": "Margin (%)"},
        text=cat_perf["Revenue_EGP"].apply(lambda v: f"{v/1e6:,.2f}M"),
    )
    fig_cat.update_traces(textposition="outside")
    fig_cat.update_layout(height=420, margin=dict(t=10, l=10, r=10, b=10))
    st.plotly_chart(fig_cat, use_container_width=True)

    st.subheader("Branch Performance — Sparkline Scorecards")
    spark_cols = st.columns(len(branch_perf)) if len(branch_perf) > 0 else []
    branch_daily = df.groupby(["Branch", "Date"])["Revenue_EGP"].sum().reset_index()
    for col, branch in zip(spark_cols, branch_perf.index):
        with col:
            b_data = branch_daily[branch_daily["Branch"] == branch]
            fig_spark = go.Figure(
                go.Scatter(
                    x=b_data["Date"], y=b_data["Revenue_EGP"],
                    mode="lines", line=dict(color="#60a5fa", width=2), fill="tozeroy",
                    fillcolor="rgba(96,165,250,0.15)",
                )
            )
            fig_spark.update_layout(
                height=100, margin=dict(t=0, l=0, r=0, b=0),
                xaxis=dict(visible=False), yaxis=dict(visible=False),
                showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            )
            st.caption(f"**{branch}**")
            st.plotly_chart(fig_spark, use_container_width=True, config={"displayModeBar": False})
            st.caption(f"{branch_perf[branch] / 1e6:,.2f}M EGP")

# ---- TAB 3: RELATIONSHIP & DRILLDOWN ----
with tab3:
    st.subheader("Marketing Reach Proxy vs. Revenue (Bubble = Units Sold)")
    bubble_data = (
        df.groupby(["Branch", "Category"])
        .agg(
            Revenue_EGP=("Revenue_EGP", "sum"),
            Units_Sold=("Units_Sold", "sum"),
            Orders=("Revenue_EGP", "count"),
        )
        .reset_index()
    )
    bubble_data["Orders_Proxy"] = bubble_data["Orders"]  # proxy for reach/spend

    fig_bubble = px.scatter(
        bubble_data, x="Orders_Proxy", y="Revenue_EGP", size="Units_Sold",
        color="Branch", hover_name="Category",
        trendline="ols", trendline_scope="overall",
        labels={"Orders_Proxy": "Transactions (proxy for reach)", "Revenue_EGP": "Revenue (EGP)"},
    )
    fig_bubble.update_layout(height=460, margin=dict(t=10, l=10, r=10, b=10))
    st.plotly_chart(fig_bubble, use_container_width=True)

    st.subheader("🔎 Drilldown — Branch × Category Heat Table (MOLAP-style)")
    pivot = df.pivot_table(
        values="Revenue_EGP", index="Branch", columns="Category", aggfunc="sum", fill_value=0
    )
    st.dataframe(
        (pivot / 1e6).round(2).style.background_gradient(cmap="Blues").format("{:.2f}M"),
        use_container_width=True,
    )

    st.caption(
        "HOLAP pattern: the table above is a pre-aggregated summary cube. "
        "Select a single Branch and Category in the sidebar to drill into raw transaction rows below."
    )
    if len(branch_filter) == 1 and len(category_filter) == 1:
        st.markdown(f"**Raw rows — {branch_filter[0]} × {category_filter[0]}:**")
        st.dataframe(
            df[(df["Branch"] == branch_filter[0]) & (df["Category"] == category_filter[0])]
            .sort_values("Date", ascending=False)
            .reset_index(drop=True),
            use_container_width=True,
        )

st.markdown("---")

# --------------------------------------------------------------------------
# FILTERED DATA DOWNLOAD
# --------------------------------------------------------------------------
st.subheader("⬇️ Export Filtered Data")
csv_bytes = df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered dataset as CSV",
    data=csv_bytes,
    file_name="egypt_retail_filtered.csv",
    mime="text/csv",
)

st.caption(
    "Built for BIDM Section 5 — Assignment 3 · Author: **Mina Emil Soliman Salih** (MIS (AR)) · "
    "Data: synthetic Egypt retail sales, Jan 2025–Nov 2026."
)
