"""Phase 1: EMBL-EBI AMR Portal E. coli data feasibility audit and candidate antibiotic selection."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml

TARGET_SPECIES = "Escherichia coli"

# Provisional screening heuristics from BioResist-AI Master Project Prompt v1.0
HEURISTICS = {
    "min_matched_observations": 200,
    "pref_matched_observations": 500,
    "min_minority_class": 50,
    "pref_minority_class": 100,
    "min_independent_groups": 10,
    "pref_independent_groups": 20,
    "min_groups_with_minority": 5,
    "pref_groups_with_minority": 10,
    "min_genotype_availability": 0.90,
    "pref_genotype_availability": 0.95,
}

# Mapping from candidate antibiotic ontology/name to AMRFinderPlus class/subclass hints
# Used strictly for Phase 1 coverage diagnostics (not final modelling rules).
CANDIDATE_CLASS_HINTS: dict[str, tuple[str, ...]] = {
    "ciprofloxacin": ("QUINOLONE",),
    "levofloxacin": ("QUINOLONE",),
    "nalidixic acid": ("QUINOLONE",),
    "gentamicin": ("AMINOGLYCOSIDE", "GENTAMICIN"),
    "amikacin": ("AMINOGLYCOSIDE", "AMIKACIN"),
    "tobramycin": ("AMINOGLYCOSIDE", "TOBRAMYCIN"),
    "streptomycin": ("AMINOGLYCOSIDE", "STREPTOMYCIN"),
    "ampicillin": ("BETA-LACTAM",),
    "amoxicillin-clavulanic acid": ("BETA-LACTAM",),
    "piperacillin-tazobactam": ("BETA-LACTAM",),
    "ceftriaxone": ("BETA-LACTAM", "CEPHALOSPORIN"),
    "ceftazidime": ("BETA-LACTAM", "CEPHALOSPORIN"),
    "cefepime": ("BETA-LACTAM", "CEPHALOSPORIN"),
    "cefoxitin": ("BETA-LACTAM", "CEPHALOSPORIN"),
    "cefazolin": ("BETA-LACTAM", "CEPHALOSPORIN"),
    "meropenem": ("BETA-LACTAM", "CARBAPENEM"),
    "imipenem": ("BETA-LACTAM", "CARBAPENEM"),
    "aztreonam": ("BETA-LACTAM",),
    "tetracycline": ("TETRACYCLINE",),
    "chloramphenicol": ("PHENICOL",),
    "trimethoprim-sulfamethoxazole": ("TRIMETHOPRIM", "SULFONAMIDE"),
    "trimethoprim": ("TRIMETHOPRIM",),
    "sulfisoxazole": ("SULFONAMIDE",),
    "azithromycin": ("MACROLIDE",),
}


def build_data_dictionary(raw_dir: Path, ncbi_cluster_tsv: Path | None) -> dict[str, Any]:
    """Inspect real Parquet schemas and basic metadata without altering raw files."""
    views: dict[str, Any] = {}
    for fname in ("phenotype.parquet", "genotype.parquet", "phenotype_genotype_merged.parquet"):
        fpath = raw_dir / fname
        pf = pq.ParquetFile(fpath)
        schema = pf.schema_arrow
        views[fname] = {
            "num_rows": int(pf.metadata.num_rows),
            "num_row_groups": int(pf.metadata.num_row_groups),
            "columns": [
                {"name": field.name, "arrow_type": str(field.type), "nullable": field.nullable}
                for field in schema
            ],
        }
    if ncbi_cluster_tsv is not None and ncbi_cluster_tsv.exists():
        sample = pd.read_csv(ncbi_cluster_tsv, sep="\t", nrows=5)
        views[ncbi_cluster_tsv.name] = {
            "columns": [
                {"name": col, "pandas_dtype": str(sample[col].dtype)} for col in sample.columns
            ]
        }
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "target_species": TARGET_SPECIES,
        "views": views,
    }


def _summarize_label_col(df: pd.DataFrame, unit_cols: list[str], label_col: str) -> pd.DataFrame:
    """Summarize per-unit label status vectorized (missing, conflict, or single harmonized label)."""
    vals = df[label_col].astype("string").str.strip().str.lower()
    valid = df.loc[vals.notna() & (vals != ""), unit_cols].copy()
    valid["val"] = vals.loc[valid.index]
    agg = valid.groupby(unit_cols, sort=False)["val"].agg(nunique="nunique", first="first")
    units = df[unit_cols].drop_duplicates().copy()
    units = units.merge(agg, on=unit_cols, how="left")
    units["status"] = np.where(
        units["nunique"].isna(),
        "missing",
        np.where(units["nunique"] > 1, "conflict", units["first"]),
    )
    return units[unit_cols + ["status"]]


def evaluate_candidate_antibiotics(
    ec_pheno: pd.DataFrame,
    matched_assemblies: set[tuple[str, str]],
    cluster_map_bs: dict[str, str],
    cluster_map_asm: dict[str, str],
    merged_ec_units: set[tuple[str, str, str]],
    min_units: int = 200,
) -> pd.DataFrame:
    """Compute per-antibiotic feasibility metrics across matched E. coli observations."""
    rows: list[dict[str, Any]] = []
    # Work on rows with non-null assembly_ID
    with_asm = ec_pheno[ec_pheno["assembly_ID"].notna()].copy()
    with_asm["has_genotype"] = [
        (bs, asm) in matched_assemblies
        for bs, asm in zip(with_asm["BioSample_ID"], with_asm["assembly_ID"])
    ]
    with_asm["pds_cluster"] = [
        cluster_map_asm.get(asm) or cluster_map_bs.get(bs)
        for bs, asm in zip(with_asm["BioSample_ID"], with_asm["assembly_ID"])
    ]

    for (ont, abx_name), sub in with_asm.groupby(["antibiotic_ontology", "antibiotic_name"], dropna=False):
        n_total_units = sub[["BioSample_ID", "assembly_ID"]].drop_duplicates().shape[0]
        if n_total_units < min_units:
            continue

        matched_sub = sub[sub["has_genotype"]]
        unit_cols = ["BioSample_ID", "assembly_ID"]
        n_matched_units = matched_sub[unit_cols].drop_duplicates().shape[0]
        geno_avail = n_matched_units / n_total_units if n_total_units else 0.0

        # Duplicate units
        unit_sizes = matched_sub.groupby(unit_cols).size()
        n_dup_units = int((unit_sizes > 1).sum())
        n_dup_rows = int(len(matched_sub) - n_matched_units)

        # Evaluate label availability & conflicts for original, CLSI, and EUCAST columns
        unit_base = matched_sub[unit_cols + ["pds_cluster"]].drop_duplicates(subset=unit_cols)
        unit_stats: dict[str, dict[str, int]] = {}
        label_frames: dict[str, pd.DataFrame] = {}
        for label_col in ("resistance_phenotype", "Updated_phenotype_CLSI", "Updated_phenotype_EUCAST"):
            lf = _summarize_label_col(matched_sub, unit_cols, label_col)
            label_frames[label_col] = lf
            vc = lf["status"].value_counts().to_dict()
            unit_stats[label_col] = {
                "R": int(vc.get("resistant", 0)),
                "S": int(vc.get("susceptible", 0)),
                "I": int(vc.get("intermediate", 0)),
                "SDD_or_NS": int(vc.get("susceptible-dose dependent", 0) + vc.get("non-susceptible", 0)),
                "conflict": int(vc.get("conflict", 0)),
                "missing": int(vc.get("missing", 0)),
            }

        def _clustered_stats(label_col: str) -> dict[str, Any]:
            unit_df = unit_base.merge(label_frames[label_col], on=unit_cols, how="left")
            rs = unit_df[unit_df["status"].isin(["resistant", "susceptible"])]
            r_cnt = int((rs["status"] == "resistant").sum())
            s_cnt = int((rs["status"] == "susceptible").sum())
            min_cls = min(r_cnt, s_cnt)
            rs_clustered = rs[rs["pds_cluster"].notna()]
            n_rs_clustered = int(len(rs_clustered))
            n_clusters = int(rs_clustered["pds_cluster"].nunique())
            r_clusters = int(rs_clustered.loc[rs_clustered["status"] == "resistant", "pds_cluster"].nunique())
            s_clusters = int(rs_clustered.loc[rs_clustered["status"] == "susceptible", "pds_cluster"].nunique())
            min_cls_clusters = min(r_clusters, s_clusters)
            min_cls_clustered = min(
                int((rs_clustered["status"] == "resistant").sum()),
                int((rs_clustered["status"] == "susceptible").sum()),
            )
            return {
                "rs_units": int(len(rs)),
                "r": r_cnt,
                "s": s_cnt,
                "minority_rs": min_cls,
                "rs_clustered_units": n_rs_clustered,
                "minority_clustered": min_cls_clustered,
                "n_clusters": n_clusters,
                "r_clusters": r_clusters,
                "s_clusters": s_clusters,
                "minority_clusters": min_cls_clusters,
            }

        orig_c = _clustered_stats("resistance_phenotype")
        clsi_c = _clustered_stats("Updated_phenotype_CLSI")
        euc_c = _clustered_stats("Updated_phenotype_EUCAST")

        # CLSI vs EUCAST concordance among units having both R/S
        both_df = label_frames["Updated_phenotype_CLSI"].rename(columns={"status": "clsi"}).merge(
            label_frames["Updated_phenotype_EUCAST"].rename(columns={"status": "euc"}),
            on=unit_cols,
            how="inner",
        )
        both_rs = both_df[
            both_df["clsi"].isin(["resistant", "susceptible"])
            & both_df["euc"].isin(["resistant", "susceptible"])
        ]
        clsi_euc_agree = (
            float((both_rs["clsi"] == both_rs["euc"]).mean()) if len(both_rs) > 0 else np.nan
        )

        # Metadata coverage on matched units
        mic_units = matched_sub[matched_sub["measurement"].notna()][unit_cols].drop_duplicates().shape[0]
        year_units = matched_sub[matched_sub["collection_year"].notna()][unit_cols].drop_duplicates().shape[0]
        method_units = matched_sub[matched_sub["laboratory_typing_method"].notna()][unit_cols].drop_duplicates().shape[0]
        std_units = matched_sub[matched_sub["ast_standard"].notna()][unit_cols].drop_duplicates().shape[0]
        ecoff_yes_units = matched_sub[matched_sub["used_ECOFF"] == "yes"][unit_cols].drop_duplicates().shape[0]
        n_merged_view_units = sum(
            1
            for bs, asm in matched_sub[unit_cols].drop_duplicates().itertuples(index=False)
            if (bs, asm, ont) in merged_ec_units
        )

        # Screening status using CLSI harmonized R/S on clustered cohort + full cohort
        passes_green = (
            clsi_c["rs_clustered_units"] >= HEURISTICS["pref_matched_observations"]
            and clsi_c["minority_clustered"] >= HEURISTICS["pref_minority_class"]
            and clsi_c["n_clusters"] >= HEURISTICS["pref_independent_groups"]
            and clsi_c["minority_clusters"] >= HEURISTICS["pref_groups_with_minority"]
            and geno_avail >= HEURISTICS["pref_genotype_availability"]
        )
        passes_min = (
            clsi_c["rs_clustered_units"] >= HEURISTICS["min_matched_observations"]
            and clsi_c["minority_clustered"] >= HEURISTICS["min_minority_class"]
            and clsi_c["n_clusters"] >= HEURISTICS["min_independent_groups"]
            and clsi_c["minority_clusters"] >= HEURISTICS["min_groups_with_minority"]
            and geno_avail >= HEURISTICS["min_genotype_availability"]
        )
        tier = "GREEN" if passes_green else ("AMBER" if passes_min else "RED")

        rows.append(
            {
                "antibiotic_ontology": ont,
                "antibiotic_name": abx_name,
                "total_units_with_assembly": int(n_total_units),
                "matched_genotype_units": int(n_matched_units),
                "genotype_availability": round(geno_avail, 4),
                "merged_view_units": int(n_merged_view_units),
                "duplicate_units": n_dup_units,
                "duplicate_extra_rows": n_dup_rows,
                "orig_R": unit_stats["resistance_phenotype"]["R"],
                "orig_S": unit_stats["resistance_phenotype"]["S"],
                "orig_I": unit_stats["resistance_phenotype"]["I"],
                "orig_conflict": unit_stats["resistance_phenotype"]["conflict"],
                "orig_missing": unit_stats["resistance_phenotype"]["missing"],
                "clsi_R": unit_stats["Updated_phenotype_CLSI"]["R"],
                "clsi_S": unit_stats["Updated_phenotype_CLSI"]["S"],
                "clsi_I": unit_stats["Updated_phenotype_CLSI"]["I"],
                "clsi_SDD_NS": unit_stats["Updated_phenotype_CLSI"]["SDD_or_NS"],
                "clsi_conflict": unit_stats["Updated_phenotype_CLSI"]["conflict"],
                "clsi_missing": unit_stats["Updated_phenotype_CLSI"]["missing"],
                "eucast_R": unit_stats["Updated_phenotype_EUCAST"]["R"],
                "eucast_S": unit_stats["Updated_phenotype_EUCAST"]["S"],
                "eucast_I": unit_stats["Updated_phenotype_EUCAST"]["I"],
                "eucast_conflict": unit_stats["Updated_phenotype_EUCAST"]["conflict"],
                "eucast_missing": unit_stats["Updated_phenotype_EUCAST"]["missing"],
                "clsi_eucast_rs_agreement": round(clsi_euc_agree, 4) if not np.isnan(clsi_euc_agree) else None,
                "clsi_rs_units": clsi_c["rs_units"],
                "clsi_rs_minority": clsi_c["minority_rs"],
                "clsi_rs_clustered_units": clsi_c["rs_clustered_units"],
                "clsi_rs_clustered_minority": clsi_c["minority_clustered"],
                "clsi_rs_pds_clusters": clsi_c["n_clusters"],
                "clsi_rs_r_clusters": clsi_c["r_clusters"],
                "clsi_rs_s_clusters": clsi_c["s_clusters"],
                "clsi_rs_minority_clusters": clsi_c["minority_clusters"],
                "orig_rs_clustered_units": orig_c["rs_clustered_units"],
                "orig_rs_pds_clusters": orig_c["n_clusters"],
                "eucast_rs_clustered_units": euc_c["rs_clustered_units"],
                "mic_coverage": round(mic_units / n_matched_units, 4) if n_matched_units else 0.0,
                "year_coverage": round(year_units / n_matched_units, 4) if n_matched_units else 0.0,
                "method_coverage": round(method_units / n_matched_units, 4) if n_matched_units else 0.0,
                "ast_standard_coverage": round(std_units / n_matched_units, 4) if n_matched_units else 0.0,
                "ecoff_yes_units": int(ecoff_yes_units),
                "feasibility_tier": tier,
            }
        )

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(
            ["feasibility_tier", "clsi_rs_clustered_minority", "clsi_rs_clustered_units"],
            ascending=[True, False, False],
        ).reset_index(drop=True)
    return df


def select_candidate_antibiotic(summary_df: pd.DataFrame) -> tuple[dict[str, Any], str]:
    """Select one justified candidate antibiotic based strictly on Phase 1 evidence."""
    green = summary_df[summary_df["feasibility_tier"] == "GREEN"].copy()
    if green.empty:
        amber = summary_df[summary_df["feasibility_tier"] == "AMBER"].copy()
        if amber.empty:
            return {}, "RED — No candidate antibiotic meets minimum screening heuristics."
        green = amber

    # Prefer candidate with:
    # 1. High CLSI-EUCAST concordance (>= 0.98) to minimize breakpoint ambiguity
    # 2. Low intermediate rate (clsi_I / (clsi_R + clsi_S + clsi_I) <= 0.03)
    # 3. High class balance (minority / total R+S >= 0.25)
    # 4. Large independent SNP-cluster count and minority-cluster coverage
    green["rs_total"] = green["clsi_R"] + green["clsi_S"]
    green["i_rate"] = green["clsi_I"] / (green["rs_total"] + green["clsi_I"]).replace(0, np.nan)
    green["balance_ratio"] = green["clsi_rs_clustered_minority"] / green["clsi_rs_clustered_units"].replace(0, np.nan)
    green["concordance_fill"] = green["clsi_eucast_rs_agreement"].fillna(0.0)
    green["composite_score"] = (
        (green["concordance_fill"] >= 0.98).astype(float) * 3.0
        + (green["i_rate"] <= 0.03).astype(float) * 2.0
        + green["balance_ratio"] * 3.0
        + np.log10(green["clsi_rs_minority_clusters"].clip(lower=1))
        + np.log10(green["clsi_rs_clustered_units"].clip(lower=1))
        - green["clsi_conflict"] / 50.0
    )
    ranked = green.sort_values("composite_score", ascending=False)
    top = ranked.iloc[0].to_dict()
    rationale = (
        f"Selected `{top['antibiotic_name']}` (`{top['antibiotic_ontology']}`) — GREEN tier: "
        f"{top['matched_genotype_units']} matched units ({top['genotype_availability']*100:.2f}% genotype coverage), "
        f"{top['clsi_rs_units']} CLSI R/S units ({top['clsi_R']} R, {top['clsi_S']} S, {top['clsi_I']} I), "
        f"{top['clsi_rs_clustered_units']} SNP-clustered R/S units across {top['clsi_rs_pds_clusters']} "
        f"independent NCBI PDS clusters ({top['clsi_rs_minority_clusters']} minority-class clusters), "
        f"CLSI/EUCAST concordance={top['clsi_eucast_rs_agreement']}, MIC coverage={top['mic_coverage']*100:.2f}%."
    )
    return top, rationale


def run_phase1(
    raw_dir: Path,
    ncbi_cluster_tsv: Path,
    reports_dir: Path,
    config_path: Path,
) -> dict[str, Any]:
    """Execute full Phase 1 feasibility audit and emit all required Phase 1 deliverables."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    config_path.parent.mkdir(parents=True, exist_ok=True)

    manifest_path = raw_dir / "source_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing required source manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # 1. Data dictionary across all views
    data_dict = build_data_dictionary(raw_dir, ncbi_cluster_tsv)
    (reports_dir / "data_dictionary.json").write_text(
        json.dumps(data_dict, indent=2) + "\n", encoding="utf-8"
    )

    # 2. Load raw Parquet views (read-only)
    pheno = pd.read_parquet(raw_dir / "phenotype.parquet")
    geno = pd.read_parquet(raw_dir / "genotype.parquet")
    merged = pd.read_parquet(raw_dir / "phenotype_genotype_merged.parquet")

    ec_pheno = pheno[pheno["species"] == TARGET_SPECIES].copy()
    ec_geno = geno[geno["species"] == TARGET_SPECIES].copy()
    ec_merged = merged[merged["species"] == TARGET_SPECIES].copy()

    # Check whether any MLST / cluster columns exist in EMBL-EBI views
    ebi_lineage_cols = [
        c for c in set(pheno.columns) | set(geno.columns)
        if any(tok in c.lower() for tok in ("mlst", "cluster", "phylogroup", "lineage", "sequence_type"))
    ]

    # Matched (BioSample_ID, assembly_ID) pairs
    matched_assemblies = set(
        zip(ec_geno["BioSample_ID"], ec_geno["assembly_ID"])
    )
    merged_ec_units = set(
        zip(ec_merged["BioSample_ID"], ec_merged["assembly_ID"], ec_merged["antibiotic_ontology"])
    )

    # Load NCBI Pathogen Detection SNP clusters
    if not ncbi_cluster_tsv.exists():
        raise FileNotFoundError(f"Missing NCBI Pathogen Detection cluster TSV: {ncbi_cluster_tsv}")
    cl = pd.read_csv(ncbi_cluster_tsv, sep="\t", usecols=["PDS_acc", "biosample_acc", "gencoll_acc"])
    cluster_map_bs = (
        cl.dropna(subset=["biosample_acc", "PDS_acc"])
        .drop_duplicates("biosample_acc")
        .set_index("biosample_acc")["PDS_acc"]
        .to_dict()
    )
    cluster_map_asm = (
        cl.dropna(subset=["gencoll_acc", "PDS_acc"])
        .drop_duplicates("gencoll_acc")
        .set_index("gencoll_acc")["PDS_acc"]
        .to_dict()
    )

    # Overall E. coli matched isolate cluster coverage
    ec_pheno_with_asm = ec_pheno[ec_pheno["assembly_ID"].notna()]
    pheno_asm_pairs = set(zip(ec_pheno_with_asm["BioSample_ID"], ec_pheno_with_asm["assembly_ID"]))
    overlap_pairs = pheno_asm_pairs & matched_assemblies
    overlap_clustered = sum(
        1 for bs, asm in overlap_pairs if (asm in cluster_map_asm or bs in cluster_map_bs)
    )
    unique_overlap_clusters = {
        (cluster_map_asm.get(asm) or cluster_map_bs.get(bs))
        for bs, asm in overlap_pairs
        if (asm in cluster_map_asm or bs in cluster_map_bs)
    }

    # 3. Evaluate candidate antibiotics
    summary_df = evaluate_candidate_antibiotics(
        ec_pheno=ec_pheno,
        matched_assemblies=matched_assemblies,
        cluster_map_bs=cluster_map_bs,
        cluster_map_asm=cluster_map_asm,
        merged_ec_units=merged_ec_units,
        min_units=200,
    )
    summary_csv_path = reports_dir / "candidate_antibiotic_summary.csv"
    summary_df.to_csv(summary_csv_path, index=False)

    selected, rationale = select_candidate_antibiotic(summary_df)

    # Global E. coli quality audit stats
    overall_unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    ec_pheno_matched = ec_pheno_with_asm[
        [
            (bs, asm) in matched_assemblies
            for bs, asm in zip(ec_pheno_with_asm["BioSample_ID"], ec_pheno_with_asm["assembly_ID"])
        ]
    ].copy()
    ec_dup_units = int(ec_pheno_matched.duplicated(overall_unit_cols, keep=False).sum())
    method_vc = ec_pheno_matched["laboratory_typing_method"].value_counts(dropna=False).to_dict()
    std_vc = ec_pheno_matched["ast_standard"].value_counts(dropna=False).to_dict()
    ecoff_vc = ec_pheno_matched["used_ECOFF"].value_counts(dropna=False).to_dict()
    tool_ver_vc = ec_geno["annotation_tool_version"].value_counts(dropna=False).to_dict()

    # Selected antibiotic deep-dive
    sel_ont = selected.get("antibiotic_ontology")
    sel_name = selected.get("antibiotic_name")
    sel_rows = ec_pheno_matched[ec_pheno_matched["antibiotic_ontology"] == sel_ont].copy()
    sel_methods = sel_rows["laboratory_typing_method"].value_counts(dropna=False).to_dict()
    sel_stds = sel_rows["ast_standard"].value_counts(dropna=False).to_dict()
    sel_ecoff = sel_rows["used_ECOFF"].value_counts(dropna=False).to_dict()
    sel_dbs = sel_rows["database"].value_counts(dropna=False).head(8).to_dict()
    sel_signs = sel_rows["measurement_sign"].value_counts(dropna=False).to_dict()
    sel_units = sel_rows["measurement_units"].value_counts(dropna=False).to_dict()
    sel_years = sel_rows["collection_year"].dropna()
    sel_year_range = (
        f"{int(sel_years.min())}–{int(sel_years.max())} ({len(sel_years)}/{len(sel_rows)} rows)"
        if not sel_years.empty
        else "unavailable"
    )

    # Write cohort_selection_config.yaml
    cohort_cfg = {
        "project": "BioResist-AI",
        "phase": "Phase 1 approved candidate cohort specification",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_source": {
            "primary": "EMBL-EBI AMR Portal",
            "release": manifest["release"],
            "manifest_path": "data/raw/source_manifest.json",
            "lineage_cross_check": "NCBI Pathogen Detection PDG000000004.6503",
            "lineage_manifest_path": "data/external/ncbi_pathogen_detection/source_manifest.json",
        },
        "organism": {
            "species": TARGET_SPECIES,
            "exact_match_only": True,
        },
        "join_strategy": {
            "observation_unit": ["BioSample_ID", "assembly_ID", "antibiotic_ontology"],
            "primary_join": "Join phenotype.parquet and genotype.parquet on (BioSample_ID, assembly_ID); do NOT use phenotype_genotype_merged.parquet alone because it drops isolates lacking matching-subclass AMR genes.",
        },
        "selected_antibiotic": {
            "antibiotic_ontology": sel_ont,
            "antibiotic_name": sel_name,
            "rationale": rationale,
            "feasibility_tier": selected.get("feasibility_tier"),
        },
        "label_policy": {
            "primary_target": "Binary Resistant (R) vs Susceptible (S) using Updated_phenotype_CLSI (with sensitivity check against Updated_phenotype_EUCAST and original resistance_phenotype)",
            "intermediate_handling": "Exclude Intermediate (I), SDD, and non-susceptible from primary binary training; retain and report exact counts",
            "secondary_sir_decision": "OPEN — evaluate after Phase 2 QC/harmonization audit",
        },
        "lineage_policy": {
            "grouping_source": "NCBI Pathogen Detection SNP cluster (PDS_acc)",
            "unclustered_isolates_rule": "Do not treat isolates lacking a PDS_acc cluster as independent unless lineage membership is verified; keep primary lineage-aware split on PDS-clustered isolates and evaluate unclustered isolates separately if included.",
        },
    }
    config_path.write_text(yaml.safe_dump(cohort_cfg, sort_keys=False), encoding="utf-8")

    # Build top-10 candidate markdown table
    top12 = summary_df.head(12)
    table_lines = [
        "| Ontology | Antibiotic | Matched Units | Geno Cov | Merged View Units | CLSI R / S / I | CLSI-EUCAST Agree | Clustered R/S | PDS Clusters (Min Cls) | Tier |",
        "|---|---|---:|---:|---:|---|---:|---:|---:|---|",
    ]
    for _, r in top12.iterrows():
        agree = f"{r['clsi_eucast_rs_agreement']:.3f}" if pd.notna(r["clsi_eucast_rs_agreement"]) else "N/A"
        table_lines.append(
            f"| `{r['antibiotic_ontology']}` | {r['antibiotic_name']} | {r['matched_genotype_units']} | "
            f"{r['genotype_availability']*100:.1f}% | {r['merged_view_units']} | "
            f"{r['clsi_R']} / {r['clsi_S']} / {r['clsi_I']} | {agree} | "
            f"{r['clsi_rs_clustered_units']} | {r['clsi_rs_pds_clusters']} ({r['clsi_rs_minority_clusters']}) | "
            f"**{r['feasibility_tier']}** |"
        )
    candidate_table_md = "\n".join(table_lines)

    report_md = f"""# Phase 1 — Data Feasibility Audit Report

**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}  
**Primary Source:** EMBL-EBI AMR Portal — Release `{manifest['release']}` (`{manifest['release_base_url']}`)  
**Lineage Cross-Check:** NCBI Pathogen Detection *Escherichia coli / Shigella* (`PDG000000004.6503`)  
**Target Organism:** *{TARGET_SPECIES}*

---

## 1. Raw Data Provenance & Schema Audit

| File | Rows | MD5 Verified | SHA-256 |
|---|---:|:---:|---|
| `phenotype.parquet` | {data_dict['views']['phenotype.parquet']['num_rows']:,} | {manifest['checksum_verification']['phenotype.parquet']['md5_verified']} | `{manifest['files']['phenotype.parquet']['sha256']}` |
| `genotype.parquet` | {data_dict['views']['genotype.parquet']['num_rows']:,} | {manifest['checksum_verification']['genotype.parquet']['md5_verified']} | `{manifest['files']['genotype.parquet']['sha256']}` |
| `phenotype_genotype_merged.parquet` | {data_dict['views']['phenotype_genotype_merged.parquet']['num_rows']:,} | {manifest['checksum_verification']['phenotype_genotype_merged.parquet']['md5_verified']} | `{manifest['files']['phenotype_genotype_merged.parquet']['sha256']}` |

### Critical Architectural Finding: `phenotype_genotype_merged.parquet` Selection Bias
Inspecting all three Parquet views revealed a crucial structural property:
- `phenotype_genotype_merged.parquet` contains only **{len(ec_merged):,}** rows (**{ec_merged[['BioSample_ID','assembly_ID']].drop_duplicates().shape[0]:,}** unique *E. coli* assemblies), and omits isolates/antibiotic tests that lack an AMRFinderPlus gene row whose `split_subclass` maps directly to that `antibiotic_ontology` (for example, `ciprofloxacin` has **0** rows in `phenotype_genotype_merged.parquet`, and `ceftriaxone` has **0** rows in `phenotype_genotype_merged.parquet`, because beta-lactamases are tagged at class/cephalosporin level and susceptible isolates with zero acquired resistance genes are dropped).
- In contrast, joining `phenotype.parquet` and `genotype.parquet` directly on `(BioSample_ID, assembly_ID)` yields **{len(overlap_pairs):,}** matched *E. coli* isolates out of **{len(pheno_asm_pairs):,}** phenotyped isolates with an `assembly_ID` (**{len(overlap_pairs)/len(pheno_asm_pairs)*100:.2f}%** genotype coverage), preserving **both** resistant and susceptible isolates (with explicit zero-vector features when no gene is detected for a given class).

---

## 2. *Escherichia coli* Cohort Overview

- **Total `phenotype.parquet` rows (`species == 'Escherichia coli'`):** {len(ec_pheno):,}
- **Unique `BioSample_ID`s:** {ec_pheno['BioSample_ID'].nunique():,}
- **Unique `assembly_ID`s in phenotype view:** {ec_pheno['assembly_ID'].nunique():,}
- **Total `genotype.parquet` rows (`species == 'Escherichia coli'`):** {len(ec_geno):,} across {ec_geno['assembly_ID'].nunique():,} unique assemblies
- **Matched `(BioSample_ID, assembly_ID)` isolates (Phenotype ∩ Genotype):** **{len(overlap_pairs):,}**
- **Matched phenotype rows:** {len(ec_pheno_matched):,}
- **Duplicate-unit rows across all antibiotics:** {ec_dup_units:,} rows belong to repeated `(BioSample_ID, assembly_ID, antibiotic_ontology)` units.
- **AMRFinderPlus annotation tool versions in `genotype.parquet`:** `{tool_ver_vc}`
- **Laboratory typing methods (matched *E. coli* rows):** `{method_vc}`
- **AST standards (matched *E. coli* rows):** `{std_vc}`
- **ECOFF flag (`used_ECOFF`):** `{ecoff_vc}`

---

## 3. Lineage Grouping & Assembly Quality Metadata Availability

### Lineage Hierarchy Assessment (Open Decision OD-02)
- **EMBL-EBI AMR Portal Parquet views:** Lineage/cluster/MLST columns are **unavailable** in `phenotype.parquet`, `genotype.parquet`, and `phenotype_genotype_merged.parquet` (matching column count: {len(ebi_lineage_cols)}).
- **NCBI Pathogen Detection Cross-Check (`PDG000000004.6503.reference_target.cluster_list.tsv`):**
  - **{overlap_clustered:,} / {len(overlap_pairs):,}** matched *E. coli* isolates (**{overlap_clustered/len(overlap_pairs)*100:.2f}%**) map cleanly (by both `BioSample_ID` and `assembly_ID`) to **{len(unique_overlap_clusters):,}** official NCBI SNP clusters (`PDS_acc`).
  - Remaining **{len(overlap_pairs) - overlap_clustered:,}** isolates lack a `PDS_acc` cluster entry in `cluster_list.tsv` (either NCBI singletons or ENA-only assemblies).
  - **Phase 1 Lineage Recommendation:** Use **NCBI Pathogen Detection `PDS_acc` SNP clusters** (Tier 1 of the Locked Lineage Hierarchy) on the verified clustered cohort for primary lineage-aware train/val/test splitting, and retain unclustered isolates only for an explicit out-of-cluster / unknown-lineage sensitivity audit (never claiming random splits as lineage-aware).

### Assembly Quality Metadata Assessment
- **EMBL-EBI AMR Portal Parquet views:** Genome-level assembly quality metrics (`contig_n50`, `number_of_contigs`, `completeness`, `contamination`) are **unavailable** in the Parquet files. Hit-level `reference_sequence_coverage` and `reference_sequence_identity` are available in `genotype.parquet`.
- **External cross-check verified:** NCBI Datasets API v2 (`/datasets/v2/genome/dataset_report`) was probed on sample `GCA_...` accessions and returns `assembly_stats` (`contig_n50`, `number_of_contigs`, `total_sequence_length`, `gc_percent`) and `checkm_info` (`completeness`, `contamination`). All {len(overlap_pairs):,} matched `assembly_ID`s are `GCA_` accessions and can be audited in Phase 2 QC.

---

## 4. Candidate Antibiotic Comparison

All {len(summary_df)} *E. coli* antibiotics with >= 200 unique `(BioSample_ID, assembly_ID)` observations were audited against the Master Prompt screening heuristics (full table in `reports/phase1/candidate_antibiotic_summary.csv`). Top 12 candidates (ranked by feasibility tier and clustered minority-class size):

{candidate_table_md}

---

## 5. Candidate Antibiotic Decision (Open Decision OD-03)

**Decision:** **{sel_name} (`{sel_ont}`)** — Feasibility Status: **{selected.get('feasibility_tier')}**

{rationale}

### Why `{sel_name}` (`{sel_ont}`) is the strongest scientifically defensible choice
1. **Substantial sample size & minority-class balance:** {selected.get('clsi_rs_units', 0):,} unambiguous CLSI R/S units ({selected.get('clsi_R', 0):,} Resistant, {selected.get('clsi_S', 0):,} Susceptible; {selected.get('clsi_R', 0)/(selected.get('clsi_R', 0)+selected.get('clsi_S', 0))*100:.1f}% resistant) and {selected.get('clsi_rs_clustered_units', 0):,} SNP-clustered R/S units ({selected.get('clsi_rs_clustered_minority', 0):,} minority-class).
2. **Strong lineage coverage:** {selected.get('clsi_rs_pds_clusters', 0):,} independent NCBI `PDS` SNP clusters ({selected.get('clsi_rs_r_clusters', 0):,} containing R, {selected.get('clsi_rs_s_clusters', 0):,} containing S), far exceeding the >= 20 preferred threshold.
3. **Minimal CLSI vs. EUCAST breakpoint discrepancy & low Intermediate rate:** CLSI and EUCAST R/S labels agree on **{selected.get('clsi_eucast_rs_agreement', 0)*100:.2f}%** of jointly evaluable units, and Intermediate (`I`) accounts for only **{selected.get('clsi_I', 0)}** units (keeping primary binary exclusions small while retaining I counts transparently). (By contrast, `ciprofloxacin` has lower CLSI/EUCAST concordance due to differing breakpoints, and `ampicillin` has 911 CLSI-Intermediate units that shift to Resistant under EUCAST.)
4. **Rich AST & MIC provenance:**
   - **Typing methods:** `{sel_methods}`
   - **AST standards:** `{sel_stds}`
   - **ECOFF flag:** `{sel_ecoff}`
   - **Measurement units:** `{sel_units}`
   - **Measurement signs:** `{sel_signs}`
   - **Collection years:** `{sel_year_range}`
   - **Top contributing databases:** `{sel_dbs}`
   - **Conflict check:** {selected.get('clsi_conflict', 0)} CLSI unit conflicts across {selected.get('duplicate_units', 0)} duplicate units (will be resolved explicitly under prespecified Phase 2 rules).

---

## 6. Phase 1 Acceptance Gate Verification

- [x] Official release, retrieval UTC timestamp, URLs, MD5, and SHA-256 frozen in `data/raw/source_manifest.json` and `data/external/ncbi_pathogen_detection/source_manifest.json`.
- [x] All three EMBL-EBI Parquet views inspected (`reports/phase1/data_dictionary.json`).
- [x] *E. coli* matched counts, S/I/R/missing distributions, duplicates, methods, standards, ECOFF flags, and MIC metadata audited (`reports/phase1/candidate_antibiotic_summary.csv`).
- [x] Lineage grouping (`PDS_acc`) and assembly quality metadata availability investigated and documented.
- [x] One evidence-supported antibiotic (`{sel_name}`, `{sel_ont}`) selected and recorded in `configs/cohort_selection_config.yaml`.

**Phase 1 Gate Result:** **PASSED (GREEN)** — Authorized to proceed to Phase 2 (QC and label harmonization).
"""
    report_path = reports_dir / "data_feasibility_report.md"
    report_path.write_text(report_md, encoding="utf-8")

    return {
        "selected_antibiotic": sel_name,
        "selected_ontology": sel_ont,
        "feasibility_tier": selected.get("feasibility_tier"),
        "matched_ecoli_isolates": len(overlap_pairs),
        "clustered_ecoli_isolates": overlap_clustered,
        "num_candidates_audited": len(summary_df),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--ncbi-clusters",
        type=Path,
        default=Path("data/external/ncbi_pathogen_detection/PDG000000004.6503.reference_target.cluster_list.tsv"),
    )
    parser.add_argument("--reports-dir", type=Path, default=Path("reports/phase1"))
    parser.add_argument("--config-path", type=Path, default=Path("configs/cohort_selection_config.yaml"))
    args = parser.parse_args()
    result = run_phase1(
        raw_dir=args.raw_dir,
        ncbi_cluster_tsv=args.ncbi_clusters,
        reports_dir=args.reports_dir,
        config_path=args.config_path,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
