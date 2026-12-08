# Delhi Air Quality Analysis

**Tech Stack:** Python · Pandas · Matplotlib · Seaborn · Streamlit

**Live demo:** [delhi-air-quality-analysis.streamlit.app](https://delhi-air-quality-analysis-3lxqmnuatiymxbwzrpj7ce.streamlit.app/)

An end-to-end air quality analysis project examining **PM2.5, PM10, and NO2** across 6 Delhi monitoring stations (`2021–2024`). It cleans raw sensor data, compares trends by **month, season, year, and station**, and produces line charts, a Year × Month pollution heatmap, and an interactive Streamlit dashboard.

---

## Architecture & Data Flow

```text
scripts/generate_delhi_aqi_data.py
        │  generates 4 years of daily station readings (with nulls, negative glitches & duplicates)
        ▼
data/raw/delhi_aqi_raw.csv
        │
        ▼
scripts/clean_and_analyze.py
        ├──► data/cleaned/delhi_aqi_cleaned.csv   (cleaned daily readings + Season & AQI Category)
        ├──► outputs/summary.json                 (cleaning audit + key pollution highlights)
        └──► outputs/charts/*.png                 (5 Matplotlib & Seaborn charts incl. monthly heatmap)
        │
        ▼
dashboard/app.py ──► Interactive Streamlit dashboard (filters, KPIs, heatmap & trend charts)
```

---

## Why Each Folder & File Exists

| Path | Purpose | Why it is designed this way |
| :--- | :--- | :--- |
| `scripts/generate_delhi_aqi_data.py` | Generates reproducible daily readings (`SEED = 42`) across 6 Delhi stations. | Models realistic Delhi seasonality (Nov–Jan severe spikes, Jul–Aug monsoon dip) and injects sensor faults (missing values, `-99` glitches, mixed dates, duplicates) so cleaning is verifiable. |
| `scripts/clean_and_analyze.py` | Cleans raw readings, adds CPCB seasons and PM2.5 categories, exports `summary.json`, and saves 5 charts. | Keeps cleaning and static visual generation decoupled from the interactive UI. |
| `outputs/charts/*.png` | High-res heatmap, monthly/yearly line charts, seasonal bars, and station rankings. | Ready for GitHub previews, reports, and presentations. |
| `dashboard/app.py` | Interactive Streamlit app with station, year, season, and pollutant filters. | Lets anyone explore the heatmap and trends live (and deploy to Streamlit Community Cloud). |

---

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate data, clean it, and create charts
python scripts/generate_delhi_aqi_data.py
python scripts/clean_and_analyze.py

# 4. Launch the interactive Streamlit dashboard
streamlit run dashboard/app.py
```
