"""
Interactive Delhi Air Quality Analysis Dashboard (Streamlit).
Run with: streamlit run dashboard/app.py
"""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

st.set_page_config(page_title="Delhi Air Quality Analysis", page_icon="🌫️", layout="wide")

ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = ROOT / "data" / "cleaned" / "delhi_aqi_cleaned.csv"
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASON_ORDER = ["Winter", "Summer", "Monsoon", "Post-Monsoon"]


@st.cache_data
def load_data() -> pd.DataFrame:
    return pd.read_csv(CLEAN_PATH, parse_dates=["Date"])


def main() -> None:
    st.title("Delhi Air Quality Analysis (PM2.5 · PM10 · NO2)")
    st.caption("Compare pollution trends by month, season, year, and monitoring station")

    if not CLEAN_PATH.exists():
        st.error("Run `python scripts/generate_delhi_aqi_data.py` and `python scripts/clean_and_analyze.py` first.")
        return

    df = load_data()

    st.sidebar.header("Filters")
    pollutant = st.sidebar.selectbox("Primary Pollutant", ["PM2.5", "PM10", "NO2"])
    stations = st.sidebar.multiselect("Monitoring Stations", sorted(df["Station"].unique()), default=sorted(df["Station"].unique()))
    years = st.sidebar.multiselect("Years", sorted(df["Year"].unique()), default=sorted(df["Year"].unique()))
    seasons = st.sidebar.multiselect("Seasons", SEASON_ORDER, default=SEASON_ORDER)

    filtered = df[
        df["Station"].isin(stations)
        & df["Year"].isin(years)
        & df["Season"].isin(seasons)
    ]

    if filtered.empty:
        st.warning("No readings match the selected filters.")
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Avg PM2.5", f"{filtered['PM2.5'].mean():.1f} µg/m³")
    k2.metric("Avg PM10", f"{filtered['PM10'].mean():.1f} µg/m³")
    k3.metric("Avg NO2", f"{filtered['NO2'].mean():.1f} µg/m³")
    k4.metric("Severe PM2.5 Days (>250)", f"{(filtered['PM2.5'] > 250).mean() * 100:.1f}%")

    st.divider()

    st.subheader(f"Monthly {pollutant} Heatmap (Year × Month)")
    pivot = filtered.pivot_table(index="Year", columns="Month", values=pollutant, aggfunc="mean")
    pivot.columns = [MONTH_NAMES[m - 1] for m in pivot.columns]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlOrRd", linewidths=0.5, ax=ax)
    ax.set_xlabel("")
    st.pyplot(fig)
    plt.close(fig)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Monthly Trend (PM2.5, PM10, NO2)")
        m_df = filtered.groupby("Month")[["PM2.5", "PM10", "NO2"]].mean()
        m_df.index = [MONTH_NAMES[m - 1] for m in m_df.index]
        st.line_chart(m_df)
    with c2:
        st.subheader(f"Average {pollutant} by Station")
        st.bar_chart(filtered.groupby("Station")[pollutant].mean().sort_values(ascending=False))

    st.subheader(f"Seasonal {pollutant} Comparison")
    s_df = filtered.groupby("Season")[pollutant].mean().reindex([s for s in SEASON_ORDER if s in filtered["Season"].unique()])
    st.bar_chart(s_df)


if __name__ == "__main__":
    main()
