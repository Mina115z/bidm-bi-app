"""
Generates a clean, realistic Egypt Retail sales dataset for the BIDM Assignment 3
Executive BI Dashboard. Saved to data/egypt_retail_sales.csv
"""
import numpy as np
import pandas as pd

np.random.seed(42)

branches = ["Cairo", "Giza", "Alexandria", "Mansoura", "Tanta"]
categories = ["Electronics", "Home Appliances", "Fashion", "Beauty", "Groceries"]
channels = ["In-Store", "Online", "Marketplace"]

# Relative demand/price weighting per branch & category to make the data feel real
branch_weight = {"Cairo": 1.35, "Giza": 1.05, "Alexandria": 1.0, "Mansoura": 0.72, "Tanta": 0.63}
category_base_price = {
    "Electronics": 4200, "Home Appliances": 2600, "Fashion": 650,
    "Beauty": 420, "Groceries": 180
}
category_weight = {"Electronics": 1.0, "Home Appliances": 0.85, "Fashion": 0.95, "Beauty": 0.8, "Groceries": 1.1}
channel_weight = {"In-Store": 1.0, "Online": 0.8, "Marketplace": 0.55}

dates = pd.date_range("2025-01-01", "2026-11-30", freq="D")

rows = []
for d in dates:
    # mild seasonality: Ramadan-like spring bump + Nov/Dec bump (White Friday / year-end)
    month = d.month
    seasonal = 1.0
    if month in (3, 4):
        seasonal = 1.22
    elif month in (11, 12):
        seasonal = 1.30
    elif month in (6, 7):
        seasonal = 0.92

    weekday_boost = 1.15 if d.weekday() in (4, 5) else 1.0  # Fri/Sat weekend in Egypt

    for branch in branches:
        for category in categories:
            for channel in channels:
                base_orders = np.random.poisson(
                    lam=max(
                        0.6,
                        3.2 * branch_weight[branch] * category_weight[category]
                        * channel_weight[channel] * seasonal * weekday_boost
                    )
                )
                if base_orders == 0:
                    continue
                unit_price = category_base_price[category] * np.random.normal(1.0, 0.08)
                unit_price = max(unit_price, 20)
                units = np.random.randint(1, 4, size=base_orders).sum()
                revenue = unit_price * units / max(base_orders, 1) * base_orders
                revenue *= np.random.normal(1.0, 0.05)

                # Inject a deliberate Giza x Electronics underperformance pocket (Q1 2026)
                # so the dashboard's "Giza warning" from Section 5 slides is reproducible
                if branch == "Giza" and category == "Electronics" and pd.Timestamp("2026-01-01") <= d <= pd.Timestamp("2026-03-31"):
                    revenue *= 0.58
                    units = max(1, int(units * 0.6))

                cost_ratio = {
                    "Electronics": 0.74, "Home Appliances": 0.71, "Fashion": 0.55,
                    "Beauty": 0.5, "Groceries": 0.8
                }[category]
                cost = revenue * cost_ratio * np.random.normal(1.0, 0.03)

                rows.append({
                    "Date": d.date().isoformat(),
                    "Branch": branch,
                    "Category": category,
                    "Channel": channel,
                    "Units_Sold": int(units),
                    "Revenue_EGP": round(float(revenue), 2),
                    "Cost_EGP": round(float(cost), 2),
                })

df = pd.DataFrame(rows)
df["Profit_EGP"] = (df["Revenue_EGP"] - df["Cost_EGP"]).round(2)
df["Profit_Margin_Pct"] = (df["Profit_EGP"] / df["Revenue_EGP"] * 100).round(2)
df = df.sort_values(["Date", "Branch", "Category", "Channel"]).reset_index(drop=True)

df.to_csv("data/egypt_retail_sales.csv", index=False)
print(f"Rows: {len(df):,}")
print(f"Date range: {df['Date'].min()} -> {df['Date'].max()}")
print(f"Total revenue (EGP): {df['Revenue_EGP'].sum():,.0f}")
print(df.head())
