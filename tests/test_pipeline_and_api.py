from pathlib import Path

from fastapi.testclient import TestClient

import src.api as api
from src.pipeline import run


def test_sample_pipeline_and_api(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "warehouse.duckdb"
    reports_dir = tmp_path / "reports"
    result = run(sample=True, database_path=database_path, reports_dir=reports_dir)

    assert result["source_type"] == "synthetic_test_fixture"
    assert (reports_dir / "quality_summary.json").exists()
    assert (reports_dir / "figures" / "observability_scorecard.png").exists()

    monkeypatch.setattr(api, "DATABASE_PATH", database_path)
    client = TestClient(api.app)
    health = client.get("/health")
    trends = client.get("/trends", params={"metric": "pm10", "aggregation": "day"})
    gaps = client.get("/gaps", params={"max_available_hours": 20})

    assert health.status_code == 200
    assert health.json()["source_rows"] == 8
    assert trends.status_code == 200
    assert len(trends.json()["rows"]) == 2
    assert gaps.status_code == 200
