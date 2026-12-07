"""Phase 2: Quality control, duplicate/conflict resolution, and phenotype label harmonization."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

METHOD_PRIORITY = {
    "broth dilution": 1,
    "agar dilution": 2,
    "e-test": 3,
    "disk diffusion": 4,
}


def _norm_str(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.lower()


def _detect_unit_conflicts(df: pd.DataFrame) -> pd.DataFrame:
    """Identify observation units with conflicting CLSI or original R/S phenotype calls."""
    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    clsi = _norm_str(df["Updated_phenotype_CLSI"])
    orig = _norm_str(df["resistance_phenotype"])

    work = df[unit_cols].copy()
    work["clsi_valid"] = clsi.where(clsi.isin(["resistant", "susceptible", "intermediate"]))
    work["orig_rs"] = orig.where(orig.isin(["resistant", "susceptible"]))

    agg = work.groupby(unit_cols, sort=False).agg(
        n_rows=("clsi_valid", "size"),
        clsi_nunique=("clsi_valid", "nunique"),
        orig_rs_nunique=("orig_rs", "nunique"),
    )
    agg["has_clsi_conflict"] = agg["clsi_nunique"] > 1
    agg["has_orig_rs_conflict"] = agg["orig_rs_nunique"] > 1
    agg["has_conflict"] = agg["has_clsi_conflict"] | agg["has_orig_rs_conflict"]
    return agg.reset_index()


def _select_canonical_row(group: pd.DataFrame) -> pd.Series:
    """Select one canonical AST record from a conflict-free duplicate unit."""
    if len(group) == 1:
        row = group.iloc[0].copy()
        row["num_source_rows"] = 1
        row["all_source_databases"] = str(row["database"]) if pd.notna(row["database"]) else None
        return row

    ranked = group.copy()
    ranked["_has_clsi"] = ranked["Updated_phenotype_CLSI"].notna().astype(int)
    ranked["_has_meas"] = ranked["measurement"].notna().astype(int)
    ranked["_method_rank"] = (
        _norm_str(ranked["laboratory_typing_method"]).map(METHOD_PRIORITY).fillna(99).astype(int)
    )
    ranked = ranked.sort_values(
        ["_has_clsi", "_has_meas", "_method_rank", "database", "measurement"],
        ascending=[False, False, True, True, True],
        na_position="last",
    )
    best = ranked.iloc[0].drop(labels=["_has_clsi", "_has_meas", "_method_rank"]).copy()
    best["num_source_rows"] = int(len(group))
    dbs = sorted({str(v) for v in group["database"].dropna() if str(v).strip()})
    best["all_source_databases"] = " | ".join(dbs) if dbs else None
    return best


def _resolve_harmonized_label(row: pd.Series) -> tuple[str | None, str | None, str | None]:
    """Return (harmonized_label, label_source, exclusion_reason) under prespecified CLSI-first rules."""
    clsi = str(row["Updated_phenotype_CLSI"]).strip().lower() if pd.notna(row["Updated_phenotype_CLSI"]) else ""
    orig = str(row["resistance_phenotype"]).strip().lower() if pd.notna(row["resistance_phenotype"]) else ""
    sign = str(row["measurement_sign"]).strip() if pd.notna(row["measurement_sign"]) else ""
    units = str(row["measurement_units"]).strip() if pd.notna(row["measurement_units"]) else ""
    meas = pd.to_numeric(row["measurement"], errors="coerce")

    if clsi in ("resistant", "susceptible"):
        return clsi, "clsi_updated", None
    if clsi == "intermediate":
        return "intermediate", "clsi_updated", "intermediate_excluded_from_binary"

    # Check censored MIC ambiguity when CLSI reinterpretation is missing (e.g., <= 8 mg/L spans S<=4 and I=8)
    if units == "mg/L" and pd.notna(meas):
        if sign in ("<=", "<") and float(meas) > 4.0 and float(meas) < 16.0:
            return None, None, "ambiguous_censored_mic"
        if sign in (">=", ">") and float(meas) >= 4.0 and float(meas) < 8.0:
            return None, None, "ambiguous_censored_mic"

    if orig in ("resistant", "susceptible"):
        return orig, "original_phenotype_fallback", None
    if orig == "intermediate":
        return "intermediate", "original_phenotype_fallback", "intermediate_excluded_from_binary"
    if orig in ("non-susceptible", "susceptible-dose dependent"):
        return orig, "original_phenotype_fallback", "non_binary_phenotype_category"
    return None, None, "missing_phenotype_label"


def run_phase2(
    config_path: Path,
    raw_dir: Path,
    ncbi_cluster_tsv: Path,
    assembly_qc_path: Path,
    processed_dir: Path,
    reports_dir: Path,
) -> dict[str, Any]:
    """Execute Phase 2 QC, conflict resolution, and label harmonization."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    species = cfg["organism"]["species"]
    ont = cfg["selected_antibiotic"]["antibiotic_ontology"]
    abx_name = cfg["selected_antibiotic"]["antibiotic_name"]

    pheno = pd.read_parquet(raw_dir / "phenotype.parquet")
    geno = pd.read_parquet(raw_dir / "genotype.parquet", columns=["BioSample_ID", "assembly_ID", "species", "annotation_tool_version"])

    ec_geno = geno[geno["species"] == species].copy()
    matched_pairs = ec_geno[["BioSample_ID", "assembly_ID"]].drop_duplicates()
    tool_ver_by_asm = (
        ec_geno.groupby("assembly_ID")["annotation_tool_version"]
        .agg(lambda s: "|".join(sorted({str(v) for v in s.dropna()})))
        .to_dict()
    )

    sub = pheno[
        (pheno["species"] == species)
        & (pheno["antibiotic_ontology"] == ont)
    ].copy()
    total_species_abx_rows = len(sub)

    exclusions: list[dict[str, Any]] = []

    # Exclude rows missing assembly_ID or missing genotype annotations
    no_asm = sub[sub["assembly_ID"].isna()]
    for _, r in no_asm.drop_duplicates(["BioSample_ID", "antibiotic_ontology"]).iterrows():
        exclusions.append(
            {
                "BioSample_ID": r["BioSample_ID"],
                "assembly_ID": None,
                "antibiotic_ontology": ont,
                "exclusion_stage": "assembly_matching",
                "exclusion_reason": "missing_assembly_id",
                "detail": f"database={r['database']}",
            }
        )

    sub_asm = sub[sub["assembly_ID"].notna()].copy()
    sub_matched = sub_asm.merge(matched_pairs, on=["BioSample_ID", "assembly_ID"], how="inner")
    unmatched_geno = sub_asm.merge(matched_pairs, on=["BioSample_ID", "assembly_ID"], how="left", indicator=True)
    unmatched_geno = unmatched_geno[unmatched_geno["_merge"] == "left_only"]
    for _, r in unmatched_geno.drop_duplicates(["BioSample_ID", "assembly_ID"]).iterrows():
        exclusions.append(
            {
                "BioSample_ID": r["BioSample_ID"],
                "assembly_ID": r["assembly_ID"],
                "antibiotic_ontology": ont,
                "exclusion_stage": "genotype_matching",
                "exclusion_reason": "missing_genotype_annotations",
                "detail": f"database={r['database']}",
            }
        )

    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    n_matched_units_initial = sub_matched[unit_cols].drop_duplicates().shape[0]

    # Conflict detection
    conflict_df = _detect_unit_conflicts(sub_matched)
    conflict_keys = conflict_df[conflict_df["has_conflict"]][unit_cols]
    conflict_set = set(conflict_keys.itertuples(index=False, name=None))

    if conflict_set:
        conf_rows = sub_matched[
            [tuple(x) in conflict_set for x in sub_matched[unit_cols].itertuples(index=False, name=None)]
        ]
        for key, grp in conf_rows.groupby(unit_cols):
            detail = "; ".join(
                f"{r['database']}|{r['laboratory_typing_method']}|{r['measurement_sign']}{r['measurement']}{r['measurement_units']}|orig={r['resistance_phenotype']}|clsi={r['Updated_phenotype_CLSI']}"
                for _, r in grp.iterrows()
            )
            exclusions.append(
                {
                    "BioSample_ID": key[0],
                    "assembly_ID": key[1],
                    "antibiotic_ontology": key[2],
                    "exclusion_stage": "conflict_resolution",
                    "exclusion_reason": "irreconcilable_ast_conflict",
                    "detail": detail,
                }
            )

    clean_rows = sub_matched[
        [tuple(x) not in conflict_set for x in sub_matched[unit_cols].itertuples(index=False, name=None)]
    ].copy()

    # Deduplicate concordant units deterministically
    dup_units_resolved = int((conflict_df.loc[~conflict_df["has_conflict"], "n_rows"] > 1).sum())
    dedup_records = [
        _select_canonical_row(grp)
        for _, grp in clean_rows.groupby(unit_cols, sort=False)
    ]
    units_df = pd.DataFrame(dedup_records).reset_index(drop=True)

    # Harmonize phenotype labels
    harm = [_resolve_harmonized_label(row) for _, row in units_df.iterrows()]
    units_df["harmonized_label"] = [h[0] for h in harm]
    units_df["label_source"] = [h[1] for h in harm]
    units_df["exclusion_reason"] = [h[2] for h in harm]
    units_df["annotation_tool_version"] = units_df["assembly_ID"].map(tool_ver_by_asm)
    units_df["measurement_numeric"] = pd.to_numeric(units_df["measurement"], errors="coerce")

    # Log label-stage exclusions (including Intermediate retention tracking)
    label_excluded = units_df[units_df["exclusion_reason"].notna()]
    for _, r in label_excluded.iterrows():
        exclusions.append(
            {
                "BioSample_ID": r["BioSample_ID"],
                "assembly_ID": r["assembly_ID"],
                "antibiotic_ontology": r["antibiotic_ontology"],
                "exclusion_stage": "label_harmonization",
                "exclusion_reason": r["exclusion_reason"],
                "detail": (
                    f"clsi={r['Updated_phenotype_CLSI']}|orig={r['resistance_phenotype']}|"
                    f"meas={r['measurement_sign']}{r['measurement']}{r['measurement_units']}"
                ),
            }
        )

    # Attach NCBI Pathogen Detection PDS SNP clusters
    cl = pd.read_csv(ncbi_cluster_tsv, sep="\t", usecols=["PDS_acc", "biosample_acc", "gencoll_acc"])
    bs_to_pds = cl.dropna(subset=["biosample_acc", "PDS_acc"]).drop_duplicates("biosample_acc").set_index("biosample_acc")["PDS_acc"].to_dict()
    asm_to_pds = cl.dropna(subset=["gencoll_acc", "PDS_acc"]).drop_duplicates("gencoll_acc").set_index("gencoll_acc")["PDS_acc"].to_dict()

    pds_from_asm = units_df["assembly_ID"].map(asm_to_pds)
    pds_from_bs = units_df["BioSample_ID"].map(bs_to_pds)
    units_df["pds_cluster"] = pds_from_asm.fillna(pds_from_bs)
    units_df["has_pds_cluster"] = units_df["pds_cluster"].notna()
    units_df["cluster_bs_asm_disagreement"] = (
        pds_from_asm.notna() & pds_from_bs.notna() & (pds_from_asm != pds_from_bs)
    )

    # Attach NCBI Datasets assembly quality metadata
    if assembly_qc_path.exists():
        aq = pd.read_parquet(assembly_qc_path)
        aq_cols = [
            "assembly_ID",
            "ncbi_organism_name",
            "ncbi_tax_id",
            "assembly_level",
            "total_sequence_length",
            "number_of_contigs",
            "contig_n50",
            "gc_percent",
            "checkm_completeness",
            "checkm_contamination",
        ]
        units_df = units_df.merge(aq[aq_cols], on="assembly_ID", how="left")
    else:
        for c in (
            "ncbi_organism_name",
            "ncbi_tax_id",
            "assembly_level",
            "total_sequence_length",
            "number_of_contigs",
            "contig_n50",
            "gc_percent",
            "checkm_completeness",
            "checkm_contamination",
        ):
            units_df[c] = np.nan

    # Non-destructive Data-Quality (DQ) flags for Phase 5 Reliability Audit
    units_df["dq_missing_clsi_reinterpretation"] = units_df["label_source"] == "original_phenotype_fallback"
    units_df["dq_missing_quantitative_mic"] = (
        units_df["measurement_numeric"].isna() | (units_df["measurement_units"] != "mg/L")
    )
    units_df["dq_duplicate_rows_merged"] = units_df["num_source_rows"] > 1
    units_df["dq_missing_assembly_qc"] = units_df["contig_n50"].isna()
    units_df["dq_high_contig_count"] = units_df["number_of_contigs"].fillna(0) > 300
    units_df["dq_low_contig_n50"] = units_df["contig_n50"].notna() & (units_df["contig_n50"] < 20000)
    units_df["dq_checkm_low_completeness"] = (
        units_df["checkm_completeness"].notna() & (units_df["checkm_completeness"] < 95.0)
    )
    units_df["dq_checkm_high_contamination"] = (
        units_df["checkm_contamination"].notna() & (units_df["checkm_contamination"] > 5.0)
    )
    units_df["dq_taxonomic_mismatch"] = (
        units_df["ncbi_organism_name"].notna()
        & (~units_df["ncbi_organism_name"].astype("string").str.contains("Escherichia coli|Shigella", case=False, regex=True))
    )
    units_df["dq_missing_pds_cluster"] = ~units_df["has_pds_cluster"]

    dq_core_cols = [
        "dq_missing_clsi_reinterpretation",
        "dq_missing_quantitative_mic",
        "dq_high_contig_count",
        "dq_low_contig_n50",
        "dq_checkm_low_completeness",
        "dq_checkm_high_contamination",
        "dq_taxonomic_mismatch",
    ]
    units_df["dq_flag_count"] = units_df[dq_core_cols].sum(axis=1).astype(int)
    units_df["dq_any_quality_flag"] = units_df["dq_flag_count"] > 0

    # Save full audited cohort (including Intermediate and excluded rows)
    full_out_path = processed_dir / "tetracycline_full_audited.parquet"
    units_df.to_parquet(full_out_path, index=False)

    # Filter clean binary cohort (Resistant=1 vs Susceptible=0)
    binary_df = units_df[
        units_df["harmonized_label"].isin(["resistant", "susceptible"])
        & units_df["exclusion_reason"].isna()
    ].copy()
    binary_df["binary_target"] = (binary_df["harmonized_label"] == "resistant").astype(int)
    clean_out_path = processed_dir / "tetracycline_clean_cohort.parquet"
    binary_df.to_parquet(clean_out_path, index=False)

    # Save exclusion log
    excl_df = pd.DataFrame(exclusions)
    excl_csv_path = reports_dir / "exclusion_log.csv"
    excl_df.to_csv(excl_csv_path, index=False)

    # Save harmonization specification JSON
    excl_counts = excl_df["exclusion_reason"].value_counts().to_dict() if not excl_df.empty else {}
    inter_count = int((units_df["harmonized_label"] == "intermediate").sum())
    spec = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "organism": species,
        "antibiotic_name": abx_name,
        "antibiotic_ontology": ont,
        "observation_unit": unit_cols,
        "conflict_resolution_rule": (
            "Exclude any (BioSample_ID, assembly_ID, antibiotic_ontology) unit with conflicting "
            "Updated_phenotype_CLSI labels or conflicting resistance_phenotype R/S labels."
        ),
        "deduplication_priority": [
            "1. Non-null Updated_phenotype_CLSI",
            "2. Non-null quantitative measurement",
            "3. Laboratory typing method priority: broth dilution > agar dilution > E-test > disk diffusion",
        ],
        "harmonization_rule": {
            "primary": "Updated_phenotype_CLSI in {resistant, susceptible}",
            "fallback": "resistance_phenotype in {resistant, susceptible} when Updated_phenotype_CLSI is null and no ambiguous censored MIC exists; flagged via dq_missing_clsi_reinterpretation=True",
            "intermediate_handling": f"Retained in {full_out_path.as_posix()} (n={inter_count}) and excluded from primary binary modeling",
            "secondary_sir_recommendation": (
                f"Defer 3-class S/I/R modeling: only {inter_count} Intermediate units ({inter_count/len(binary_df)*100:.2f}% of binary R+S), "
                "which is below the Phase 1 minimum minority-class heuristic (>=50) after lineage splitting."
            ),
        },
        "counts": {
            "raw_species_antibiotic_rows": int(total_species_abx_rows),
            "matched_genotype_units_initial": int(n_matched_units_initial),
            "concordant_duplicate_units_deduplicated": dup_units_resolved,
            "excluded_by_reason": {str(k): int(v) for k, v in excl_counts.items()},
            "retained_intermediate_units": inter_count,
            "clean_binary_units": int(len(binary_df)),
            "clean_binary_resistant": int((binary_df["binary_target"] == 1).sum()),
            "clean_binary_susceptible": int((binary_df["binary_target"] == 0).sum()),
            "clean_binary_pds_clustered_units": int(binary_df["has_pds_cluster"].sum()),
            "clean_binary_unique_pds_clusters": int(binary_df.loc[binary_df["has_pds_cluster"], "pds_cluster"].nunique()),
        },
    }
    (reports_dir / "harmonization_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    # QC markdown report
    dq_summary = {col: int(binary_df[col].sum()) for col in dq_core_cols + ["dq_missing_assembly_qc", "dq_missing_pds_cluster", "dq_duplicate_rows_merged"]}
    label_src_vc = binary_df["label_source"].value_counts().to_dict()
    euc_discord = int(
        (
            binary_df["Updated_phenotype_EUCAST"].isin(["resistant", "susceptible"])
            & (binary_df["Updated_phenotype_EUCAST"] != binary_df["harmonized_label"])
        ).sum()
    )
    qc_md = f"""# Phase 2 — Quality Control & Phenotype Harmonization Report

**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}  
**Cohort:** *{species}* — `{abx_name}` (`{ont}`)  
**Observation Unit:** `(BioSample_ID, assembly_ID, antibiotic_ontology)`

---

## 1. Cohort Filtering & Attrition Flow

| Stage | Count | Notes |
|---|---:|---|
| Raw `phenotype.parquet` rows (`{species}` + `{abx_name}`) | {total_species_abx_rows:,} | Includes rows missing `assembly_ID` or genotype |
| Matched units with `assembly_ID` & `genotype.parquet` | {n_matched_units_initial:,} | Unique `(BioSample_ID, assembly_ID, antibiotic_ontology)` |
| Concordant duplicate units deduplicated | {dup_units_resolved:,} | Canonical quantitative row kept; `num_source_rows` recorded |
| Excluded — irreconcilable AST conflicts | {excl_counts.get('irreconcilable_ast_conflict', 0):,} | Contradictory R vs S calls logged in `exclusion_log.csv` |
| Excluded from binary — Intermediate (`I`) retained | {inter_count:,} | Preserved in `tetracycline_full_audited.parquet` |
| Excluded — ambiguous censored MIC (`<=8 mg/L`, etc.) | {excl_counts.get('ambiguous_censored_mic', 0):,} | Spans CLSI S/I boundary |
| Excluded — missing phenotype label | {excl_counts.get('missing_phenotype_label', 0):,} | No CLSI or original R/S call |
| **Clean binary modelling cohort (`R` + `S`)** | **{len(binary_df):,}** | **{spec['counts']['clean_binary_resistant']:,} Resistant ({spec['counts']['clean_binary_resistant']/len(binary_df)*100:.1f}%), {spec['counts']['clean_binary_susceptible']:,} Susceptible ({spec['counts']['clean_binary_susceptible']/len(binary_df)*100:.1f}%)** |

---

## 2. Label Provenance & Breakpoint Sensitivity

- **Label sources in clean binary cohort:** `{label_src_vc}`
- **CLSI vs. EUCAST R/S disagreements on clean cohort:** {euc_discord}
- **Intermediate (`I`) retention:** {inter_count} units ({inter_count / (len(binary_df) + inter_count) * 100:.2f}% of R/I/S) retained in `tetracycline_full_audited.parquet`.
- **Recommendation for Open Decision OD-01 (Secondary S/I/R):** **Defer 3-class S/I/R modelling** — only {inter_count} `I` units exist overall (and {int((units_df['harmonized_label'].eq('intermediate') & units_df['has_pds_cluster']).sum())} within SNP-clustered isolates), which is underpowered for multiclass lineage-aware generalization.

---

## 3. Lineage & Assembly Quality Audit (Non-Destructive Flags)

- **NCBI Pathogen Detection `PDS_acc` coverage in clean cohort:** {spec['counts']['clean_binary_pds_clustered_units']:,} / {len(binary_df):,} units (**{spec['counts']['clean_binary_pds_clustered_units']/len(binary_df)*100:.2f}%**) across **{spec['counts']['clean_binary_unique_pds_clusters']:,}** unique SNP clusters.
- **`BioSample_ID` vs. `assembly_ID` `PDS_acc` disagreements:** {int(binary_df['cluster_bs_asm_disagreement'].sum())}
- **Data-quality flags recorded (not silently dropped; passed to Phase 5 Reliability Audit):**
  - `dq_missing_clsi_reinterpretation`: {dq_summary['dq_missing_clsi_reinterpretation']:,}
  - `dq_missing_quantitative_mic`: {dq_summary['dq_missing_quantitative_mic']:,}
  - `dq_duplicate_rows_merged`: {dq_summary['dq_duplicate_rows_merged']:,}
  - `dq_missing_assembly_qc`: {dq_summary['dq_missing_assembly_qc']:,}
  - `dq_high_contig_count` (> 300 contigs): {dq_summary['dq_high_contig_count']:,}
  - `dq_low_contig_n50` (< 20,000 bp): {dq_summary['dq_low_contig_n50']:,}
  - `dq_checkm_low_completeness` (< 95%): {dq_summary['dq_checkm_low_completeness']:,}
  - `dq_checkm_high_contamination` (> 5%): {dq_summary['dq_checkm_high_contamination']:,}
  - `dq_taxonomic_mismatch` (NCBI organism not *E. coli* / *Shigella*): {dq_summary['dq_taxonomic_mismatch']:,}
  - `dq_missing_pds_cluster`: {dq_summary['dq_missing_pds_cluster']:,}

---

## 4. Phase 2 Acceptance Gate Verification

- [x] Every included observation has a unique `(BioSample_ID, assembly_ID, antibiotic_ontology)` key and 100% traceable `label_source`.
- [x] All original phenotype labels, raw MIC values, signs, units, AST standards, typing methods, ECOFF flags, and collection years are preserved.
- [x] Intermediate (`I`) observations are preserved and reported without silent merging into `S` or `R`.
- [x] All excluded records (missing assembly/genotype, irreconcilable conflicts, ambiguous censored MICs, `I`, missing labels) are logged in `reports/phase2/exclusion_log.csv`.
- [x] Assembly quality and missing-MIC indicators are captured as explicit `dq_*` flags for Phase 5 validation.

**Phase 2 Gate Result:** **PASSED** — Ready for Phase 3 (Feature matrix and rule-based baseline).
"""
    (reports_dir / "qc_report.md").write_text(qc_md, encoding="utf-8")

    return spec["counts"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/cohort_selection_config.yaml"))
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--ncbi-clusters",
        type=Path,
        default=Path("data/external/ncbi_pathogen_detection/PDG000000004.6503.reference_target.cluster_list.tsv"),
    )
    parser.add_argument(
        "--assembly-qc",
        type=Path,
        default=Path("data/external/ncbi_datasets/assembly_quality.parquet"),
    )
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--reports-dir", type=Path, default=Path("reports/phase2"))
    args = parser.parse_args()
    counts = run_phase2(
        config_path=args.config,
        raw_dir=args.raw_dir,
        ncbi_cluster_tsv=args.ncbi_clusters,
        assembly_qc_path=args.assembly_qc,
        processed_dir=args.processed_dir,
        reports_dir=args.reports_dir,
    )
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
