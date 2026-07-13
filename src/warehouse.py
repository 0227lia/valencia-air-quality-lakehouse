"""DuckDB warehouse build, dimensional modeling and observable data-quality controls."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from .constants import SQL_DIR
from .contracts import (
    MetricDefinition,
    assert_source_contract,
    load_metric_catalog,
    quote_identifier,
)


class WarehouseQualityError(RuntimeError):
    """Raised when a hard source or warehouse quality control fails."""


@dataclass(frozen=True)
class CheckResult:
    check_name: str
    layer: str
    severity: str
    status: str
    affected_rows: int
    details: str


@dataclass(frozen=True)
class WarehouseSummary:
    source_rows: int
    measurement_rows: int
    stations: int
    metrics: int
    first_observation: str | None
    last_observation: str | None
    failed_checks: int
    warning_checks: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _execute_sql_file(connection: duckdb.DuckDBPyConnection, name: str) -> None:
    connection.execute((SQL_DIR / name).read_text(encoding="utf-8"))


def _csv_path_literal(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "''")


def _load_staging(
    connection: duckdb.DuckDBPyConnection, source_path: Path, metrics: list[MetricDefinition]
) -> None:
    metric_projection = ",\n        ".join(
        f"TRY_CAST(NULLIF(TRIM({quote_identifier(metric.source_column)}), '') AS DOUBLE) AS {metric.metric_code}"
        for metric in metrics
    )
    source_literal = _csv_path_literal(source_path)
    connection.execute(
        f"""
        CREATE TABLE stg_air_quality AS
        SELECT
            ROW_NUMBER() OVER ()::BIGINT AS source_row_id,
            TRY_STRPTIME(
                REGEXP_REPLACE(TRIM(\"Fecha\"), 'T.*$', '') || ' ' || LPAD(TRIM(\"Hora\"), 8, '0'),
                '%Y-%m-%d %H:%M:%S'
            ) AS observed_at,
            NULLIF(TRIM(\"Estación\"), '') AS station_name,
            {metric_projection}
        FROM read_csv(
            '{source_literal}',
            delim = ';',
            header = true,
            all_varchar = true,
            nullstr = ''
        );
        """
    )


def _load_metric_dimension(connection: duckdb.DuckDBPyConnection, metrics: list[MetricDefinition]) -> None:
    connection.executemany(
        """
        INSERT INTO dim_metric (
            metric_code, source_column, metric_name, unit, category, minimum_value, maximum_value
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                metric.metric_code,
                metric.source_column,
                metric.metric_name,
                metric.unit,
                metric.category,
                metric.minimum,
                metric.maximum,
            )
            for metric in metrics
        ],
    )


def _scalar(connection: duckdb.DuckDBPyConnection, query: str) -> int:
    return int(connection.execute(query).fetchone()[0])


def _collect_quality_checks(connection: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    source_rows = _scalar(connection, "SELECT COUNT(*) FROM stg_air_quality")
    invalid_timestamps = _scalar(connection, "SELECT COUNT(*) FROM stg_air_quality WHERE observed_at IS NULL")
    blank_stations = _scalar(connection, "SELECT COUNT(*) FROM stg_air_quality WHERE station_name IS NULL")
    duplicate_station_hours = _scalar(
        connection,
        """
        SELECT COALESCE(SUM(duplicate_count - 1), 0)
        FROM (
            SELECT COUNT(*) AS duplicate_count
            FROM stg_air_quality
            GROUP BY station_name, observed_at
            HAVING COUNT(*) > 1
        )
        """,
    )
    out_of_range = _scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM fact_measurement AS fact
        JOIN dim_metric AS metric USING (metric_code)
        WHERE fact.measurement_value < metric.minimum_value
           OR fact.measurement_value > metric.maximum_value
        """,
    )
    missing_metric_series = _scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM (
            SELECT metric.metric_code
            FROM dim_metric AS metric
            LEFT JOIN fact_measurement AS fact USING (metric_code)
            GROUP BY metric.metric_code
            HAVING COUNT(fact.measurement_value) = 0
        ) AS missing_series
        """,
    )

    def result(name: str, layer: str, severity: str, affected_rows: int, details: str) -> CheckResult:
        status = "pass" if affected_rows == 0 else ("fail" if severity == "fail" else "warn")
        return CheckResult(name, layer, severity, status, affected_rows, details)

    return [
        CheckResult(
            "staging_not_empty",
            "staging",
            "fail",
            "pass" if source_rows > 0 else "fail",
            source_rows,
            "At least one source row must be available after the source contract is checked.",
        ),
        result(
            "parseable_station_hour",
            "staging",
            "fail",
            invalid_timestamps,
            "Station-hour keys must parse from the publisher date and hour fields.",
        ),
        result(
            "station_name_present",
            "staging",
            "fail",
            blank_stations,
            "A station-hour record cannot be modeled without a publisher station label.",
        ),
        result(
            "unique_station_hour",
            "staging",
            "fail",
            duplicate_station_hours,
            "Duplicate publisher rows would double-count measurements in the fact table.",
        ),
        result(
            "engineering_range_screen",
            "fact",
            "warn",
            out_of_range,
            "Broad range screen from the reviewed metric catalog; this is not a regulatory threshold.",
        ),
        result(
            "metric_series_present",
            "fact",
            "warn",
            missing_metric_series,
            "A listed metric with no observations is kept visible as a coverage warning.",
        ),
    ]


def _write_quality_checks(connection: duckdb.DuckDBPyConnection, checks: list[CheckResult]) -> None:
    checked_at = datetime.now(UTC).isoformat()
    connection.executemany(
        """
        INSERT INTO quality_checks (
            check_name, layer, severity, status, affected_rows, details, checked_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                check.check_name,
                check.layer,
                check.severity,
                check.status,
                check.affected_rows,
                check.details,
                checked_at,
            )
            for check in checks
        ],
    )


def _raise_for_hard_failures(checks: list[CheckResult]) -> None:
    failures = [check for check in checks if check.severity == "fail" and check.status == "fail"]
    if failures:
        summary = "; ".join(f"{check.check_name}={check.affected_rows}" for check in failures)
        raise WarehouseQualityError(f"Warehouse build stopped by hard quality controls: {summary}")


def build_warehouse(
    source_path: Path, database_path: Path, metric_catalog_path: Path
) -> WarehouseSummary:
    """Build a fresh warehouse from one CSV snapshot and return observable build metadata."""

    metrics = load_metric_catalog(metric_catalog_path)
    assert_source_contract(source_path, metrics)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    database_path.unlink(missing_ok=True)
    database_path.with_suffix(database_path.suffix + ".wal").unlink(missing_ok=True)

    with duckdb.connect(str(database_path)) as connection:
        _execute_sql_file(connection, "01_schema.sql")
        _load_staging(connection, source_path, metrics)
        _load_metric_dimension(connection, metrics)
        _execute_sql_file(connection, "20_dimensions.sql")
        _execute_sql_file(connection, "30_facts.sql")
        checks = _collect_quality_checks(connection)
        _write_quality_checks(connection, checks)
        _raise_for_hard_failures(checks)
        _execute_sql_file(connection, "40_marts.sql")

        source_rows = _scalar(connection, "SELECT COUNT(*) FROM stg_air_quality")
        measurement_rows = _scalar(connection, "SELECT COUNT(*) FROM fact_measurement")
        stations = _scalar(connection, "SELECT COUNT(*) FROM dim_station")
        metric_count = _scalar(connection, "SELECT COUNT(*) FROM dim_metric")
        first_observation, last_observation = connection.execute(
            "SELECT MIN(observed_at), MAX(observed_at) FROM stg_air_quality"
        ).fetchone()
        failed_checks = _scalar(connection, "SELECT COUNT(*) FROM quality_checks WHERE status = 'fail'")
        warning_checks = _scalar(connection, "SELECT COUNT(*) FROM quality_checks WHERE status = 'warn'")

    return WarehouseSummary(
        source_rows=source_rows,
        measurement_rows=measurement_rows,
        stations=stations,
        metrics=metric_count,
        first_observation=first_observation.isoformat() if first_observation else None,
        last_observation=last_observation.isoformat() if last_observation else None,
        failed_checks=failed_checks,
        warning_checks=warning_checks,
    )
