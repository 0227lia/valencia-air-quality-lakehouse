"""Rebuild report tables and figures from the DuckDB analytical marts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def _frame(connection: duckdb.DuckDBPyConnection, query: str) -> pd.DataFrame:
    return connection.execute(query).fetchdf()


def _save_station_scorecard(coverage: pd.DataFrame, checks: pd.DataFrame, destination: Path) -> None:
    figure, (coverage_axis, checks_axis) = plt.subplots(
        1,
        2,
        figsize=(15, 6.5),
        gridspec_kw={"width_ratios": [1.25, 1]},
    )
    figure.patch.set_facecolor("#f7f8f5")
    coverage_axis.set_facecolor("#f7f8f5")
    checks_axis.set_facecolor("#f7f8f5")

    ordered = coverage.sort_values("hourly_availability_pct", ascending=True)
    coverage_axis.barh(
        ordered["station_name"],
        ordered["hourly_availability_pct"],
        color="#1f6f78",
        height=0.62,
    )
    coverage_axis.set_xlim(0, 100)
    coverage_axis.set_xlabel("Distinct station-hours / continuous station window (%)")
    coverage_axis.set_title("Station-hour availability", loc="left", fontweight="bold", color="#16342b")
    coverage_axis.grid(axis="x", color="#d8dfd8", linewidth=0.8)
    coverage_axis.set_axisbelow(True)
    coverage_axis.spines[["top", "right", "left"]].set_visible(False)
    for index, value in enumerate(ordered["hourly_availability_pct"]):
        value = float(value)
        high_coverage = value >= 96
        coverage_axis.text(
            98.5 if high_coverage else value + 1.2,
            index,
            f"{value:.2f}%",
            va="center",
            ha="right" if high_coverage else "left",
            fontsize=9,
            color="#f7f8f5" if high_coverage else "#16342b",
        )

    checks_axis.axis("off")
    checks_axis.set_title("Data-quality control ledger", loc="left", fontweight="bold", color="#16342b")
    table_rows = checks[["check_name", "status", "affected_rows"]].copy()
    table_rows["status"] = table_rows["status"].str.upper()
    table = checks_axis.table(
        cellText=table_rows.values,
        colLabels=["Control", "Status", "Rows"],
        colWidths=[0.58, 0.2, 0.16],
        cellLoc="left",
        colLoc="left",
        bbox=[0.0, 0.12, 1.0, 0.72],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.7)
    for (row, column), cell in table.get_celld().items():
        cell.set_edgecolor("#d8dfd8")
        if row == 0:
            cell.set_facecolor("#16342b")
            cell.get_text().set_color("white")
            cell.get_text().set_weight("bold")
        elif column == 1:
            status = str(table_rows.iloc[row - 1]["status"])
            cell.set_facecolor({"PASS": "#dcefe2", "WARN": "#fff0c4", "FAIL": "#f8d5d2"}.get(status, "white"))
    checks_axis.text(
        0,
        0.02,
        "Range screens are engineering checks, not regulatory compliance thresholds.",
        transform=checks_axis.transAxes,
        fontsize=8.5,
        color="#465451",
    )
    figure.suptitle("Valencia Air Quality Lakehouse | Observability scorecard", x=0.06, ha="left", fontsize=15, fontweight="bold", color="#112722")
    figure.tight_layout(rect=(0, 0.02, 1, 0.93))
    figure.savefig(destination, dpi=180, bbox_inches="tight", facecolor=figure.get_facecolor())
    plt.close(figure)


def _save_completeness_heatmap(completeness: pd.DataFrame, destination: Path) -> None:
    pivot = completeness.pivot(index="metric_code", columns="station_name", values="completeness_pct")
    pivot = pivot.sort_index().sort_index(axis=1)
    figure, axis = plt.subplots(figsize=(13.5, 9))
    figure.patch.set_facecolor("#f7f8f5")
    axis.set_facecolor("#f7f8f5")
    image = axis.imshow(pivot.to_numpy(), aspect="auto", cmap="YlGnBu", vmin=0, vmax=100)
    axis.set_xticks(range(len(pivot.columns)), labels=pivot.columns, rotation=35, ha="right")
    axis.set_yticks(range(len(pivot.index)), labels=pivot.index)
    axis.set_title("Measurement completeness by station and metric", loc="left", fontweight="bold", color="#16342b", pad=14)
    axis.set_xlabel("Publisher station label")
    axis.set_ylabel("Versioned metric catalog")
    for row in range(len(pivot.index)):
        for column in range(len(pivot.columns)):
            value = pivot.iat[row, column]
            if pd.notna(value):
                axis.text(
                    column,
                    row,
                    f"{value:.0f}",
                    ha="center",
                    va="center",
                    fontsize=7,
                    color="#f7f8f5" if value >= 60 else "#16342b",
                )
    colorbar = figure.colorbar(image, ax=axis, shrink=0.85, pad=0.02)
    colorbar.set_label("Observed values / station-hour rows (%)")
    figure.tight_layout()
    figure.savefig(destination, dpi=180, bbox_inches="tight", facecolor=figure.get_facecolor())
    plt.close(figure)


def _save_pollutant_trends(monthly_trends: pd.DataFrame, destination: Path) -> None:
    figure, axis = plt.subplots(figsize=(14, 6.5))
    figure.patch.set_facecolor("#f7f8f5")
    axis.set_facecolor("#f7f8f5")
    colors = {"pm10": "#d1495b", "no2": "#1f6f78", "o3": "#d89922"}
    labels = {"pm10": "PM10", "no2": "NO2", "o3": "O3"}
    for metric_code, frame in monthly_trends.groupby("metric_code"):
        axis.plot(
            frame["observation_month"],
            frame["city_daily_mean"],
            label=labels.get(metric_code, metric_code),
            color=colors.get(metric_code, "#465451"),
            linewidth=2.1,
        )
    axis.set_title("Monthly mean of station-level daily means", loc="left", fontweight="bold", color="#16342b", pad=12)
    axis.set_ylabel("Daily mean (ug/m3)")
    axis.grid(axis="y", color="#d8dfd8", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False, ncols=3, loc="upper right")
    axis.text(
        0,
        -0.19,
        "Descriptive aggregation only. Lines do not establish a health threshold, trend cause or regulatory status.",
        transform=axis.transAxes,
        fontsize=8.8,
        color="#465451",
    )
    figure.tight_layout()
    figure.savefig(destination, dpi=180, bbox_inches="tight", facecolor=figure.get_facecolor())
    plt.close(figure)


def _json_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    if frame.empty:
        return []
    normalized = frame.copy()
    for column in normalized.columns:
        if pd.api.types.is_datetime64_any_dtype(normalized[column]):
            normalized[column] = normalized[column].dt.strftime("%Y-%m-%dT%H:%M:%S")
    return json.loads(normalized.to_json(orient="records"))


def write_reports(database_path: Path, reports_dir: Path, source_manifest: dict[str, Any]) -> dict[str, Any]:
    """Export compact tables, figures and a machine-readable quality scorecard."""

    figures_dir = reports_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(database_path), read_only=True) as connection:
        coverage = _frame(connection, "SELECT * FROM mart_station_coverage")
        completeness = _frame(connection, "SELECT * FROM mart_metric_completeness")
        city_completeness = _frame(connection, "SELECT * FROM mart_metric_completeness_city")
        checks = _frame(connection, "SELECT * FROM quality_checks ORDER BY severity DESC, check_name")
        range_screen = _frame(connection, "SELECT * FROM mart_range_screen ORDER BY out_of_range_rows DESC")
        monthly_trends = _frame(
            connection,
            """
            WITH city_daily AS (
                SELECT observation_date, metric_code, AVG(daily_mean) AS city_daily_mean
                FROM mart_daily_trends
                WHERE metric_code IN ('pm10', 'no2', 'o3')
                GROUP BY observation_date, metric_code
            )
            SELECT
                CAST(DATE_TRUNC('month', observation_date) AS DATE) AS observation_month,
                metric_code,
                AVG(city_daily_mean) AS city_daily_mean
            FROM city_daily
            GROUP BY ALL
            ORDER BY observation_month, metric_code
            """,
        )
        window = connection.execute(
            "SELECT MIN(observed_at), MAX(observed_at), COUNT(*) FROM stg_air_quality"
        ).fetchone()
        measurement_rows = int(connection.execute("SELECT COUNT(*) FROM fact_measurement").fetchone()[0])
        monitoring_gap_days = int(connection.execute("SELECT COUNT(*) FROM mart_monitoring_gaps").fetchone()[0])

    coverage.to_csv(reports_dir / "station_coverage.csv", index=False)
    completeness.to_csv(reports_dir / "metric_completeness.csv", index=False)
    city_completeness.to_csv(reports_dir / "city_metric_completeness.csv", index=False)
    checks.to_csv(reports_dir / "quality_checks.csv", index=False)
    range_screen.to_csv(reports_dir / "range_screen.csv", index=False)
    monthly_trends.to_csv(reports_dir / "monthly_pollutant_trends.csv", index=False)
    _save_station_scorecard(coverage, checks, figures_dir / "observability_scorecard.png")
    _save_completeness_heatmap(completeness, figures_dir / "metric_completeness_heatmap.png")
    _save_pollutant_trends(monthly_trends, figures_dir / "monthly_pollutant_trends.png")

    summary = {
        "source": {
            key: source_manifest.get(key)
            for key in ("source_url", "source_type", "retrieved_at", "file_name", "bytes", "sha256", "last_modified", "etag")
        },
        "warehouse": {
            "source_rows": int(window[2]),
            "measurement_rows": measurement_rows,
            "stations": int(len(coverage)),
            "metrics": int(city_completeness.shape[0]),
            "first_observation": window[0].isoformat() if window[0] else None,
            "last_observation": window[1].isoformat() if window[1] else None,
            "monitoring_gap_days": monitoring_gap_days,
        },
        "quality_checks": _json_records(checks),
        "range_screen": _json_records(range_screen),
        "station_coverage": _json_records(coverage),
    }
    (reports_dir / "quality_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary
