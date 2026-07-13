"""Stable paths and publisher URLs for the project."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = (
    "https://opendata.vlci.valencia.es/dataset/b5c2656c-6c1c-413d-a56e-549e52220502/"
    "resource/93438700-3338-4dbf-a8ff-1c6dca337cd9/download/"
    "rvvcca.-datos-horarios-valencia-2016-2021-curt-cas.csv"
)
PORTAL_DATASET_URL = "https://opendata.vlci.valencia.es/dataset/hourly-air-quality-data-since-2016"

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_CSV = RAW_DIR / "air_quality_valencia.csv"
SOURCE_MANIFEST = RAW_DIR / "source_manifest.json"
WAREHOUSE_DIR = DATA_DIR / "warehouse"
DATABASE_PATH = WAREHOUSE_DIR / "air_quality.duckdb"
METRIC_CATALOG_PATH = DATA_DIR / "contracts" / "metric_catalog.csv"
REPORTS_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"
SAMPLE_SOURCE = ROOT / "tests" / "fixtures" / "air_quality_sample.csv"

REQUIRED_SOURCE_COLUMNS = ("Fecha", "Hora", "Estación")
