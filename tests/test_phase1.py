"""Tests for Phase 1 feasibility audit outputs and screening invariants."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml


def test_phase1_outputs_exist_and_valid() -> None:
    manifest = json.loads(Path("data/raw/source_manifest.json").read_text(encoding="utf-8"))
    assert manifest["release"] == "2026-07"
    assert all(v["md5_verified"] is True for v in manifest["checksum_verification"].values())

    summary = pd.read_csv("reports/phase1/candidate_antibiotic_summary.csv")
    assert len(summary) > 10
    assert (summary["feasibility_tier"] == "GREEN").any()

    cfg = yaml.safe_load(Path("configs/cohort_selection_config.yaml").read_text(encoding="utf-8"))
    sel = cfg["selected_antibiotic"]
    assert sel["antibiotic_ontology"] == "ARO_0000051"
    assert sel["antibiotic_name"] == "tetracycline"
    assert sel["feasibility_tier"] == "GREEN"

    dd = json.loads(Path("reports/phase1/data_dictionary.json").read_text(encoding="utf-8"))
    assert "phenotype.parquet" in dd["views"]
    assert "genotype.parquet" in dd["views"]
    assert "phenotype_genotype_merged.parquet" in dd["views"]

    report_text = Path("reports/phase1/data_feasibility_report.md").read_text(encoding="utf-8")
    assert "PASSED (GREEN)" in report_text
    assert "tetracycline" in report_text
