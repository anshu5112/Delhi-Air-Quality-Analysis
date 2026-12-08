"""
Clean the raw Delhi Air Quality dataset (PM2.5, PM10, NO2), compute seasonal
and station-level trends, and generate Matplotlib/Seaborn charts including
a Year x Month pollution heatmap.
"""

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "delhi_aqi_raw.csv"
CLEAN_PATH = ROOT / "data" / "cleaned" / "delhi_aqi_cleaned.csv"
SUMMARY_PATH = ROOT / "outputs" / "summary.json"
CHARTS_DIR = ROOT / "outputs" / "charts"

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASON_ORDER = ["Winter", "Summer", "Monsoon", "Post-Monsoon"]


def map_season(month: int) -> str:
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5, 6):
        return "Summer"
    if month in (7, 8, 9):
        return "Monsoon"
    return "Post-Monsoon"


def pm25_category(val: float) -> str:
    if val <= 30:
        return "Good"
    if val <= 60:
        return "Satisfactory"
    if val <= 90:
        return "Moderate"
    if val <= 120:
        return "Poor"
    if val <= 250:
        return "Very Poor"
    return "Severe"


def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    raw_rows = len(df)
    df = df.drop_duplicates().copy()
    duplicates_removed = raw_rows - len(df)

    # Standardize mixed date formats
    df["Date"] = pd.to_datetime(df["Date"], format="mixed", dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date"]).copy()

    # Replace negative sensor glitches with NaN before imputation
    glitches_fixed = 0
    for col in ["PM2.5", "PM10", "NO2"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        neg_mask = df[col] < 0
        glitches_fixed += int(neg_mask.sum())
        df.loc[neg_mask, col] = np.nan

    missing_before = int(df[["PM2.5", "PM10", "NO2"]].isna().sum().sum())

    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month
    df["MonthName"] = df["Month"].map(lambda m: MONTH_NAMES[m - 1])
    df["Season"] = df["Month"].apply(map_season)

    # Impute missing readings using Station + Month median
    for col in ["PM2.5", "PM10", "NO2"]:
        med = df.groupby(["Station", "Month"])[col].transform("median")
        df[col] = df[col].fillna(med).fillna(df[col].median()).round(1)

    df["PM2.5 Category"] = df["PM2.5"].apply(pm25_category)
    df = df.sort_values(["Date", "Station"]).reset_index(drop=True)
    missing_after = int(df[["PM2.5", "PM10", "NO2"]].isna().sum().sum())

    audit = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "negative_glitches_fixed": glitches_fixed,
        "missing_values_before": missing_before,
        "missing_values_after": missing_after,
    }
    return df, audit


def generate_charts(df: pd.DataFrame) -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. Monthly PM2.5 Heatmap (Year x Month)
    pivot = df.pivot_table(index="Year", columns="Month", values="PM2.5", aggfunc="mean")
    pivot.columns = [MONTH_NAMES[m - 1] for m in pivot.columns]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlOrRd", linewidths=0.5, cbar_kws={"label": "Mean PM2.5 (µg/m³)"}, ax=ax)
    ax.set_title("Delhi Monthly PM2.5 Heatmap (Year × Month)", fontsize=13, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Year")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_monthly_pm25_heatmap.png", dpi=150)
    plt.close()

    # 2. Monthly Pollutant Line Chart (PM2.5, PM10, NO2)
    monthly = df.groupby("Month")[["PM2.5", "PM10", "NO2"]].mean()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(MONTH_NAMES, monthly["PM10"], marker="o", linewidth=2.2, label="PM10 (µg/m³)", color="#f97316")
    ax.plot(MONTH_NAMES, monthly["PM2.5"], marker="o", linewidth=2.2, label="PM2.5 (µg/m³)", color="#ef4444")
    ax.plot(MONTH_NAMES, monthly["NO2"], marker="o", linewidth=2.2, label="NO2 (µg/m³)", color="#2563eb")
    ax.set_title("Average Monthly Pollution Pattern in Delhi", fontsize=13, fontweight="bold")
    ax.set_ylabel("Concentration (µg/m³)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "02_pollutant_trends_by_month.png", dpi=150)
    plt.close()

    # 3. Seasonal Comparison
    seasonal = df.groupby("Season")[["PM2.5", "PM10", "NO2"]].mean().reindex(SEASON_ORDER)
    ax = seasonal.plot(kind="bar", figsize=(9, 5), color=["#ef4444", "#f97316", "#2563eb"])
    ax.set_title("Pollutant Levels by Season", fontsize=13, fontweight="bold")
    ax.set_ylabel("Mean Concentration (µg/m³)")
    ax.set_xlabel("")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_seasonal_comparison.png", dpi=150)
    plt.close()

    # 4. Yearly Trend (2021-2024)
    yearly = df.groupby("Year")[["PM2.5", "PM10", "NO2"]].mean()
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    for col, color in [("PM10", "#f97316"), ("PM2.5", "#ef4444"), ("NO2", "#2563eb")]:
        ax.plot(yearly.index.astype(str), yearly[col], marker="o", linewidth=2.2, label=col, color=color)
    ax.set_title("Year-over-Year Average Air Quality Trend (2021–2024)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Mean Concentration (µg/m³)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_yearly_trend.png", dpi=150)
    plt.close()

    # 5. Station Comparison (Mean PM2.5)
    station_avg = df.groupby("Station")[["PM2.5", "PM10", "NO2"]].mean().sort_values("PM2.5", ascending=False)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(x=station_avg["PM2.5"].values, y=station_avg.index, hue=station_avg.index, palette="Reds_r", legend=False, ax=ax)
    ax.set_title("Average PM2.5 by Monitoring Station", fontsize=13, fontweight="bold")
    ax.set_xlabel("Mean PM2.5 (µg/m³)")
    ax.set_ylabel("")
    for i, v in enumerate(station_avg["PM2.5"].values):
        ax.text(v + 2, i, f"{v:.1f}", va="center", fontweight="bold")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "05_station_comparison.png", dpi=150)
    plt.close()


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Raw dataset not found at {RAW_PATH}. Run generate_delhi_aqi_data.py first.")

    raw_df = pd.read_csv(RAW_PATH)
    df, audit = clean_data(raw_df)

    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)

    monthly_pm25 = df.groupby("MonthName")["PM2.5"].mean()
    worst_month = str(monthly_pm25.idxmax())
    cleanest_month = str(monthly_pm25.idxmin())
    worst_station = str(df.groupby("Station")["PM2.5"].mean().idxmax())

    summary = {
        "audit": audit,
        "highlights": {
            "mean_pm25": round(float(df["PM2.5"].mean()), 1),
            "mean_pm10": round(float(df["PM10"].mean()), 1),
            "mean_no2": round(float(df["NO2"].mean()), 1),
            "worst_month": worst_month,
            "worst_month_pm25": round(float(monthly_pm25.max()), 1),
            "cleanest_month": cleanest_month,
            "cleanest_month_pm25": round(float(monthly_pm25.min()), 1),
            "most_polluted_station": worst_station,
            "severe_days_pct": round(float((df["PM2.5"] > 250).mean() * 100.0), 1),
        },
    }
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    generate_charts(df)
    print(f"Cleaned dataset saved: {CLEAN_PATH} ({len(df):,} rows)")
    print(f"Summary saved:         {SUMMARY_PATH}")
    print(f"Charts saved in:       {CHARTS_DIR}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
