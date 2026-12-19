import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from io import StringIO

# =========================================================
# MGS YIELD DASHBOARD
# Dataset columns: date, instrument, tenure, maturity,
# coupon, low, high, close, volume, daily_change
# =========================================================

st.set_page_config(
    page_title="MGS Yield Dashboard",
    page_icon="📊",
    layout="wide"
)

# ------------------------- STYLE -------------------------
st.markdown("""
<style>
    .main {background-color: #f7f9fc;}
    [data-testid="stMetric"] {
        background-color: white;
        border: 1px solid #e5eaf2;
        padding: 16px 18px;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(20, 35, 60, 0.04);
    }
    .block-container {padding-top: 1.8rem; padding-bottom: 2rem;}
    h1, h2, h3 {color: #172b4d;}
    .small-note {color: #64748b; font-size: 0.88rem;}
</style>
""", unsafe_allow_html=True)

# ---------------------- DATA LOADING --------------------
st.sidebar.title("Dashboard Settings")
uploaded_file = st.sidebar.file_uploader(
    "Upload MGS CSV file",
    type=["csv"],
    help="Upload cleaned_mgs_yields_2025_2026.csv"
)

@st.cache_data
def load_data(file_bytes):
    data = pd.read_csv(StringIO(file_bytes.decode("utf-8-sig")))

    required_columns = [
        "date", "instrument", "tenure", "close"
    ]
    missing = [col for col in required_columns if col not in data.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    # Convert date values. The uploaded dataset uses day/month/year.
    data["date"] = pd.to_datetime(
        data["date"], dayfirst=True, errors="coerce"
    )

    data["instrument"] = (
        data["instrument"].astype(str).str.strip().str.lower()
    )
    data["tenure"] = (
        data["tenure"].astype(str).str.strip().str.lower()
    )

    data["close"] = pd.to_numeric(data["close"], errors="coerce")

    # Remove rows without the key information needed for analysis.
    data = data.dropna(subset=["date", "close", "tenure"])

    # Keep MGS records only.
    data = data[data["instrument"] == "mgs"].copy()

    return data


try:
    if uploaded_file is not None:
        raw_bytes = uploaded_file.getvalue()
    else:
        # Default file: keep the CSV in the same folder as app.py.
        with open("cleaned_mgs_yields_2025_2026.csv", "rb") as f:
            raw_bytes = f.read()

    df = load_data(raw_bytes)

except FileNotFoundError:
    st.error(
        "CSV file not found. Put cleaned_mgs_yields_2025_2026.csv "
        "in the same folder as app.py, or upload it using the sidebar."
    )
    st.stop()
except Exception as error:
    st.error(f"Unable to read the dataset: {error}")
    st.stop()

if df.empty:
    st.error("No valid MGS records were found in this file.")
    st.stop()

# --------------------- PREPARE DATA ---------------------
tenure_order = ["3y", "5y", "7y", "10y"]
available_tenures = [
    t for t in tenure_order if t in df["tenure"].unique()
]

if not available_tenures:
    st.error("The dataset does not contain 3y, 5y, 7y or 10y tenure data.")
    st.stop()

yields = (
    df.pivot_table(
        index="date",
        columns="tenure",
        values="close",
        aggfunc="last"
    )
    .sort_index()
)

# ---------------------- PAGE TITLE ----------------------
st.title("Malaysian Government Securities (MGS)")
st.subheader("Yield Dashboard")
st.markdown(
    "Analysis of MGS closing yields from December 2025 to November 2026."
)

# ---------------------- DATE FILTER ---------------------
min_date = yields.index.min().date()
max_date = yields.index.max().date()

st.sidebar.markdown("---")
st.sidebar.subheader("Date Filter")
selected_dates = st.sidebar.date_input(
    "Select analysis period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date, end_date = min_date, max_date

if start_date > end_date:
    st.error("Start date must be earlier than or equal to end date.")
    st.stop()

filtered = yields.loc[
    (yields.index.date >= start_date) &
    (yields.index.date <= end_date)
].copy()

if filtered.empty:
    st.warning("There is no trading data in the selected date range.")
    st.stop()

# Tenure selector for time-series chart
st.sidebar.markdown("---")
selected_tenures = st.sidebar.multiselect(
    "Select tenures for time-series chart",
    options=available_tenures,
    default=[t for t in ["3y", "10y"] if t in available_tenures],
    format_func=lambda x: x.upper()
)
if not selected_tenures:
    st.sidebar.info("Select at least one tenure to display the time-series chart.")

# ---------------------- KPI CALCULATIONS ----------------
first_date = filtered.index.min()
last_date = filtered.index.max()

def safe_value(date, tenure):
    if tenure not in filtered.columns:
        return None
    value = filtered.loc[date, tenure]
    if pd.isna(value):
        return None
    return float(value)

start_3y = safe_value(first_date, "3y")
start_10y = safe_value(first_date, "10y")
end_3y = safe_value(last_date, "3y")
end_10y = safe_value(last_date, "10y")

start_slope = (
    start_10y - start_3y
    if start_3y is not None and start_10y is not None else None
)
end_slope = (
    end_10y - end_3y
    if end_3y is not None and end_10y is not None else None
)
slope_change_bps = (
    (end_slope - start_slope) * 100
    if start_slope is not None and end_slope is not None else None
)

# ------------------------- KPIs -------------------------
st.markdown("### Key Performance Indicators")

k1, k2, k3, k4 = st.columns(4)

latest_10y = filtered["10y"].dropna().iloc[-1] if "10y" in filtered and filtered["10y"].notna().any() else None
latest_3y = filtered["3y"].dropna().iloc[-1] if "3y" in filtered and filtered["3y"].notna().any() else None
trading_days = len(filtered)

with k1:
    st.metric(
        "Latest 3Y Yield",
        f"{latest_3y:.2f}%" if latest_3y is not None else "N/A"
    )
with k2:
    st.metric(
        "Latest 10Y Yield",
        f"{latest_10y:.2f}%" if latest_10y is not None else "N/A"
    )
with k3:
    st.metric(
        "Latest Slope (10Y − 3Y)",
        f"{end_slope:.2f}%" if end_slope is not None else "N/A"
    )
with k4:
    st.metric(
        "Slope Change",
        f"{slope_change_bps:+.0f} bps" if slope_change_bps is not None else "N/A"
    )

st.caption(
    f"Selected period: {first_date:%d %b %Y} to {last_date:%d %b %Y} "
    f"| Trading dates: {trading_days}"
)

# ---------------------- SLOPE SUMMARY -------------------
with st.expander("View start and end slope calculations"):
    c1, c2 = st.columns(2)
    with c1:
        st.write(f"**Start date: {first_date:%d %b %Y}**")
        if start_slope is not None:
            st.write(f"10Y yield: {start_10y:.2f}%")
            st.write(f"3Y yield: {start_3y:.2f}%")
            st.write(f"Slope = {start_10y:.2f}% − {start_3y:.2f}% = **{start_slope:.2f}%**")
        else:
            st.write("Both 3Y and 10Y values are not available on this date.")
    with c2:
        st.write(f"**End date: {last_date:%d %b %Y}**")
        if end_slope is not None:
            st.write(f"10Y yield: {end_10y:.2f}%")
            st.write(f"3Y yield: {end_3y:.2f}%")
            st.write(f"Slope = {end_10y:.2f}% − {end_3y:.2f}% = **{end_slope:.2f}%**")
        else:
            st.write("Both 3Y and 10Y values are not available on this date.")

# -------------------- CHART 1: YIELD CURVE ---------------
st.markdown("---")
st.subheader("1. MGS Yield Curve Comparison")
st.write("Compare the closing yields for 3-year, 5-year, 7-year and 10-year MGS.")

curve_tenures = [t for t in tenure_order if t in filtered.columns]
curve_dates = [first_date, last_date]

curve_fig = go.Figure()
for date, label, symbol in [
    (first_date, f"Start ({first_date:%d %b %Y})", "circle"),
    (last_date, f"End ({last_date:%d %b %Y})", "square")
]:
    values = [
        filtered.loc[date, t] if t in filtered.columns else None
        for t in curve_tenures
    ]
    curve_fig.add_trace(go.Scatter(
        x=[t.upper() for t in curve_tenures],
        y=values,
        mode="lines+markers",
        name=label,
        marker=dict(size=10, symbol=symbol)
    ))

curve_fig.update_layout(
    template="plotly_white",
    height=430,
    xaxis_title="MGS Tenure",
    yaxis_title="Closing Yield (%)",
    legend_title="Date",
    hovermode="x unified",
    margin=dict(l=20, r=20, t=30, b=20)
)
st.plotly_chart(curve_fig, use_container_width=True)

# ---------------- CHART 2: TIME SERIES -------------------
st.markdown("---")
st.subheader("2. MGS Yield Movement Over Time")
st.write("Track the movement of selected MGS tenures during the selected period.")

if selected_tenures:
    ts_fig = go.Figure()
    for tenure in selected_tenures:
        if tenure in filtered.columns:
            ts_fig.add_trace(go.Scatter(
                x=filtered.index,
                y=filtered[tenure],
                mode="lines",
                name=tenure.upper(),
                connectgaps=False
            ))

    ts_fig.update_layout(
        template="plotly_white",
        height=450,
        xaxis_title="Date",
        yaxis_title="Closing Yield (%)",
        hovermode="x unified",
        legend_title="Tenure",
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(ts_fig, use_container_width=True)
else:
    st.info("Choose one or more tenures from the sidebar to show this chart.")

# ---------------- CHART 3: YIELD SPREAD ------------------
st.markdown("---")
st.subheader("3. Yield Spread (10Y − 3Y)")
st.write("The spread shows the difference between 10-year and 3-year MGS yields.")

if "3y" in filtered.columns and "10y" in filtered.columns:
    spread_df = filtered[["3y", "10y"]].copy()
    spread_df["spread"] = spread_df["10y"] - spread_df["3y"]
    spread_df = spread_df.dropna(subset=["spread"])

    if not spread_df.empty:
        spread_fig = go.Figure()
        spread_fig.add_trace(go.Scatter(
            x=spread_df.index,
            y=spread_df["spread"],
            mode="lines",
            name="10Y − 3Y",
            fill="tozeroy"
        ))
        spread_fig.update_layout(
            template="plotly_white",
            height=400,
            xaxis_title="Date",
            yaxis_title="Yield Spread (percentage points)",
            hovermode="x unified",
            margin=dict(l=20, r=20, t=30, b=20)
        )
        st.plotly_chart(spread_fig, use_container_width=True)
    else:
        st.info("There are no dates with both 3Y and 10Y yield values.")
else:
    st.info("The dataset needs both 3Y and 10Y columns to calculate the spread.")

# ---------------------- DATA TABLE -----------------------
st.markdown("---")
st.subheader("4. Data Overview")
st.write("View the MGS closing yield data for the selected period.")

table_df = filtered.reset_index().rename(columns={"index": "date"})
table_df["date"] = pd.to_datetime(table_df["date"]).dt.strftime("%d/%m/%Y")
st.dataframe(table_df, use_container_width=True, hide_index=True)

# ---------------------- DOWNLOADS ------------------------
st.markdown("---")
st.subheader("5. Download Results")

download_df = df[
    (df["date"].dt.date >= start_date) &
    (df["date"].dt.date <= end_date)
].copy()

csv_data = download_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download selected MGS data (CSV)",
    data=csv_data,
    file_name="mgs_selected_period.csv",
    mime="text/csv"
)

html_chart = ts_fig.to_html(full_html=True, include_plotlyjs="cdn") if selected_tenures else curve_fig.to_html(full_html=True, include_plotlyjs="cdn")
st.download_button(
    label="Download interactive chart (HTML)",
    data=html_chart,
    file_name="mgs_yield_chart.html",
    mime="text/html"
)

# ------------------- METHODOLOGY / SOURCE ----------------
st.markdown("---")
with st.expander("Methodology and data source"):
    st.markdown("""
    **Data source:** Uploaded cleaned MGS dataset.

    **Instrument filter:** Only records labelled `MGS` are included.

    **Yield measure:** Closing yield (`close`) is used for all yield charts.

    **Yield curve:** Closing yields for 3Y, 5Y, 7Y and 10Y are compared
    on the first and last available trading dates in the selected period.

    **Yield spread:** Calculated as 10-year closing yield minus
    3-year closing yield (10Y − 3Y).

    **Basis points:** A yield difference of 0.01 percentage point equals
    1 basis point (bps). Therefore, spread changes are multiplied by 100.

    **Missing values:** Missing yield observations are left as gaps.
    The dashboard does not fill missing values with estimates.
    """)

st.caption("MGS Yield Dashboard | Prepared using Python, Streamlit, Pandas and Plotly")
