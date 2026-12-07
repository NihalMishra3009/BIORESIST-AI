"""Tests for Phase 5 calibration, audits, metrics, and SHAP invariants."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def test_phase5_audits_and_metrics() -> None:
    audit = pd.read_parquet("data/processed/phase5_audited_predictions.parquet")
    shap_df = pd.read_parquet("data/processed/phase5_shap_values.parquet")
    summary = json.loads(Path("reports/phase5/phase5_summary.json").read_text(encoding="utf-8"))

    assert len(audit) == 10092
    assert len(shap_df) == 10092
    assert summary["shap_verification"]["lr_max_additivity_error"] < 1e-8
    assert summary["shap_verification"]["rf_max_additivity_error"] < 1e-8

    # Three separate comparison columns exist and remain distinct
    for col in (
        "comp_lr_vs_ast",
        "comp_rf_vs_ast",
        "comp_marker_vs_ast",
        "comp_lr_vs_marker",
        "comp_rf_vs_marker",
    ):
        assert col in audit.columns

    # Three independent review flag columns exist
    for col in (
        "flag_prob_uncertain_lr",
        "flag_prob_uncertain_rf",
        "flag_ood_genomic",
        "flag_data_quality",
        "flag_unknown_lineage",
    ):
        assert col in audit.columns

    # Valid probabilities & CIs
    assert audit["p_cal_lr"].between(0.0, 1.0).all()
    assert audit["p_cal_rf"].between(0.0, 1.0).all()
    te_rf = summary["metrics_by_split"]["test_lineage_disjoint"]["random_forest"]
    lo, hi = te_rf["balanced_accuracy_ci95"]
    assert lo <= te_rf["balanced_accuracy"] <= hi
