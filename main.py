import pandas as pd
import streamlit as st
from analysis import summary_stats, find_anomalies, chart_table, stack_table
from charts import series_chart, stacked_chart, mine_colors, TOTAL_COLOR
from report import build_report

SHEET_ID = "1DWzbaK0HkVPLziJG_6I1-k8x9KAephkXPl3wmPMTgFE" 
DATA_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet=data"


def load_data():
    #data tab of the spreadsheet CSV date, mine, output
    return pd.read_csv(DATA_URL, parse_dates=["date"])


st.set_page_config(page_title="Mining Ops Dashboard", layout="wide")
st.title("Mining Ops Dashboard")


#table stays in session_state, so we download it only on the first run or on Refresh.
if st.button("Refresh data") or "data" not in st.session_state:
    st.session_state["data"] = load_data()
data = st.session_state["data"]

#one column per mine, in the same order as in the spreadsheet, plus the total
mines = list(data["mine"].unique())
daily = data.pivot_table(index="date", columns="mine", values="output", aggfunc="sum")[mines]
daily["Total"] = daily.sum(axis=1)

st.caption(f"{len(daily)} days, {len(mines)} mines, {daily.index.min():%Y-%m-%d} to {daily.index.max():%Y-%m-%d}")

#set for the anomaly tests, in the left panel
st.sidebar.header("Anomaly settings")
iqr_k = st.sidebar.slider("IQR rule: k", 0.5, 3.0, 1.5, 0.1)
z_limit = st.sidebar.slider("Z-score: limit", 1.0, 4.0, 3.0, 0.1)
ma_window = st.sidebar.slider("Moving average: window (days)", 3, 30, 7)
ma_percent = st.sidebar.slider("Moving average: distance (%)", 10, 200, 50, 5)
alpha = st.sidebar.selectbox("Grubbs: alpha", [0.01, 0.05, 0.10], index=1)
anomalies = find_anomalies(daily, iqr_k, z_limit, ma_window, ma_percent, alpha)
settings = {"iqr_k": iqr_k, "z_limit": z_limit, "ma_window": ma_window, "ma_percent": ma_percent, "alpha": alpha}

st.subheader("Statistics")
st.dataframe(summary_stats(daily).style.format("{:.2f}"))

st.subheader("Chart")
left, middle, right = st.columns(3)
kind = left.radio("Chart type", ["Line", "Bar", "Stacked"], horizontal=True)
name = middle.selectbox("Series", list(daily.columns), disabled=kind == "Stacked")
degree = right.slider("Trend degree", 1, 4, 1)
colors = mine_colors(mines)
if kind == "Stacked":
    total = chart_table(daily, anomalies, "Total", degree)
    chart = stacked_chart(stack_table(daily, mines), total, "All mines: daily output", colors, degree)
else:
    table = chart_table(daily, anomalies, name, degree)
    chart = series_chart(table, f"{name}: daily output", colors.get(name, TOTAL_COLOR), degree, kind)
st.altair_chart(chart, theme=None)

# the PDF is built only when the button is clicked, with the data and settings that are on the page now
st.sidebar.header("Report")
st.sidebar.download_button("Download PDF report", data=lambda: build_report(daily, mines, anomalies, settings, degree),
                           file_name="mining_ops_report.pdf", mime="application/pdf", on_click="ignore")

st.subheader("Anomalies")
st.caption(f"{len(anomalies)} anomalies with these settings")
st.dataframe(anomalies.style.format({"output": "{:.2f}"}), column_config={"date": st.column_config.DateColumn(format="YYYY-MM-DD")})