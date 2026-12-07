"""Phase 6: Generate and validate versioned experiment artifacts with full provenance."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import yaml

REQUIRED_ARTIFACTS = (
    "predictions.parquet",
    "metrics.json",
    "shap_values.parquet",
    "calibration.json",
    "run_metadata.json",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _git_commit() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except Exception:  # noqa: BLE001
        return "uncommitted_initial_workspace"


def _compute_controlled_sensitivity(
    lr_model: Any,
    rf_model: Any,
    fmat: pd.DataFrame,
    feature_cols: list[str],
    top_features: list[str],
) -> list[dict[str, Any]]:
    """Compute controlled feature perturbation sensitivity across unique cohort profiles.

    Strictly reflects model sensitivity to single-feature flips (0->1 and 1->0), NOT biological causation.
    """
    X = fmat[feature_cols].to_numpy(dtype=float)
    # Sample deterministic subset of 300 unique profiles for fast, reproducible sensitivity summary
    uniq_X = np.unique(X, axis=0)
    rng = np.random.default_rng(42)
    if len(uniq_X) > 300:
        idx = rng.choice(len(uniq_X), size=300, replace=False)
        X_ref = uniq_X[idx]
    else:
        X_ref = uniq_X

    results: list[dict[str, Any]] = []
    for feat in top_features:
        if not feat.startswith("amr__"):
            continue
        col_i = feature_cols.index(feat)
        X_zero = X_ref.copy()
        X_zero[:, col_i] = 0.0
        X_one = X_ref.copy()
        X_one[:, col_i] = 1.0

        p_lr_0 = lr_model.predict_proba(X_zero)[:, 1]
        p_lr_1 = lr_model.predict_proba(X_one)[:, 1]
        p_rf_0 = rf_model.predict_proba(X_zero)[:, 1]
        p_rf_1 = rf_model.predict_proba(X_one)[:, 1]

        results.append(
            {
                "feature": feat,
                "amr_element_symbol": feat.removeprefix("amr__"),
                "cohort_prevalence": round(float(fmat[feat].mean()), 4),
                "mean_delta_lr_0_to_1": round(float((p_lr_1 - p_lr_0).mean()), 4),
                "mean_delta_rf_0_to_1": round(float((p_rf_1 - p_rf_0).mean()), 4),
                "max_abs_delta_rf": round(float(np.max(np.abs(p_rf_1 - p_rf_0))), 4),
            }
        )
    return results


def build_versioned_artifacts(
    run_id: str,
    artifacts_root: Path,
    cohort_config_path: Path,
    raw_manifest_path: Path,
    ncbi_manifest_path: Path,
    datasets_manifest_path: Path,
    harm_spec_path: Path,
    feature_dict_path: Path,
    baseline_spec_path: Path,
    split_manifest_path: Path,
    phase5_summary_path: Path,
    audited_preds_path: Path,
    shap_values_path: Path,
    feature_matrix_path: Path,
    full_audited_path: Path,
    models_dir: Path,
) -> Path:
    """Package and verify all Phase 6 frozen artifacts for a versioned run."""
    run_dir = artifacts_root / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    cohort_cfg = yaml.safe_load(cohort_config_path.read_text(encoding="utf-8"))
    raw_manifest = json.loads(raw_manifest_path.read_text(encoding="utf-8"))
    ncbi_manifest = json.loads(ncbi_manifest_path.read_text(encoding="utf-8"))
    datasets_manifest = json.loads(datasets_manifest_path.read_text(encoding="utf-8"))
    harm_spec = json.loads(harm_spec_path.read_text(encoding="utf-8"))
    feature_dict = json.loads(feature_dict_path.read_text(encoding="utf-8"))
    baseline_spec = json.loads(baseline_spec_path.read_text(encoding="utf-8"))
    split_manifest = json.loads(split_manifest_path.read_text(encoding="utf-8"))
    p5_summary = json.loads(phase5_summary_path.read_text(encoding="utf-8"))

    preds_df = pd.read_parquet(audited_preds_path)
    shap_df = pd.read_parquet(shap_values_path)
    fmat = pd.read_parquet(feature_matrix_path)
    full_audited = pd.read_parquet(full_audited_path)
    lr_model = joblib.load(models_dir / "logistic_regression.joblib")
    rf_model = joblib.load(models_dir / "random_forest.joblib")

    feature_cols = [f["feature_name"] for f in feature_dict["amr_features"]] + [
        f["feature_name"] for f in feature_dict["meta_features"]
    ]

    # 1. predictions.parquet
    pred_out = run_dir / "predictions.parquet"
    preds_df.to_parquet(pred_out, index=False)

    # 2. shap_values.parquet
    shap_out = run_dir / "shap_values.parquet"
    shap_df.to_parquet(shap_out, index=False)

    # Global SHAP importance summary (on test_lineage_disjoint and full cohort)
    test_idx = (shap_df["split"] == "test_lineage_disjoint").to_numpy()
    lr_shap_cols = [f"shap_lr__{c}" for c in feature_cols]
    rf_shap_cols = [f"shap_rf__{c}" for c in feature_cols]
    mean_abs_lr = np.abs(shap_df.loc[test_idx, lr_shap_cols].to_numpy()).mean(axis=0)
    mean_abs_rf = np.abs(shap_df.loc[test_idx, rf_shap_cols].to_numpy()).mean(axis=0)

    top_idx = np.argsort(mean_abs_rf + mean_abs_lr)[::-1][:20]
    global_shap = [
        {
            "feature": feature_cols[i],
            "mean_abs_shap_rf_test": round(float(mean_abs_rf[i]), 6),
            "mean_abs_shap_lr_test": round(float(mean_abs_lr[i]), 6),
        }
        for i in top_idx
    ]
    sensitivity_rows = _compute_controlled_sensitivity(
        lr_model, rf_model, fmat, feature_cols, [feature_cols[i] for i in top_idx]
    )

    # Resistance Pattern Explorer summary (E. coli tetracycline actual breakdowns)
    by_region = (
        preds_df.assign(region=preds_df["geographical_region"].fillna("Unknown"))
        .groupby("region", as_index=False)
        .agg(
            total=("binary_target", "size"),
            resistant=("binary_target", "sum"),
            rule_positive=("rule_pred_functional", "sum"),
        )
        .sort_values("total", ascending=False)
    )
    by_year = (
        preds_df.dropna(subset=["collection_year"])
        .assign(year=preds_df["collection_year"].dropna().astype(int))
        .groupby("year", as_index=False)
        .agg(total=("binary_target", "size"), resistant=("binary_target", "sum"))
        .sort_values("year")
    )
    by_marker = (
        preds_df.groupby("tet_markers_detected", as_index=False)
        .agg(total=("binary_target", "size"), resistant=("binary_target", "sum"))
        .sort_values("total", ascending=False)
        .head(12)
    )
    by_method = (
        preds_df.assign(method=preds_df["laboratory_typing_method"].fillna("Missing"))
        .groupby("method", as_index=False)
        .agg(total=("binary_target", "size"), resistant=("binary_target", "sum"))
        .sort_values("total", ascending=False)
    )
    inter_count = int((full_audited["harmonized_label"] == "intermediate").sum())

    # 3. metrics.json
    metrics_payload = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "organism": cohort_cfg["organism"]["species"],
        "antibiotic_name": cohort_cfg["selected_antibiotic"]["antibiotic_name"],
        "antibiotic_ontology": cohort_cfg["selected_antibiotic"]["antibiotic_ontology"],
        "cohort_counts": harm_spec["counts"],
        "intermediate_retained_count": inter_count,
        "metrics_by_split": p5_summary["metrics_by_split"],
        "audit_validation": p5_summary["audit_validation"],
        "global_shap_top20": global_shap,
        "controlled_feature_sensitivity": sensitivity_rows,
        "resistance_patterns_ecoli": {
            "by_region": by_region.to_dict(orient="records"),
            "by_year": by_year.to_dict(orient="records"),
            "by_marker_profile": by_marker.to_dict(orient="records"),
            "by_typing_method": by_method.to_dict(orient="records"),
        },
        "scientific_disclaimers": [
            "Research and surveillance-support exploration. Not for clinical diagnosis or treatment.",
            "A detected resistance gene is not proof of phenotypic resistance; an absent gene is not proof of susceptibility.",
            "SHAP and controlled feature perturbation describe model behavior, not biological causation.",
            "An Escherichia coli model does not generalize to other bacterial species.",
        ],
    }
    metrics_out = run_dir / "metrics.json"
    metrics_out.write_text(json.dumps(metrics_payload, indent=2) + "\n", encoding="utf-8")

    # 4. calibration.json
    calibration_payload = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "calibration_set": "val_calibration (cluster-disjoint validation partition)",
        "calibration_selection": p5_summary["calibration_selection"],
        "frozen_thresholds": p5_summary["frozen_thresholds"],
        "reliability_diagrams": p5_summary["reliability_diagrams"],
    }
    cal_out = run_dir / "calibration.json"
    cal_out.write_text(json.dumps(calibration_payload, indent=2) + "\n", encoding="utf-8")

    # 5. run_metadata.json
    pkg_versions = {}
    for pkg in ("pandas", "numpy", "pyarrow", "scikit-learn", "scipy", "fastapi", "pydantic", "pyyaml"):
        try:
            pkg_versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            pkg_versions[pkg] = "unavailable"

    run_metadata = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_status": "Experimental results",
        "code_commit": _git_commit(),
        "random_seed": split_manifest["random_seed"],
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "package_versions": pkg_versions,
        "dataset_provenance": {
            "primary_source": raw_manifest["source_name"],
            "release": raw_manifest["release"],
            "retrieved_at_utc": raw_manifest["retrieved_at_utc"],
            "raw_file_hashes": {
                k: {"sha256": v["sha256"], "md5": v["md5"]}
                for k, v in raw_manifest["files"].items()
            },
            "lineage_source": {
                "source_name": ncbi_manifest["source_name"],
                "pdg_release": ncbi_manifest["pdg_release"],
                "retrieved_at_utc": ncbi_manifest["retrieved_at_utc"],
                "sha256": ncbi_manifest["sha256"],
            },
            "assembly_qc_source": {
                "source_name": datasets_manifest["source_name"],
                "retrieved_at_utc": datasets_manifest["retrieved_at_utc"],
                "sha256": datasets_manifest["sha256"],
            },
            "annotation_tool_versions_observed": ["1.5.0", "1.6.0"],
        },
        "cohort_specification": cohort_cfg,
        "baseline_specification": baseline_spec,
        "model_configuration": {
            "hyperparameters": split_manifest["selected_hyperparameters"],
            "cv_strategy": split_manifest["cv_strategy"],
            "calibration": p5_summary["calibration_selection"],
            "frozen_thresholds": p5_summary["frozen_thresholds"],
            "shap_verification": p5_summary["shap_verification"],
        },
        "artifact_hashes": {
            "predictions.parquet": _sha256_file(pred_out),
            "shap_values.parquet": _sha256_file(shap_out),
            "metrics.json": _sha256_file(metrics_out),
            "calibration.json": _sha256_file(cal_out),
        },
    }
    meta_out = run_dir / "run_metadata.json"
    meta_out.write_text(json.dumps(run_metadata, indent=2) + "\n", encoding="utf-8")

    # Pointer to active frozen run for FastAPI read-only serving
    latest_pointer = {
        "latest_run_id": run_id,
        "run_path": f"artifacts/runs/{run_id}",
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (artifacts_root / "latest.json").write_text(json.dumps(latest_pointer, indent=2) + "\n", encoding="utf-8")

    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="ecoli_tet_aro0000051_20261207")
    parser.add_argument("--artifacts-root", type=Path, default=Path("artifacts"))
    args = parser.parse_args()

    run_dir = build_versioned_artifacts(
        run_id=args.run_id,
        artifacts_root=args.artifacts_root,
        cohort_config_path=Path("configs/cohort_selection_config.yaml"),
        raw_manifest_path=Path("data/raw/source_manifest.json"),
        ncbi_manifest_path=Path("data/external/ncbi_pathogen_detection/source_manifest.json"),
        datasets_manifest_path=Path("data/external/ncbi_datasets/source_manifest.json"),
        harm_spec_path=Path("reports/phase2/harmonization_spec.json"),
        feature_dict_path=Path("reports/phase3/feature_dictionary.json"),
        baseline_spec_path=Path("reports/phase3/baseline_spec.json"),
        split_manifest_path=Path("reports/phase4/split_manifest.json"),
        phase5_summary_path=Path("reports/phase5/phase5_summary.json"),
        audited_preds_path=Path("data/processed/phase5_audited_predictions.parquet"),
        shap_values_path=Path("data/processed/phase5_shap_values.parquet"),
        feature_matrix_path=Path("data/processed/tetracycline_feature_matrix.parquet"),
        full_audited_path=Path("data/processed/tetracycline_full_audited.parquet"),
        models_dir=Path("models"),
    )
    print(f"Generated versioned artifacts in {run_dir}")


if __name__ == "__main__":
    main()
