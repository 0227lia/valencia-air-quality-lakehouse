# Architecture

## Layers

| Layer | Artifact | Purpose |
|---|---|---|
| Source | `data/raw/air_quality_valencia.csv` | Downloaded official distribution, excluded from Git. |
| Manifest | `data/raw/source_manifest.json` | Retrieval timestamp, publisher URL, response metadata and SHA-256. |
| Staging | `stg_air_quality` | Typed station-hour rows reconstructed from the published Spanish schema. |
| Dimensions | `dim_station`, `dim_metric`, `dim_calendar` | Stable analytical context and versioned metric definitions. |
| Fact | `fact_measurement` | Long measurement grain: timestamp, station, metric and numeric value. |
| Controls | `quality_checks` | Pass/warn/fail results from source and warehouse controls. |
| Marts | `mart_*` tables | Coverage, completeness, daily trends, range-screen and monitoring-gap views. |

## Grain

`fact_measurement` has one row per observed timestamp, station and metric. Missing measurements are not converted to zero. The original station-hour rows are retained in staging so completeness can use the source's expected row denominator.

## Rebuild model

The default pipeline fetches the official CSV only when needed or when `--refresh` is supplied. It creates a fresh DuckDB database for each run, making outcomes dependent on the versioned source manifest rather than an opaque prior state.

`--sample` runs the same transformation logic on a small synthetic fixture. It is for tests and CI only and must never be read as a municipal observation dataset.

## Data-quality policy

Hard failures stop a build for a missing required column, malformed timestamp, blank station name, duplicate station-hour key or empty staging table. Range checks are stored as warnings: they flag values outside broad engineering screen bounds while preserving the source record for traceability. These bounds are not legal thresholds.
