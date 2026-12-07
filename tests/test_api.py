"""API contract and read-only enforcement tests for Phase 7 FastAPI service."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.artifact_loader import PROJECT_ROOT, get_artifacts_root, load_latest_run
from app.main import app


def test_latest_run_discovery_independent_of_cwd(monkeypatch) -> None:
    load_latest_run.cache_clear()
    monkeypatch.delenv("BIORESIST_ARTIFACTS_DIR", raising=False)
    monkeypatch.chdir(PROJECT_ROOT / "backend")

    resolved_root = get_artifacts_root()
    assert resolved_root == (PROJECT_ROOT / "artifacts").resolve()

    client = TestClient(app)
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["artifacts_ready"] is True
    assert r_health.json()["active_run_id"] == "ecoli_tet_aro0000051_20261207"

    r_meta = client.get("/api/runs/latest/metadata")
    assert r_meta.status_code == 200
    assert r_meta.json()["artifacts_ready"] is True
    assert r_meta.json()["metadata"]["run_id"] == "ecoli_tet_aro0000051_20261207"

    r_metrics = client.get("/api/runs/latest/metrics")
    assert r_metrics.status_code == 200
    assert r_metrics.json()["artifacts_ready"] is True
    assert r_metrics.json()["metrics"]["antibiotic_ontology"] == "ARO_0000051"

    # Also ensure sample SHAP feature values still resolve from backend/ CWD
    r_preds = client.get("/api/runs/latest/predictions?limit=1")
    bs_id = r_preds.json()["items"][0]["BioSample_ID"]
    r_sample = client.get(f"/api/runs/latest/samples/{bs_id}")
    assert r_sample.status_code == 200
    assert len(r_sample.json()["shap_explanation"]["rf_top_drivers"]) > 0
    assert r_sample.json()["shap_explanation"]["rf_top_drivers"][0]["feature_value"] is not None


def test_missing_required_artifact_does_not_bypass_validation(tmp_path, monkeypatch) -> None:
    load_latest_run.cache_clear()
    run_dir = tmp_path / "runs" / "incomplete_run"
    run_dir.mkdir(parents=True)
    (tmp_path / "latest.json").write_text(
        json.dumps({"latest_run_id": "incomplete_run", "run_path": str(run_dir)}),
        encoding="utf-8",
    )
    (run_dir / "run_metadata.json").write_text("{}", encoding="utf-8")
    # Missing metrics.json, predictions.parquet, shap_values.parquet, calibration.json
    monkeypatch.setenv("BIORESIST_ARTIFACTS_DIR", str(tmp_path))

    client = TestClient(app)
    r = client.get("/api/runs/latest/metadata")
    assert r.status_code == 200
    assert r.json()["artifacts_ready"] is False
    assert r.json()["metadata"] is None
    load_latest_run.cache_clear()


def test_api_read_only_routes_and_real_artifacts() -> None:
    load_latest_run.cache_clear()
    client = TestClient(app)

    # Read-only health check
    r = client.get("/api/health")
    assert r.status_code == 200
    health = r.json()
    assert health["read_only"] is True
    assert health["artifacts_ready"] is True
    assert health["data_status"] == "Experimental results"

    # Mutating methods must be rejected (no training/mutation endpoints)
    for route in ("/api/health", "/api/runs/latest/metrics", "/api/runs/latest/predictions"):
        assert client.post(route, json={}).status_code == 405

    # Metadata & metrics match frozen artifacts
    latest = json.loads(Path("artifacts/latest.json").read_text(encoding="utf-8"))
    run_dir = Path(latest["run_path"])
    disk_metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))

    r_meta = client.get("/api/runs/latest/metadata")
    assert r_meta.status_code == 200
    assert r_meta.json()["metadata"]["run_id"] == latest["latest_run_id"]

    r_metrics = client.get("/api/runs/latest/metrics")
    assert r_metrics.status_code == 200
    assert r_metrics.json()["metrics"]["metrics_by_split"] == disk_metrics["metrics_by_split"]

    r_cal = client.get("/api/runs/latest/calibration")
    assert r_cal.status_code == 200
    assert "reliability_diagrams" in r_cal.json()["calibration"]

    r_sens = client.get("/api/runs/latest/sensitivity")
    assert r_sens.status_code == 200
    assert len(r_sens.json()["controlled_feature_sensitivity"]) > 0

    r_pat = client.get("/api/runs/latest/patterns")
    assert r_pat.status_code == 200
    assert "Future" in r_pat.json()["multi_species_status"]

    # Pagination & sample report lookup
    r_preds = client.get("/api/runs/latest/predictions?split=test_lineage_disjoint&limit=10")
    assert r_preds.status_code == 200
    pdata = r_preds.json()
    assert pdata["total_matching"] == 845
    assert len(pdata["items"]) == 10

    sample_bs = pdata["items"][0]["BioSample_ID"]
    r_sample = client.get(f"/api/runs/latest/samples/{sample_bs}")
    assert r_sample.status_code == 200
    sdata = r_sample.json()
    assert sdata["BioSample_ID"] == sample_bs
    assert sdata["shap_explanation"]["precomputed"] is True
    assert "model_rf_vs_ast" in sdata["three_comparisons"]
    assert "data_quality" in sdata["three_review_reasons"]


def test_api_awaiting_experiment_output_when_missing_artifacts(tmp_path, monkeypatch) -> None:
    load_latest_run.cache_clear()
    monkeypatch.setenv("BIORESIST_ARTIFACTS_DIR", str(tmp_path))
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["artifacts_ready"] is False
    assert r_health.json()["data_status"] == "Awaiting experiment output"

    r_metrics = client.get("/api/runs/latest/metrics")
    assert r_metrics.status_code == 200
    assert r_metrics.json()["data_status"] == "Awaiting experiment output"

    load_latest_run.cache_clear()


def test_search_literal_marker_and_corrupt_artifact_graceful_handling(tmp_path, monkeypatch) -> None:
    load_latest_run.cache_clear()
    monkeypatch.delenv("BIORESIST_ARTIFACTS_DIR", raising=False)
    client = TestClient(app)

    # Searching marker with parentheses or regex metacharacters must treat query literally
    r_tet = client.get("/api/runs/latest/predictions?search=tet(A)&limit=5")
    assert r_tet.status_code == 200
    assert r_tet.json()["total_matching"] == 2261

    r_bracket = client.get("/api/runs/latest/predictions?search=[")
    assert r_bracket.status_code == 200
    assert r_bracket.json()["total_matching"] == 0

    # Corrupt artifact file must degrade gracefully to Awaiting experiment output (never HTTP 500)
    run_dir = tmp_path / "runs" / "corrupt_run"
    run_dir.mkdir(parents=True)
    (tmp_path / "latest.json").write_text(
        json.dumps({"latest_run_id": "corrupt_run", "run_path": str(run_dir)}),
        encoding="utf-8",
    )
    for f in ("predictions.parquet", "metrics.json", "shap_values.parquet", "run_metadata.json"):
        (run_dir / f).write_text("{}", encoding="utf-8")
    (run_dir / "calibration.json").write_text("{invalid json", encoding="utf-8")

    monkeypatch.setenv("BIORESIST_ARTIFACTS_DIR", str(tmp_path))
    load_latest_run.cache_clear()
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["artifacts_ready"] is False
    assert r_health.json()["data_status"] == "Awaiting experiment output"
    r_ready = client.get("/api/ready")
    assert r_ready.status_code == 503
    assert r_ready.json()["ready"] is False
    load_latest_run.cache_clear()


def test_readiness_endpoint_and_artifacts_dir_env(tmp_path, monkeypatch) -> None:
    load_latest_run.cache_clear()
    monkeypatch.delenv("BIORESIST_ARTIFACTS_DIR", raising=False)
    monkeypatch.delenv("ARTIFACTS_DIR", raising=False)
    client = TestClient(app)

    r_ready = client.get("/api/ready")
    assert r_ready.status_code == 200
    body = r_ready.json()
    assert body["ready"] is True
    assert body["status"] == "ready"
    assert body["active_run_id"] == "ecoli_tet_aro0000051_20261207"
    assert body["checks"]["required_files_present"] is True
    assert body["checks"]["artifacts_readable"] is True

    # ARTIFACTS_DIR alias works when BIORESIST_ARTIFACTS_DIR is unset
    monkeypatch.setenv("ARTIFACTS_DIR", str(tmp_path))
    load_latest_run.cache_clear()
    r_not_ready = client.get("/api/ready")
    assert r_not_ready.status_code == 503
    assert r_not_ready.json()["ready"] is False
    load_latest_run.cache_clear()
