"""Source and metric contracts for the public air-quality distribution."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .constants import REQUIRED_SOURCE_COLUMNS


class SourceContractError(ValueError):
    """Raised when a source file or metric catalog violates a required contract."""


@dataclass(frozen=True)
class MetricDefinition:
    metric_code: str
    source_column: str
    metric_name: str
    unit: str
    category: str
    minimum: float
    maximum: float


def load_metric_catalog(path: Path) -> list[MetricDefinition]:
    """Load the reviewed metric mapping used in the warehouse transformation."""

    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        raise SourceContractError("Metric catalog is empty.")

    metrics: list[MetricDefinition] = []
    codes: set[str] = set()
    source_columns: set[str] = set()
    for row in rows:
        code = (row.get("metric_code") or "").strip()
        source_column = (row.get("source_column") or "").strip()
        if not re.fullmatch(r"[a-z][a-z0-9_]*", code):
            raise SourceContractError(f"Invalid metric code: {code!r}")
        if not source_column:
            raise SourceContractError(f"Metric {code!r} has no source column.")
        if code in codes or source_column in source_columns:
            raise SourceContractError("Metric codes and source columns must be unique.")
        codes.add(code)
        source_columns.add(source_column)
        try:
            minimum = float(row["minimum"])
            maximum = float(row["maximum"])
        except (KeyError, TypeError, ValueError) as exc:
            raise SourceContractError(f"Metric {code!r} has invalid range metadata.") from exc
        if minimum >= maximum:
            raise SourceContractError(f"Metric {code!r} has a non-increasing range.")
        metrics.append(
            MetricDefinition(
                metric_code=code,
                source_column=source_column,
                metric_name=(row.get("metric_name") or "").strip(),
                unit=(row.get("unit") or "").strip(),
                category=(row.get("category") or "").strip(),
                minimum=minimum,
                maximum=maximum,
            )
        )
    return metrics


def assert_source_contract(csv_path: Path, metrics: list[MetricDefinition]) -> list[str]:
    """Ensure the source has all fields needed by the explicit transformation."""

    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=";")
        header = next(reader, None)
    if not header:
        raise SourceContractError(f"Source file {csv_path.name!r} has no header row.")

    observed = {name.strip() for name in header}
    required = set(REQUIRED_SOURCE_COLUMNS) | {metric.source_column for metric in metrics}
    missing = sorted(required - observed)
    if missing:
        raise SourceContractError(f"Source contract missing required columns: {missing}")
    return header


def quote_identifier(value: str) -> str:
    """Quote a reviewed CSV header for DuckDB SQL."""

    return '"' + value.replace('"', '""') + '"'
