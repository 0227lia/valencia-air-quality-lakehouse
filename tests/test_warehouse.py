from pathlib import Path

import duckdb

from src.constants import METRIC_CATALOG_PATH, SAMPLE_SOURCE
from src.warehouse import build_warehouse


def test_builds_long_fact_and_quality_marts(tmp_path: Path) -> None:
    database_path = tmp_path / "warehouse.duckdb"
    summary = build_warehouse(SAMPLE_SOURCE, database_path, METRIC_CATALOG_PATH)

    assert summary.source_rows == 8
    assert summary.stations == 2
    assert summary.metrics == 22
    assert summary.measurement_rows == 8 * 22
    assert summary.failed_checks == 0

    with duckdb.connect(str(database_path), read_only=True) as connection:
        gap_rows = connection.execute("SELECT COUNT(*) FROM mart_monitoring_gaps").fetchone()[0]
        range_rows = connection.execute("SELECT COUNT(*) FROM mart_range_screen").fetchone()[0]
        check_rows = connection.execute("SELECT COUNT(*) FROM quality_checks").fetchone()[0]
        completeness = connection.execute(
            "SELECT completeness_pct FROM mart_metric_completeness WHERE metric_code = 'pm10'"
        ).fetchall()

    assert gap_rows == 2
    assert range_rows == 0
    assert check_rows == 6
    assert {row[0] for row in completeness} == {100.0}
