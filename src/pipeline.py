"""End-to-end reproducible build for the Valencia air-quality lakehouse."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .constants import (
    DATABASE_PATH,
    METRIC_CATALOG_PATH,
    RAW_CSV,
    REPORTS_DIR,
    SAMPLE_SOURCE,
    SOURCE_MANIFEST,
    SOURCE_URL,
)
from .reporting import write_reports
from .source import download_official_source, load_manifest, manifest_for_file, write_manifest
from .warehouse import build_warehouse


def _resolve_source(refresh: bool, offline: bool, sample: bool) -> tuple[Path, dict[str, Any]]:
    if sample:
        return (
            SAMPLE_SOURCE,
            manifest_for_file(
                SAMPLE_SOURCE,
                "tests/fixtures/air_quality_sample.csv",
                "synthetic_test_fixture",
            ),
        )

    if refresh or not RAW_CSV.exists():
        if offline:
            raise FileNotFoundError("Offline mode requires an existing data/raw/air_quality_valencia.csv file.")
        return RAW_CSV, download_official_source(RAW_CSV, SOURCE_MANIFEST)

    manifest = load_manifest(SOURCE_MANIFEST)
    if manifest is None:
        manifest = manifest_for_file(RAW_CSV, SOURCE_URL, "official_public_distribution_reused")
        write_manifest(SOURCE_MANIFEST, manifest)
    return RAW_CSV, manifest


def run(
    refresh: bool = False,
    offline: bool = False,
    sample: bool = False,
    database_path: Path = DATABASE_PATH,
    reports_dir: Path = REPORTS_DIR,
) -> dict[str, Any]:
    """Build a local warehouse and report artifacts from official or test input."""

    source_path, manifest = _resolve_source(refresh=refresh, offline=offline, sample=sample)
    warehouse = build_warehouse(source_path, database_path, METRIC_CATALOG_PATH)
    report = write_reports(database_path, reports_dir, manifest)
    return {
        "source_type": manifest["source_type"],
        "warehouse": warehouse.to_dict(),
        "report": report["warehouse"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download a fresh public source snapshot.")
    parser.add_argument("--offline", action="store_true", help="Fail instead of downloading the source CSV.")
    parser.add_argument("--sample", action="store_true", help="Use the synthetic test fixture instead of public data.")
    args = parser.parse_args()
    result = run(refresh=args.refresh, offline=args.offline, sample=args.sample)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
