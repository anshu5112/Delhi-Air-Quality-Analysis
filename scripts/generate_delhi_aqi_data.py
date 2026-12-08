"""
Generate a realistic 4-year daily Delhi Air Quality dataset (2021-2024)
across 6 major CPCB monitoring stations with PM2.5, PM10, and NO2 readings.
Intentionally injects missing sensor readings, mixed date formats, negative
glitches, and duplicates so the cleaning pipeline demonstrates real-world prep.
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "delhi_aqi_raw.csv"

STATIONS = {
    "Anand Vihar": 1.28,
    "Punjabi Bagh": 1.12,
    "ITO": 1.08,
    "RK Puram": 1.00,
    "Dwarka Sector 8": 0.94,
    "Mandir Marg": 0.86,
}

# Realistic Delhi monthly PM2.5 baseline (µg/m³): severe in Nov-Jan, lowest in Jul-Aug monsoon
MONTH_PM25 = {
    1: 185, 2: 125, 3: 88, 4: 78, 5: 82, 6: 68,
    7: 44, 8: 40, 9: 52, 10: 145, 11: 245, 12: 215,
}
YEAR_FACTOR = {2021: 1.04, 2022: 1.00, 2023: 1.02, 2024: 0.97}


def format_mixed_date(dt: pd.Timestamp, rng: np.random.Generator) -> str:
    r = rng.random()
    if r < 0.78:
        return dt.strftime("%Y-%m-%d")
    if r < 0.90:
        return dt.strftime("%d/%m/%Y")
    return dt.strftime("%d-%b-%Y")


def main() -> None:
    rng = np.random.default_rng(SEED)
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)

    dates = pd.date_range("2021-01-01", "2024-12-31", freq="D")
    rows = []

    for dt in dates:
        m_base = MONTH_PM25[dt.month]
        y_fac = YEAR_FACTOR[dt.year]
        # Shared city-wide daily weather factor
        weather = rng.lognormal(0.0, 0.22)

        for station, s_fac in STATIONS.items():
            pm25 = max(8.0, m_base * y_fac * s_fac * weather * rng.normal(1.0, 0.12))
            pm10 = max(pm25 * 1.15, pm25 * rng.uniform(1.55, 2.15) + rng.normal(0, 12))
            no2 = max(10.0, (28 + 0.24 * pm25) * s_fac * rng.normal(1.0, 0.15))

            rows.append(
                {
                    "Date": format_mixed_date(dt, rng),
                    "Station": station,
                    "PM2.5": round(pm25, 1),
                    "PM10": round(pm10, 1),
                    "NO2": round(no2, 1),
                }
            )

    df = pd.DataFrame(rows)

    # Inject realistic sensor issues: missing readings (~3%), negative glitches, and duplicates
    for col in ["PM2.5", "PM10", "NO2"]:
        null_mask = rng.random(len(df)) < 0.025
        df.loc[null_mask, col] = np.nan

    glitch_idx = rng.choice(df.index, size=30, replace=False)
    df.loc[glitch_idx, "PM2.5"] = -99.0

    dup_idx = rng.choice(df.index, size=80, replace=False)
    df = pd.concat([df, df.loc[dup_idx]], ignore_index=True)
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    df.to_csv(RAW_PATH, index=False)
    print(f"Generated raw Delhi AQI dataset: {RAW_PATH} ({len(df):,} rows)")


if __name__ == "__main__":
    main()
