"""Tests for Phase 3 feature matrix traceability, leakage checks, and baseline invariants."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from bioresist.phase3_features import FORBIDDEN_LEAKAGE_TOKENS


def test_phase3_feature_matrix_and_baseline() -> None:
    cohort = pd.read_parquet("data/processed/tetracycline_clean_cohort.parquet")
    fmat = pd.read_parquet("data/processed/tetracycline_feature_matrix.parquet")
    fdict = json.loads(Path("reports/phase3/feature_dictionary.json").read_text(encoding="utf-8"))
    bspec = json.loads(Path("reports/phase3/baseline_spec.json").read_text(encoding="utf-8"))

    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    assert len(fmat) == len(cohort)
    assert (fmat[unit_cols].values == cohort[unit_cols].values).all()

    feature_names = [f["feature_name"] for f in fdict["amr_features"]] + [
        f["feature_name"] for f in fdict["meta_features"]
    ]
    assert len(feature_names) == fdict["num_features"]
    assert all(f in fmat.columns for f in feature_names)
    assert fmat[feature_names].isna().sum().sum() == 0

    for f in feature_names:
        assert not any(tok in f.lower() for tok in FORBIDDEN_LEAKAGE_TOKENS)

    assert set(fmat["rule_pred_functional"].unique()).issubset({0, 1})
    assert set(fmat["rule_pred_any_hit"].unique()).issubset({0, 1})
    assert bspec["primary_rule_name"] == "rule_pred_functional"
