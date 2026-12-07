"""Tests for Phase 6 versioned artifact contract, schema integrity, and provenance."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def test_phase6_artifact_contract() -> None:
    latest = json.loads(Path("artifacts/latest.json").read_text(encoding="utf-8"))
    run_dir = Path(latest["run_path"])
    assert run_dir.exists()

    for fname in (
        "predictions.parquet",
        "metrics.json",
        "shap_values.parquet",
        "calibration.json",
        "run_metadata.json",
    ):
        assert (run_dir / fname).exists(), f"Missing artifact: {fname}"

    preds = pd.read_parquet(run_dir / "predictions.parquet")
    shap_df = pd.read_parquet(run_dir / "shap_values.parquet")
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    cal = json.loads((run_dir / "calibration.json").read_text(encoding="utf-8"))
    meta = json.loads((run_dir / "run_metadata.json").read_text(encoding="utf-8"))

    assert len(preds) == 10092
    assert len(shap_df) == 10092
    assert (preds["BioSample_ID"].values == shap_df["BioSample_ID"].values).all()
    assert metrics["run_id"] == latest["latest_run_id"]
    assert metrics["antibiotic_ontology"] == "ARO_0000051"
    assert "test_lineage_disjoint" in metrics["metrics_by_split"]
    assert "reliability_diagrams" in cal
    assert meta["dataset_provenance"]["release"] == "2026-07"
    assert len(meta["artifact_hashes"]) == 4
