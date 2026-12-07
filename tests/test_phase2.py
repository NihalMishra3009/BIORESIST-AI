"""Tests for Phase 2 QC, duplicate/conflict resolution, and phenotype harmonization."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def test_phase2_outputs_and_invariants() -> None:
    clean = pd.read_parquet("data/processed/tetracycline_clean_cohort.parquet")
    full = pd.read_parquet("data/processed/tetracycline_full_audited.parquet")
    excl = pd.read_csv("reports/phase2/exclusion_log.csv")
    spec = json.loads(Path("reports/phase2/harmonization_spec.json").read_text(encoding="utf-8"))

    # Unique observation unit invariant
    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    assert clean.duplicated(unit_cols).sum() == 0
    assert full.duplicated(unit_cols).sum() == 0

    # Binary label integrity (no I, SDD, or nulls in clean cohort)
    assert set(clean["harmonized_label"].unique()) == {"resistant", "susceptible"}
    assert set(clean["binary_target"].unique()) == {0, 1}
    assert clean["label_source"].isin(["clsi_updated", "original_phenotype_fallback"]).all()

    # Conflict units excluded and logged
    assert (excl["exclusion_reason"] == "irreconcilable_ast_conflict").sum() >= 2

    # Intermediate units retained in full audited file
    inter_full = (full["harmonized_label"] == "intermediate").sum()
    assert inter_full == spec["counts"]["retained_intermediate_units"]
    assert inter_full > 0

    # Preserved metadata columns present
    for col in (
        "resistance_phenotype",
        "Updated_phenotype_CLSI",
        "Updated_phenotype_EUCAST",
        "measurement",
        "measurement_sign",
        "measurement_units",
        "ast_standard",
        "laboratory_typing_method",
        "collection_year",
        "used_ECOFF",
        "pds_cluster",
        "dq_any_quality_flag",
    ):
        assert col in clean.columns
