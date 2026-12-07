"""Tests for Phase 4 lineage-aware split integrity and model training invariants."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def test_phase4_lineage_split_integrity_and_models() -> None:
    splits = pd.read_parquet("data/processed/tetracycline_splits.parquet")
    preds = pd.read_parquet("data/processed/phase4_raw_predictions.parquet")
    manifest = json.loads(Path("reports/phase4/split_manifest.json").read_text(encoding="utf-8"))

    assert len(splits) == len(preds)
    assert set(splits["split"].unique()) == {
        "train",
        "val_calibration",
        "test_lineage_disjoint",
        "unknown_lineage_audit",
    }

    # Zero cluster leakage across train/val/test
    tr_c = set(splits.loc[splits["split"] == "train", "pds_cluster"].dropna())
    va_c = set(splits.loc[splits["split"] == "val_calibration", "pds_cluster"].dropna())
    te_c = set(splits.loc[splits["split"] == "test_lineage_disjoint", "pds_cluster"].dropna())
    assert len(tr_c & va_c) == 0
    assert len(tr_c & te_c) == 0
    assert len(va_c & te_c) == 0

    # Unclustered isolates must never be in lineage-disjoint splits
    unclustered = splits[~splits["has_pds_cluster"]]
    assert (unclustered["split"] == "unknown_lineage_audit").all()

    # Valid probabilities
    assert preds["p_raw_lr"].between(0.0, 1.0).all()
    assert preds["p_raw_rf"].between(0.0, 1.0).all()
    assert manifest["leakage_checks"]["zero_cluster_overlap_train_val_test"] is True
