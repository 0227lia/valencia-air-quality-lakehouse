"""Read-only FastAPI interface over the locally built air-quality warehouse."""

from __future__ import annotations

from datetime import date
from typing import Literal

import duckdb
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from .constants import DATABASE_PATH as DEFAULT_DATABASE_PATH

DATABASE_PATH = DEFAULT_DATABASE_PATH

app = FastAPI(
    title="Valencia Air Quality Lakehouse API",
    version="1.0.0",
    description="Read-only exploration of a locally built public-data snapshot; not an official monitoring API.",
)


class HealthResponse(BaseModel):
    status: str
    source_rows: int | None = None
    measurement_rows: int | None = None
    first_observation: str | None = None
    last_observation: str | None = None
    warning_checks: int | None = None


def _connection() -> duckdb.DuckDBPyConnection:
    if not DATABASE_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Warehouse is not available. Run python -m src.pipeline --refresh first.",
        )
    return duckdb.connect(str(DATABASE_PATH), read_only=True)


def _rows(connection: duckdb.DuckDBPyConnection, query: str, parameters: list[object] | None = None) -> list[dict[str, object]]:
    cursor = connection.execute(query, parameters or [])
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    if not DATABASE_PATH.exists():
        return HealthResponse(status="not_ready")
    with _connection() as connection:
        source_rows, first, last = connection.execute(
            "SELECT COUNT(*), MIN(observed_at), MAX(observed_at) FROM stg_air_quality"
        ).fetchone()
        measurement_rows = connection.execute("SELECT COUNT(*) FROM fact_measurement").fetchone()[0]
        warning_checks = connection.execute("SELECT COUNT(*) FROM quality_checks WHERE status = 'warn'").fetchone()[0]
    return HealthResponse(
        status="ok",
        source_rows=int(source_rows),
        measurement_rows=int(measurement_rows),
        first_observation=first.isoformat() if first else None,
        last_observation=last.isoformat() if last else None,
        warning_checks=int(warning_checks),
    )


@app.get("/quality/summary", tags=["quality"])
def quality_summary() -> dict[str, list[dict[str, object]]]:
    with _connection() as connection:
        return {
            "checks": _rows(connection, "SELECT * FROM quality_checks ORDER BY severity DESC, check_name"),
            "station_coverage": _rows(connection, "SELECT * FROM mart_station_coverage ORDER BY station_name"),
            "city_metric_completeness": _rows(
                connection, "SELECT * FROM mart_metric_completeness_city ORDER BY category, metric_code"
            ),
            "range_screen": _rows(
                connection, "SELECT * FROM mart_range_screen ORDER BY out_of_range_rows DESC, metric_code"
            ),
        }


@app.get("/stations", tags=["warehouse"])
def stations() -> list[dict[str, object]]:
    with _connection() as connection:
        return _rows(connection, "SELECT * FROM mart_station_coverage ORDER BY station_name")


@app.get("/trends", tags=["analytics"])
def trends(
    metric: str = Query(min_length=2, max_length=40),
    station: str | None = Query(default=None, min_length=2, max_length=120),
    start: date | None = None,
    end: date | None = None,
    aggregation: Literal["day", "month"] = "day",
    limit: int = Query(default=730, ge=1, le=5000),
) -> dict[str, object]:
    bucket = "observation_date" if aggregation == "day" else "CAST(DATE_TRUNC('month', observation_date) AS DATE)"
    with _connection() as connection:
        available = {
            row[0] for row in connection.execute("SELECT metric_code FROM dim_metric").fetchall()
        }
        if metric not in available:
            raise HTTPException(status_code=404, detail="Metric code is not in the versioned metric catalog.")
        clauses = ["metric_code = ?"]
        parameters: list[object] = [metric]
        if station:
            clauses.append("station_name = ?")
            parameters.append(station)
        if start:
            clauses.append("observation_date >= ?")
            parameters.append(start)
        if end:
            clauses.append("observation_date <= ?")
            parameters.append(end)
        parameters.append(limit)
        rows = _rows(
            connection,
            f"""
            SELECT
                {bucket} AS period,
                AVG(daily_mean) AS mean_value,
                MIN(daily_min) AS min_value,
                MAX(daily_max) AS max_value,
                SUM(observed_hours) AS observed_hours
            FROM mart_daily_trends
            WHERE {' AND '.join(clauses)}
            GROUP BY period
            ORDER BY period
            LIMIT ?
            """,
            parameters,
        )
    return {"metric": metric, "station": station, "aggregation": aggregation, "rows": rows}


@app.get("/gaps", tags=["quality"])
def monitoring_gaps(
    max_available_hours: int = Query(default=20, ge=0, le=23),
    limit: int = Query(default=365, ge=1, le=5000),
) -> dict[str, object]:
    with _connection() as connection:
        rows = _rows(
            connection,
            """
            SELECT *
            FROM mart_monitoring_gaps
            WHERE available_hours <= ?
            ORDER BY missing_hours DESC, station_name, observation_date
            LIMIT ?
            """,
            [max_available_hours, limit],
        )
    return {"max_available_hours": max_available_hours, "rows": rows}
