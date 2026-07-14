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
from matplotlib.patches import Rectangle

INK = "#0B2130"
TEAL = "#0F766E"
GREEN = "#247A68"
BLUE = "#2F6BFF"
CORAL = "#E85D45"
AMBER = "#D28A1E"
MUTED = "#597181"
GRID = "#D6E0E5"
PAPER = "#F4F7F6"
WHITE = "#FFFFFF"


def _apply_report_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelcolor": INK,
            "axes.edgecolor": GRID,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "figure.facecolor": PAPER,
            "axes.facecolor": WHITE,
        }
    )


def _frame(connection: duckdb.DuckDBPyConnection, query: str) -> pd.DataFrame:
    return connection.execute(query).fetchdf()


def _save_station_scorecard(coverage: pd.DataFrame, checks: pd.DataFrame, destination: Path) -> None:
    _apply_report_style()
    figure = plt.figure(figsize=(15, 7.4), dpi=170, facecolor=PAPER)
    grid = figure.add_gridspec(1, 2, left=0.075, right=0.965, top=0.66, bottom=0.14, width_ratios=[1.18, 1], wspace=0.26)
    coverage_axis = figure.add_subplot(grid[0, 0])
    checks_axis = figure.add_subplot(grid[0, 1])

    ordered = coverage.sort_values("hourly_availability_pct", ascending=True)
    availability = ordered["hourly_availability_pct"].astype(float)
    bar_colors = [CORAL if value < 80 else AMBER if value < 95 else TEAL for value in availability]
    coverage_axis.axvspan(0, 80, color="#FCE6E1", alpha=0.7, zorder=0)
    coverage_axis.axvspan(80, 95, color="#FFF2D6", alpha=0.7, zorder=0)
    coverage_axis.axvspan(95, 100, color="#E0F0EA", alpha=0.8, zorder=0)
    coverage_axis.barh(
        ordered["station_name"],
        availability,
        color=bar_colors,
        height=0.56,
        zorder=2,
    )
    coverage_axis.set_xlim(0, 100)
    coverage_axis.set_xlabel("Observed station-hours across each continuous station window (%)")
    coverage_axis.set_title("Coverage by station window", loc="left", color=INK, pad=14)
    coverage_axis.grid(axis="x", color=GRID, linewidth=0.8)
    coverage_axis.set_axisbelow(True)
    coverage_axis.spines[["top", "right", "left"]].set_visible(False)
    coverage_axis.tick_params(axis="y", length=0, pad=8)
    for index, value in enumerate(availability):
        value = float(value)
        high_coverage = value >= 96
        coverage_axis.text(
            98.5 if high_coverage else value + 1.2,
            index,
            f"{value:.2f}%",
            va="center",
            ha="right" if high_coverage else "left",
            fontsize=9,
            color=WHITE if high_coverage else INK,
            weight="bold",
        )

    checks_axis.axis("off")
    checks_axis.set_xlim(0, 1)
    checks_axis.set_ylim(0, 1)
    checks_axis.set_title("Control ledger", loc="left", color=INK, pad=14)
    table_rows = checks[["check_name", "status", "affected_rows"]].copy()
    table_rows["status"] = table_rows["status"].str.upper()
    row_height = 0.78 / max(len(table_rows), 1)
    checks_axis.text(0.02, 0.94, "CONTROL", color=MUTED, fontsize=8.5, weight="bold")
    checks_axis.text(0.72, 0.94, "STATUS", color=MUTED, fontsize=8.5, weight="bold")
    checks_axis.text(0.94, 0.94, "ROWS", color=MUTED, fontsize=8.5, weight="bold", ha="right")
    status_colors = {"PASS": GREEN, "WARN": AMBER, "FAIL": CORAL}
    for index, row in table_rows.reset_index(drop=True).iterrows():
        y_top = 0.89 - index * row_height
        y_center = y_top - row_height / 2
        checks_axis.plot([0.02, 0.98], [y_top, y_top], color=GRID, linewidth=0.8)
        checks_axis.text(0.02, y_center, str(row["check_name"]), va="center", color=INK, fontsize=9)
        status = str(row["status"])
        color = status_colors.get(status, MUTED)
        checks_axis.add_patch(Rectangle((0.71, y_center - 0.025), 0.12, 0.05, facecolor=color, edgecolor="none"))
        checks_axis.text(0.77, y_center, status, va="center", ha="center", color=WHITE, fontsize=8, weight="bold")
        checks_axis.text(0.94, y_center, f"{int(row['affected_rows']):,}", va="center", ha="right", color=INK, fontsize=9, weight="bold")
    checks_axis.plot([0.02, 0.98], [0.89 - len(table_rows) * row_height, 0.89 - len(table_rows) * row_height], color=GRID, linewidth=0.8)

    passed = int(table_rows["status"].eq("PASS").sum())
    warnings = int(table_rows["status"].isin(["WARN", "FAIL"]).sum())
    flagged_rows = int(table_rows.loc[table_rows["status"].ne("PASS"), "affected_rows"].sum())
    median_coverage = float(coverage["hourly_availability_pct"].median())
    kpis = [
        ("STATION WINDOWS", f"{len(coverage):,}", "publisher station labels"),
        ("MEDIAN COVERAGE", f"{median_coverage:.1f}%", "continuous-window availability"),
        ("CONTROLS PASSED", f"{passed}/{len(table_rows)}", f"{warnings} warning or failure"),
        ("FLAGGED CHECK ROWS", f"{flagged_rows:,}", "reported, never silently removed"),
    ]
    card_width = 0.21
    for index, (label, value, note) in enumerate(kpis):
        left = 0.075 + index * 0.225
        figure.patches.append(Rectangle((left, 0.705), card_width, 0.11, transform=figure.transFigure, facecolor=WHITE, edgecolor=GRID, linewidth=0.8))
        figure.text(left + 0.012, 0.785, label, color=TEAL, fontsize=8, weight="bold")
        figure.text(left + 0.012, 0.742, value, color=INK, fontsize=19, weight="bold")
        figure.text(left + 0.012, 0.716, note, color=MUTED, fontsize=7.5)

    figure.text(0.075, 0.945, "VALENCIA AIR QUALITY LAKEHOUSE", color=TEAL, fontsize=10, weight="bold")
    figure.text(0.075, 0.885, "Data quality that can be audited", color=INK, fontsize=24, weight="bold")
    figure.text(0.075, 0.845, "Station-window observability and executable controls from the committed DuckDB marts.", color=MUTED, fontsize=11)
    figure.text(
        0.075,
        0.055,
        "Coverage measures distinct station-hours within each station's continuous window. Range screens are engineering checks, not regulatory compliance thresholds.",
        color=MUTED,
        fontsize=8.8,
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=180, bbox_inches="tight", facecolor=PAPER)
    plt.close(figure)


def _save_completeness_heatmap(completeness: pd.DataFrame, destination: Path) -> None:
    _apply_report_style()
    pivot = completeness.pivot(index="metric_code", columns="station_name", values="completeness_pct")
    pivot = pivot.sort_index().sort_index(axis=1)
    figure, axis = plt.subplots(figsize=(13.5, 9))
    figure.patch.set_facecolor(PAPER)
    image = axis.imshow(pivot.to_numpy(), aspect="auto", cmap="YlGnBu", vmin=0, vmax=100)
    axis.set_xticks(range(len(pivot.columns)), labels=pivot.columns, rotation=35, ha="right")
    axis.set_yticks(range(len(pivot.index)), labels=pivot.index)
    axis.set_title("Measurement completeness by station and metric", loc="left", color=INK, pad=14)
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
                    color=WHITE if value >= 60 else INK,
                )
    colorbar = figure.colorbar(image, ax=axis, shrink=0.85, pad=0.02)
    colorbar.set_label("Observed values / station-hour rows (%)")
    figure.tight_layout()
    figure.savefig(destination, dpi=180, bbox_inches="tight", facecolor=figure.get_facecolor())
    plt.close(figure)


def _save_pollutant_trends(monthly_trends: pd.DataFrame, destination: Path) -> None:
    _apply_report_style()
    figure, axis = plt.subplots(figsize=(14, 6.5))
    figure.patch.set_facecolor(PAPER)
    colors = {"pm10": CORAL, "no2": TEAL, "o3": AMBER}
    labels = {"pm10": "PM10", "no2": "NO2", "o3": "O3"}
    for metric_code, frame in monthly_trends.groupby("metric_code"):
        axis.plot(
            frame["observation_month"],
            frame["city_daily_mean"],
            label=labels.get(metric_code, metric_code),
            color=colors.get(metric_code, "#465451"),
            linewidth=2.1,
        )
    axis.set_title("Monthly mean of station-level daily means", loc="left", color=INK, pad=12)
    axis.set_ylabel("Daily mean (ug/m3)")
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False, ncols=3, loc="upper right")
    axis.text(
        0,
        -0.19,
        "Descriptive aggregation only. Lines do not establish a health threshold, trend cause or regulatory status.",
        transform=axis.transAxes,
        fontsize=8.8,
        color=MUTED,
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
