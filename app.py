"""Streamlit observability interface for the local Valencia air-quality warehouse."""

from __future__ import annotations

import duckdb
import plotly.express as px
import streamlit as st

from src.constants import DATABASE_PATH

st.set_page_config(page_title="Valencia Air Quality Lakehouse", page_icon="AQ", layout="wide")


@st.cache_data(show_spinner=False)
def load_frames(database_mtime_ns: int):
    del database_mtime_ns
    with duckdb.connect(str(DATABASE_PATH), read_only=True) as connection:
        coverage = connection.execute("SELECT * FROM mart_station_coverage ORDER BY station_name").fetchdf()
        completeness = connection.execute("SELECT * FROM mart_metric_completeness").fetchdf()
        checks = connection.execute("SELECT * FROM quality_checks ORDER BY severity DESC, check_name").fetchdf()
        range_screen = connection.execute("SELECT * FROM mart_range_screen ORDER BY out_of_range_rows DESC").fetchdf()
        trends = connection.execute("SELECT * FROM mart_daily_trends").fetchdf()
        gaps = connection.execute("SELECT * FROM mart_monitoring_gaps").fetchdf()
        summary = connection.execute(
            "SELECT COUNT(*) AS source_rows, MIN(observed_at) AS first_seen, MAX(observed_at) AS last_seen FROM stg_air_quality"
        ).fetchone()
    return coverage, completeness, checks, range_screen, trends, gaps, summary


st.title("Valencia Air Quality Lakehouse")
st.caption("A reproducible public-data snapshot with visible coverage and data-quality controls.")

if not DATABASE_PATH.exists():
    st.error("The local warehouse is not built yet. Run `python -m src.pipeline --refresh` and reload this page.")
    st.stop()

coverage, completeness, checks, range_screen, trends, gaps, summary = load_frames(DATABASE_PATH.stat().st_mtime_ns)
source_rows, first_seen, last_seen = summary
metric_count = int(completeness["metric_code"].nunique())
warning_count = int((checks["status"] == "warn").sum())

metric_one, metric_two, metric_three, metric_four = st.columns(4)
metric_one.metric("Source station-hours", f"{int(source_rows):,}")
metric_two.metric("Observed window", f"{first_seen:%Y-%m-%d} to {last_seen:%Y-%m-%d}")
metric_three.metric("Versioned metrics", metric_count)
metric_four.metric("Warning controls", warning_count)

overview_tab, trends_tab, quality_tab = st.tabs(["Observatory", "Trend explorer", "Quality ledger"])

with overview_tab:
    left, right = st.columns([1.05, 1])
    with left:
        figure = px.bar(
            coverage.sort_values("hourly_availability_pct"),
            x="hourly_availability_pct",
            y="station_name",
            orientation="h",
            text="hourly_availability_pct",
            labels={"hourly_availability_pct": "Availability (%)", "station_name": "Station"},
            color_discrete_sequence=["#1f6f78"],
            title="Station-hour availability within each observed window",
        )
        figure.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        figure.update_xaxes(range=[0, 105])
        figure.update_layout(margin=dict(l=10, r=20, t=50, b=10), showlegend=False)
        st.plotly_chart(figure, use_container_width=True)
    with right:
        heatmap = completeness.pivot(index="metric_code", columns="station_name", values="completeness_pct")
        heatmap_figure = px.imshow(
            heatmap,
            labels=dict(x="Station", y="Metric", color="Completeness (%)"),
            color_continuous_scale="YlGnBu",
            zmin=0,
            zmax=100,
            title="Observed values relative to station-hour rows",
            aspect="auto",
        )
        heatmap_figure.update_layout(margin=dict(l=10, r=20, t=50, b=10))
        st.plotly_chart(heatmap_figure, use_container_width=True)

with trends_tab:
    controls, chart_area = st.columns([0.3, 0.7])
    with controls:
        available_metrics = sorted(trends["metric_code"].unique())
        selected_metric = st.selectbox("Metric", available_metrics, index=available_metrics.index("pm10") if "pm10" in available_metrics else 0)
        station_options = ["All stations"] + sorted(trends["station_name"].unique())
        selected_station = st.selectbox("Station", station_options)
        aggregation = st.segmented_control("Aggregation", ["Daily", "Monthly"], default="Monthly")
    selected = trends[trends["metric_code"] == selected_metric].copy()
    if selected_station != "All stations":
        selected = selected[selected["station_name"] == selected_station]
    if aggregation == "Monthly":
        selected["period"] = selected["observation_date"].dt.to_period("M").dt.to_timestamp()
        selected = selected.groupby("period", as_index=False)["daily_mean"].mean()
    else:
        selected["period"] = selected["observation_date"]
        selected = selected.groupby("period", as_index=False)["daily_mean"].mean()
    with chart_area:
        trend_figure = px.line(
            selected,
            x="period",
            y="daily_mean",
            labels={"period": "Period", "daily_mean": "Mean published value"},
            title=f"{selected_metric} | {'all stations mean' if selected_station == 'All stations' else selected_station}",
            color_discrete_sequence=["#d1495b"],
        )
        trend_figure.update_layout(margin=dict(l=10, r=20, t=50, b=10))
        st.plotly_chart(trend_figure, use_container_width=True)

with quality_tab:
    ledger, gap_table = st.columns([0.58, 0.42])
    with ledger:
        st.subheader("Control results")
        st.dataframe(checks[["check_name", "layer", "severity", "status", "affected_rows", "details"]], use_container_width=True, hide_index=True)
        if not range_screen.empty:
            st.subheader("Range-screen observations")
            st.dataframe(range_screen, use_container_width=True, hide_index=True)
    with gap_table:
        st.subheader("Full-day availability gaps")
        st.caption("Boundary dates are excluded. A gap means fewer than 24 published station-hour rows, not a sensor-failure diagnosis.")
        st.dataframe(gaps.head(150), use_container_width=True, hide_index=True)
