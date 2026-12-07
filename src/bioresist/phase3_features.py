"""Phase 3: Traceable genomic AMR feature matrix and antibiotic-specific rule-based baseline."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

NON_FUNCTIONAL_METHODS = {"INTERNAL_STOP", "PARTIALP", "PARTIAL_CONTIG_ENDP"}
FORBIDDEN_LEAKAGE_TOKENS = (
    "phenotype",
    "resistant",
    "susceptible",
    "clsi",
    "eucast",
    "measurement",
    "ecoff",
    "binary_target",
    "harmonized",
    "pds_cluster",
    "dq_",
    "country",
    "year",
    "database",
)


def _sanitize_feature_name(symbol: str) -> str:
    return f"amr__{symbol}"


def build_feature_matrix_and_baseline(
    cohort_path: Path,
    genotype_path: Path,
    processed_dir: Path,
    reports_dir: Path,
    min_non_tet_count: int = 10,
) -> dict[str, Any]:
    """Build traceable genomic AMR feature matrix and prespecified tetracycline rule baseline."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cohort = pd.read_parquet(cohort_path)
    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    assert cohort.duplicated(unit_cols).sum() == 0, "Cohort keys must be unique"

    geno = pd.read_parquet(genotype_path)
    geno = geno[geno["species"] == "Escherichia coli"].copy()
    geno["cov_num"] = pd.to_numeric(geno["reference_sequence_coverage"], errors="coerce").fillna(0.0)
    geno["id_num"] = pd.to_numeric(geno["reference_sequence_identity"], errors="coerce").fillna(0.0)

    # Restrict genotype hits to assemblies in clean cohort
    cohort_keys = cohort[["BioSample_ID", "assembly_ID"]].drop_duplicates()
    cg = geno.merge(cohort_keys, on=["BioSample_ID", "assembly_ID"], how="inner")

    # Determine traceable feature vocabulary:
    # 1) All TETRACYCLINE-class symbols regardless of prevalence
    # 2) All other symbols present in >= min_non_tet_count distinct isolates
    sym_iso_counts = cg.groupby("amr_element_symbol")["assembly_ID"].nunique()
    tet_symbols = set(cg.loc[cg["class"] == "TETRACYCLINE", "amr_element_symbol"].dropna().unique())
    frequent_symbols = set(sym_iso_counts[sym_iso_counts >= min_non_tet_count].index)
    selected_symbols = sorted(tet_symbols | frequent_symbols)

    # Build binary presence/absence matrix (10,092 x n_symbols)
    sub_cg = cg[cg["amr_element_symbol"].isin(selected_symbols)][
        ["BioSample_ID", "assembly_ID", "amr_element_symbol"]
    ].drop_duplicates()
    sub_cg["present"] = 1
    piv = sub_cg.pivot_table(
        index=["BioSample_ID", "assembly_ID"],
        columns="amr_element_symbol",
        values="present",
        fill_value=0,
        aggfunc="max",
    )
    piv = piv.reindex(columns=selected_symbols, fill_value=0)
    piv.columns = [_sanitize_feature_name(c) for c in piv.columns]
    piv = piv.reset_index()

    # Tetracycline hit quality & burden summary features
    tet_hits = cg[cg["class"] == "TETRACYCLINE"].copy()
    tet_hits["is_functional"] = (~tet_hits["amrfinderplus_method"].isin(NON_FUNCTIONAL_METHODS)) & (
        tet_hits["cov_num"] >= 80.0
    )
    tet_hits["is_partial_or_stop"] = tet_hits["amrfinderplus_method"].isin(NON_FUNCTIONAL_METHODS)

    tet_agg = (
        tet_hits.groupby(["BioSample_ID", "assembly_ID"], as_index=False)
        .agg(
            tet_meta__n_tet_hits=("amr_element_symbol", "size"),
            tet_meta__n_complete_tet_hits=("is_functional", "sum"),
            tet_meta__has_partial_or_stop_tet=("is_partial_or_stop", "max"),
            tet_meta__max_tet_identity=("id_num", "max"),
            tet_meta__max_tet_coverage=("cov_num", "max"),
            tet_markers_detected=("amr_element_symbol", lambda s: "|".join(sorted(set(s)))),
            tet_marker_methods=("amrfinderplus_method", lambda s: "|".join(sorted(set(s)))),
        )
    )
    tet_agg["tet_meta__has_partial_or_stop_tet"] = tet_agg["tet_meta__has_partial_or_stop_tet"].astype(int)

    efflux_hits = cg[cg["class"].isin(["EFFLUX", "MULTIDRUG"])]
    efflux_agg = (
        efflux_hits.groupby(["BioSample_ID", "assembly_ID"], as_index=False)
        .agg(tet_meta__n_efflux_multidrug_hits=("amr_element_symbol", "nunique"))
    )
    burden_agg = (
        cg.groupby(["BioSample_ID", "assembly_ID"], as_index=False)
        .agg(tet_meta__total_amr_gene_burden=("amr_element_symbol", "nunique"))
    )

    # Assemble complete feature + baseline table aligned 1:1 with cohort
    feat_df = cohort[unit_cols].merge(piv, on=["BioSample_ID", "assembly_ID"], how="left")
    amr_cols = [_sanitize_feature_name(s) for s in selected_symbols]
    feat_df[amr_cols] = feat_df[amr_cols].fillna(0).astype(int)

    feat_df = (
        feat_df.merge(tet_agg, on=["BioSample_ID", "assembly_ID"], how="left")
        .merge(efflux_agg, on=["BioSample_ID", "assembly_ID"], how="left")
        .merge(burden_agg, on=["BioSample_ID", "assembly_ID"], how="left")
    )

    meta_num_cols = [
        "tet_meta__n_tet_hits",
        "tet_meta__n_complete_tet_hits",
        "tet_meta__has_partial_or_stop_tet",
        "tet_meta__max_tet_identity",
        "tet_meta__max_tet_coverage",
        "tet_meta__n_efflux_multidrug_hits",
        "tet_meta__total_amr_gene_burden",
    ]
    for col in meta_num_cols:
        feat_df[col] = feat_df[col].fillna(0)
    for int_col in (
        "tet_meta__n_tet_hits",
        "tet_meta__n_complete_tet_hits",
        "tet_meta__has_partial_or_stop_tet",
        "tet_meta__n_efflux_multidrug_hits",
        "tet_meta__total_amr_gene_burden",
    ):
        feat_df[int_col] = feat_df[int_col].astype(int)

    feat_df["tet_markers_detected"] = feat_df["tet_markers_detected"].fillna("NONE")
    feat_df["tet_marker_methods"] = feat_df["tet_marker_methods"].fillna("NONE")

    # Prespecified Rule-Based Comparator Baseline (computed strictly from genomic annotations)
    feat_df["rule_pred_functional"] = (feat_df["tet_meta__n_complete_tet_hits"] >= 1).astype(int)
    feat_df["rule_pred_any_hit"] = (feat_df["tet_meta__n_tet_hits"] >= 1).astype(int)

    feature_cols = amr_cols + meta_num_cols
    # Leakage invariant check
    for fcol in feature_cols:
        low = fcol.lower()
        assert not any(tok in low for tok in FORBIDDEN_LEAKAGE_TOKENS), f"Potential leakage feature: {fcol}"
    assert feat_df[feature_cols].isna().sum().sum() == 0, "Feature matrix must have zero missing values"

    # Save versioned feature matrix + baseline predictions
    out_matrix_path = processed_dir / "tetracycline_feature_matrix.parquet"
    feat_df.to_parquet(out_matrix_path, index=False)

    # Feature dictionary with provenance (gene_symbol, class, subclass, element_subtype, prevalence)
    sym_meta = (
        cg[cg["amr_element_symbol"].isin(selected_symbols)]
        .groupby("amr_element_symbol", as_index=False)
        .agg(
            gene_symbol=("gene_symbol", "first"),
            element_subtype=("element_subtype", "first"),
            amr_class=("class", "first"),
            amr_subclass=("subclass", "first"),
            isolate_count=("assembly_ID", "nunique"),
        )
    )
    feature_dict: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "num_rows": int(len(feat_df)),
        "num_features": len(feature_cols),
        "num_amr_element_features": len(amr_cols),
        "num_tet_meta_features": len(meta_num_cols),
        "amr_features": [
            {
                "feature_name": _sanitize_feature_name(r["amr_element_symbol"]),
                "amr_element_symbol": r["amr_element_symbol"],
                "gene_symbol": r["gene_symbol"],
                "element_subtype": r["element_subtype"],
                "class": r["amr_class"],
                "subclass": r["amr_subclass"],
                "cohort_isolate_count": int(r["isolate_count"]),
                "cohort_prevalence": round(float(r["isolate_count"]) / len(feat_df), 4),
            }
            for _, r in sym_meta.sort_values("isolate_count", ascending=False).iterrows()
        ],
        "meta_features": [
            {"feature_name": "tet_meta__n_tet_hits", "description": "Count of TETRACYCLINE-class AMRFinderPlus hits"},
            {"feature_name": "tet_meta__n_complete_tet_hits", "description": "Count of functional TETRACYCLINE hits (coverage>=80% and not PARTIAL/INTERNAL_STOP)"},
            {"feature_name": "tet_meta__has_partial_or_stop_tet", "description": "Indicator for partial or internal-stop TETRACYCLINE hit"},
            {"feature_name": "tet_meta__max_tet_identity", "description": "Maximum sequence identity (%) among TETRACYCLINE hits"},
            {"feature_name": "tet_meta__max_tet_coverage", "description": "Maximum sequence coverage (%) among TETRACYCLINE hits"},
            {"feature_name": "tet_meta__n_efflux_multidrug_hits", "description": "Count of distinct EFFLUX/MULTIDRUG elements"},
            {"feature_name": "tet_meta__total_amr_gene_burden", "description": "Total distinct AMR elements detected across all drug classes"},
        ],
    }
    (reports_dir / "feature_dictionary.json").write_text(json.dumps(feature_dict, indent=2) + "\n", encoding="utf-8")

    # Baseline specification
    baseline_spec = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "antibiotic_name": "tetracycline",
        "antibiotic_ontology": "ARO_0000051",
        "primary_rule_name": "rule_pred_functional",
        "primary_rule_definition": (
            "Predict Resistant (1) if >= 1 AMRFinderPlus class=='TETRACYCLINE' marker is detected "
            "with reference_sequence_coverage >= 80.0 and amrfinderplus_method not in "
            "{'INTERNAL_STOP', 'PARTIALP', 'PARTIAL_CONTIG_ENDP'}; otherwise Susceptible (0)."
        ),
        "sensitivity_rule_name": "rule_pred_any_hit",
        "sensitivity_rule_definition": "Predict Resistant (1) if >= 1 AMRFinderPlus class=='TETRACYCLINE' hit is present regardless of truncation or stop codon.",
        "scientific_caveat": (
            "The ML models and this rule-based baseline both consume AMRFinderPlus genotype annotations "
            "from EMBL-EBI AMR Portal genotype.parquet. Therefore, this comparator measures whether ML "
            "adds predictive value over prespecified marker rules, NOT independent biological validation."
        ),
        "cohort_rule_counts": {
            "rule_pred_functional_pos": int(feat_df["rule_pred_functional"].sum()),
            "rule_pred_any_hit_pos": int(feat_df["rule_pred_any_hit"].sum()),
        },
    }
    (reports_dir / "baseline_spec.json").write_text(json.dumps(baseline_spec, indent=2) + "\n", encoding="utf-8")

    # Collinearity & tool-version QC diagnostics (diagnostic only — no target tuning!)
    X_mat = feat_df[feature_cols].to_numpy(dtype=float)
    stds = X_mat.std(axis=0)
    non_const_idx = np.where(stds > 0)[0]
    corr_matrix = np.corrcoef(X_mat[:, non_const_idx], rowvar=False)
    high_corr_pairs: list[dict[str, Any]] = []
    for i in range(len(non_const_idx)):
        for j in range(i + 1, len(non_const_idx)):
            r_val = float(corr_matrix[i, j])
            if abs(r_val) >= 0.85:
                high_corr_pairs.append(
                    {
                        "feature_a": feature_cols[non_const_idx[i]],
                        "feature_b": feature_cols[non_const_idx[j]],
                        "pearson_r": round(r_val, 4),
                    }
                )
    high_corr_pairs.sort(key=lambda d: abs(d["pearson_r"]), reverse=True)

    # Tool version batch diagnostic
    ver_check = cohort[["BioSample_ID", "assembly_ID", "annotation_tool_version", "binary_target"]].merge(
        feat_df[["BioSample_ID", "assembly_ID", "tet_meta__total_amr_gene_burden", "rule_pred_functional"]],
        on=["BioSample_ID", "assembly_ID"],
    )
    ver_summary = (
        ver_check.groupby("annotation_tool_version", dropna=False)
        .agg(
            n_isolates=("binary_target", "size"),
            resistant_rate=("binary_target", "mean"),
            rule_pos_rate=("rule_pred_functional", "mean"),
            mean_amr_burden=("tet_meta__total_amr_gene_burden", "mean"),
        )
        .reset_index()
    )

    corr_lines = "\n".join(
        f"| `{p['feature_a']}` | `{p['feature_b']}` | {p['pearson_r']:.4f} |"
        for p in high_corr_pairs[:15]
    ) or "| (none) | — | — |"
    ver_lines = "\n".join(
        f"| `{r['annotation_tool_version']}` | {int(r['n_isolates']):,} | {r['resistant_rate']*100:.1f}% | {r['rule_pos_rate']*100:.1f}% | {r['mean_amr_burden']:.2f} |"
        for _, r in ver_summary.iterrows()
    )

    qc_md = f"""# Phase 3 — Genomic Feature Matrix & Baseline QC Report

**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}  
**Input Cohort:** `{cohort_path.as_posix()}` ({len(feat_df):,} unique *E. coli* isolates)  
**Output Matrix:** `{out_matrix_path.as_posix()}`

---

## 1. Feature Matrix Summary

- **Total observations:** {len(feat_df):,} (exact 1:1 alignment with clean cohort keys)
- **Total features:** {len(feature_cols)} ({len(amr_cols)} binary AMR element presence features + {len(meta_num_cols)} tetracycline hit-quality/burden summary features)
- **Missing values across all feature columns:** 0 (explicit absence = 0 verified for isolates matched in `genotype.parquet`)
- **Zero-leakage verification:** Passed (no phenotype, MIC, AST standard, database, year, country, PDS cluster, or DQ columns included in features)
- **Tetracycline-class features retained (including rare determinants):** `{sorted(tet_symbols)}`

---

## 2. Prespecified Rule-Based Marker Baseline

- **Primary rule (`rule_pred_functional`):** Predict Resistant (1) if >= 1 `class == 'TETRACYCLINE'` hit has `reference_sequence_coverage >= 80.0` and `amrfinderplus_method` not in `{{INTERNAL_STOP, PARTIALP, PARTIAL_CONTIG_ENDP}}`. Positive predictions across full cohort: **{int(feat_df['rule_pred_functional'].sum()):,} / {len(feat_df):,}**.
- **Sensitivity rule (`rule_pred_any_hit`):** Any `class == 'TETRACYCLINE'` hit regardless of truncation/stop. Positive predictions: **{int(feat_df['rule_pred_any_hit'].sum()):,} / {len(feat_df):,}**.
- **Circularity disclosure:** Both ML models and the rule baseline use AMRFinderPlus annotations from `genotype.parquet`; therefore, the baseline tests whether ML improves on deterministic marker rules and does **not** constitute independent biological validation.

---

## 3. Correlated Feature Pairs (`|r| >= 0.85`)

High collinearity among co-located plasmid/transposon genes and summary counts is expected in bacterial genomics and informs SHAP interpretation (attribution can split across correlated features rather than indicating biological causation):

| Feature A | Feature B | Pearson r |
|---|---|---:|
{corr_lines}

*(Total pairs with `|r| >= 0.85`: {len(high_corr_pairs)})*

---

## 4. AMRFinderPlus Annotation Tool Version Diagnostic

| `annotation_tool_version` | Isolates | Resistant Rate | Rule-Baseline Positive Rate | Mean AMR Gene Burden |
|---|---:|---:|---:|---:|
{ver_lines}

---

## 5. Phase 3 Acceptance Gate Verification

- [x] Every feature is traceable in `reports/phase3/feature_dictionary.json`.
- [x] Observation unit `(BioSample_ID, assembly_ID, antibiotic_ontology)` matches Phase 2 clean cohort 1:1 with zero missing values.
- [x] Leakage check passed (no target, AST, cluster, or metadata columns in feature matrix).
- [x] Antibiotic-specific rule-based baseline prespecified in `reports/phase3/baseline_spec.json`.

**Phase 3 Gate Result:** **PASSED** — Ready for Phase 4 (Lineage-aware modelling).
"""
    (reports_dir / "feature_qc_report.md").write_text(qc_md, encoding="utf-8")

    return {
        "num_rows": int(len(feat_df)),
        "num_features": len(feature_cols),
        "high_corr_pairs": len(high_corr_pairs),
        "rule_functional_positives": int(feat_df["rule_pred_functional"].sum()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, default=Path("data/processed/tetracycline_clean_cohort.parquet"))
    parser.add_argument("--genotype", type=Path, default=Path("data/raw/genotype.parquet"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--reports-dir", type=Path, default=Path("reports/phase3"))
    args = parser.parse_args()
    summary = build_feature_matrix_and_baseline(
        cohort_path=args.cohort,
        genotype_path=args.genotype,
        processed_dir=args.processed_dir,
        reports_dir=args.reports_dir,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
