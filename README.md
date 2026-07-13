# Valencia Air Quality Lakehouse

An auditable data-engineering pipeline for public hourly air-quality observations from Valencia. The project downloads the official CSV, validates the source contract, builds a DuckDB warehouse through versioned SQL layers, records data-quality controls, and exposes the resulting marts through Streamlit and FastAPI.

This is a portfolio study based on public data. It is not an official environmental reporting system, a live alerting service, or a regulatory compliance assessment.

## Why this project

Hourly environmental data is useful only when its coverage, provenance and transformation choices are visible. The project answers three practical data-platform questions:

1. Can the published source be ingested repeatably without committing a large raw file to Git?
2. Which stations and metrics have enough observed values to support downstream analysis?
3. Can analysts query a documented warehouse instead of repeatedly cleaning a semicolon-delimited CSV?

## Capabilities

- Official-source download with a SHA-256 manifest, HTTP metadata and atomic writes.
- Input contract for expected Spanish column names and source-level schema validation.
- Bronze, staging, dimensional, fact and mart layers in DuckDB.
- Long-format measurement fact table with a documented metric catalog and explicit units.
- Quality controls for duplicate station-hours, timestamps, station names, physical-value ranges and coverage.
- SQL marts for station coverage, metric completeness, daily trends and monitoring gaps.
- Streamlit observability dashboard and FastAPI read-only interface.
- pytest, Ruff, dependency checks, Docker support and GitHub Actions.

## Data source

- Publisher: Ajuntament de Valencia, Open Data portal.
- Dataset: [Hourly air quality data since 2016](https://opendata.vlci.valencia.es/dataset/hourly-air-quality-data-since-2016).
- Distribution: [official CSV](https://opendata.vlci.valencia.es/dataset/b5c2656c-6c1c-413d-a56e-549e52220502/resource/93438700-3338-4dbf-a8ff-1c6dca337cd9/download/rvvcca.-datos-horarios-valencia-2016-2021-curt-cas.csv).
- License shown by the portal: CC BY 4.0.

The raw source is deliberately ignored by Git. Running the pipeline downloads it directly from the publisher and writes a compact manifest with the retrieved timestamp, HTTP metadata, byte count and hash. See [the data card](docs/DATA_CARD.md) for scope and limits.

## Architecture

```text
Official Valencia CSV
        |
        v
download + SHA-256 manifest
        |
        v
raw source contract
        |
        v
DuckDB staging table
        |
        +--> quality_checks
        |
        v
dimensions + long measurement fact
        |
        v
SQL marts --> reports / Streamlit / FastAPI
```

The implementation details and layer responsibilities are in [the architecture note](docs/ARCHITECTURE.md). SQL is stored under `sql/` and applied in a deterministic order.

## Project structure

```text
.
├── data/
│   ├── contracts/        # Versioned metric and range definitions
│   ├── raw/              # Downloaded source and manifest (CSV ignored)
│   └── warehouse/        # Local DuckDB database (ignored)
├── docs/                 # Data, API and architecture notes
├── reports/              # Rebuilt figures and quality summaries
├── sql/                  # Warehouse schema and analytical marts
├── src/                  # Extraction, validation, build, reporting and API modules
├── tests/                # Unit/integration tests and a synthetic test fixture
├── app.py                # Streamlit interface
└── docker-compose.yml    # Pipeline, API and dashboard services
```

## Installation

Python 3.12 is the supported runtime.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

## Build the warehouse

The command below downloads the public source if it is absent, rebuilds `data/warehouse/air_quality.duckdb`, and writes report artifacts.

```bash
python -m src.pipeline --refresh
```

For a network-free smoke build using the clearly labelled synthetic fixture:

```bash
python -m src.pipeline --sample
```

Run quality checks locally:

```bash
python -m ruff check .
python -m pytest
python -m pip check
```

## Explore the results

After building the warehouse:

```bash
streamlit run app.py
uvicorn src.api:app --reload
```

- Dashboard: `http://127.0.0.1:8501`
- API docs: `http://127.0.0.1:8000/docs`

The API is read-only and returns results from the locally built snapshot. It does not claim to be the official municipal API.

## Docker

```bash
docker compose run --rm pipeline
docker compose up dashboard api
```

## Results from the versioned snapshot

The committed report artifacts were generated from the official distribution retrieved on 2026-07-13 (47,877,130 bytes; SHA-256 `3b816c2dcd681d95434530ebb514c04f3a09e41edf8fe10814ec22193a96eeff`). The observed source window is 2016-01-01 through 2021-12-31.

| Observed outcome | Value |
|---|---:|
| Station-hour source rows accepted into staging | 449,026 |
| Long-format measurements in the fact table | 6,037,812 |
| Publisher station labels | 12 |
| Versioned metrics | 22 |
| Hard quality-control failures | 0 |
| Warning-level source values | 320 |
| Full station-days with fewer than 24 published rows | 1,008 |

The warning-level screen is intentionally preserved in the evidence: 198 negative radiation values, 63 relative-humidity values above 100, and 59 noise values of 250 fall outside the broad engineering ranges in `data/contracts/metric_catalog.csv`. They remain in raw/staging data and are surfaced through `mart_range_screen`; the pipeline does not silently impute or remove them.

![Station availability and quality ledger](reports/figures/observability_scorecard.png)

![Metric completeness heatmap](reports/figures/metric_completeness_heatmap.png)

![Monthly pollutant trend](reports/figures/monthly_pollutant_trends.png)

The report folder contains the corresponding CSV tables and [machine-readable summary](reports/quality_summary.json). These values are tied to the source hash above and will change if the publisher revises the distribution.

## Limitations

- The warehouse is a reproducible snapshot, not a continuously running production service.
- The source distribution may change, be revised or contain values that require domain-specific interpretation.
- Basic range controls are data-quality screens, not environmental-health advice or legal compliance tests.
- Coverage describes presence in the public CSV; it does not prove sensor calibration or scientific validity.
- Data is aggregated for exploration and should not replace the publisher's documentation or official alerts.

## Author

0227lia - Data Science student at Universitat Politecnica de Valencia.

## License

Code is released under the [MIT License](LICENSE). Source-data reuse remains subject to the publisher's stated terms.
