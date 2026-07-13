from pathlib import Path

import pytest

from src.constants import METRIC_CATALOG_PATH, SAMPLE_SOURCE
from src.contracts import SourceContractError, assert_source_contract, load_metric_catalog


def test_metric_catalog_and_fixture_match() -> None:
    metrics = load_metric_catalog(METRIC_CATALOG_PATH)
    header = assert_source_contract(SAMPLE_SOURCE, metrics)

    assert len(metrics) == 22
    assert "Estación" in header
    assert {metric.metric_code for metric in metrics} >= {"pm10", "no2", "o3"}


def test_contract_rejects_missing_required_metric(tmp_path: Path) -> None:
    source = tmp_path / "bad.csv"
    source.write_text("Fecha;Hora;Estación\n2024-01-01T00:00:00;0:00:00;Demo\n", encoding="utf-8")

    with pytest.raises(SourceContractError, match="missing required columns"):
        assert_source_contract(source, load_metric_catalog(METRIC_CATALOG_PATH))
