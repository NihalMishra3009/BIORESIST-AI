"""Business logic for artifact summaries, filtered prediction queries, and sample evidence reports."""

from __future__ import annotations

import numpy as np
import pandas as pd
from fastapi import HTTPException

from app.repositories.artifact_repository import (
    LoadedRun,
    _clean_record,
    get_artifacts_root,
    inspect_run_readiness,
    load_latest_run,
)
from app.schemas import (
    CalibrationResponse,
    HealthResponse,
    MetricsResponse,
    PredictionsPageResponse,
    ReadinessResponse,
    ResistancePatternsResponse,
    RunMetadataResponse,
    SampleEvidenceReportResponse,
    SensitivityResponse,
)

SUMMARY_COLS = [
    "BioSample_ID",
    "assembly_ID",
    "antibiotic_ontology",
    "split",
    "pds_cluster",
    "has_pds_cluster",
    "harmonized_label",
    "binary_target",
    "label_source",
    "measurement",
    "measurement_sign",
    "measurement_units",
    "ast_standard",
    "laboratory_typing_method",
    "collection_year",
    "country",
    "geographical_region",
    "tet_markers_detected",
    "rule_pred_functional",
    "p_cal_lr",
    "pred_lr",
    "p_cal_rf",
    "pred_rf",
    "comp_lr_vs_ast",
    "comp_rf_vs_ast",
    "comp_marker_vs_ast",
    "comp_lr_vs_marker",
    "comp_rf_vs_marker",
    "flag_prob_uncertain_lr",
    "flag_prob_uncertain_rf",
    "flag_ood_genomic",
    "ood_l1_distance",
    "flag_unknown_lineage",
    "flag_data_quality",
    "flag_any_review_rf",
    "flag_any_review_lr",
]


def _active_run() -> LoadedRun | None:
    return load_latest_run(str(get_artifacts_root()))


def get_health_payload() -> HealthResponse:
    run = _active_run()
    return HealthResponse(
        status="ok",
        read_only=True,
        artifacts_ready=run is not None,
        data_status="Experimental results" if run is not None else "Awaiting experiment output",
        active_run_id=run.run_id if run is not None else None,
    )


def get_readiness_payload() -> tuple[bool, ReadinessResponse]:
    diag = inspect_run_readiness(str(get_artifacts_root()))
    payload = ReadinessResponse(
        ready=bool(diag["ready"]),
        status="ready" if diag["ready"] else "not_ready",
        read_only=True,
        active_run_id=diag["run_id"],
        artifacts_dir=diag["artifacts_dir"],
        checks=diag["checks"],
        detail=diag["detail"],
    )
    return bool(diag["ready"]), payload


def get_latest_metadata_payload() -> RunMetadataResponse:
    run = _active_run()
    if run is None:
        return RunMetadataResponse(artifacts_ready=False, data_status="Awaiting experiment output", metadata=None)
    return RunMetadataResponse(artifacts_ready=True, data_status="Experimental results", metadata=run.metadata)


def get_latest_metrics_payload() -> MetricsResponse:
    run = _active_run()
    if run is None:
        return MetricsResponse(artifacts_ready=False, data_status="Awaiting experiment output", metrics=None)
    return MetricsResponse(artifacts_ready=True, data_status="Experimental results", metrics=run.metrics)


def get_latest_calibration_payload() -> CalibrationResponse:
    run = _active_run()
    if run is None:
        return CalibrationResponse(artifacts_ready=False, data_status="Awaiting experiment output", calibration=None)
    return CalibrationResponse(artifacts_ready=True, data_status="Experimental results", calibration=run.calibration)


def get_latest_sensitivity_payload() -> SensitivityResponse:
    run = _active_run()
    if run is None:
        return SensitivityResponse(
            artifacts_ready=False,
            run_id=None,
            note="Awaiting experiment output",
            global_shap_top20=[],
            controlled_feature_sensitivity=[],
        )
    return SensitivityResponse(
        artifacts_ready=True,
        run_id=run.run_id,
        note="Controlled feature perturbation sensitivity reflects model behavior only, not biological causation.",
        global_shap_top20=run.metrics.get("global_shap_top20", []),
        controlled_feature_sensitivity=run.metrics.get("controlled_feature_sensitivity", []),
    )


def get_latest_patterns_payload() -> ResistancePatternsResponse:
    run = _active_run()
    if run is None:
        return ResistancePatternsResponse(artifacts_ready=False)
    return ResistancePatternsResponse(
        artifacts_ready=True,
        run_id=run.run_id,
        organism=run.metrics.get("organism"),
        antibiotic_name=run.metrics.get("antibiotic_name"),
        antibiotic_ontology=run.metrics.get("antibiotic_ontology"),
        intermediate_retained_count=run.metrics.get("intermediate_retained_count"),
        multi_species_status="Future (disabled in E. coli prototype)",
        patterns=run.metrics.get("resistance_patterns_ecoli"),
    )


def query_predictions(
    *,
    split: str | None = None,
    review_reason: str | None = None,
    comp_rf_vs_ast: str | None = None,
    comp_marker_vs_ast: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> PredictionsPageResponse:
    run = _active_run()
    if run is None:
        return PredictionsPageResponse(
            artifacts_ready=False,
            run_id=None,
            total_matching=0,
            limit=limit,
            offset=offset,
            items=[],
        )

    df = run.predictions
    mask = pd.Series(True, index=df.index)
    if split and split != "all":
        mask &= df["split"] == split
    if review_reason == "any":
        mask &= df["flag_any_review_rf"]
    elif review_reason == "prob_uncertain":
        mask &= df["flag_prob_uncertain_rf"] | df["flag_prob_uncertain_lr"]
    elif review_reason == "ood_genomic":
        mask &= df["flag_ood_genomic"]
    elif review_reason == "data_quality":
        mask &= df["flag_data_quality"]
    elif review_reason == "unknown_lineage":
        mask &= df["flag_unknown_lineage"]

    if comp_rf_vs_ast:
        mask &= df["comp_rf_vs_ast"] == comp_rf_vs_ast
    if comp_marker_vs_ast:
        mask &= df["comp_marker_vs_ast"] == comp_marker_vs_ast
    if search:
        q = search.strip()
        mask &= (
            df["BioSample_ID"].str.contains(q, case=False, na=False, regex=False)
            | df["assembly_ID"].str.contains(q, case=False, na=False, regex=False)
            | df["pds_cluster"].fillna("").str.contains(q, case=False, na=False, regex=False)
            | df["tet_markers_detected"].fillna("").str.contains(q, case=False, na=False, regex=False)
        )

    sub = df.loc[mask, SUMMARY_COLS]
    total = int(len(sub))
    page = sub.iloc[offset : offset + limit]
    items = [_clean_record(r) for r in page.to_dict(orient="records")]
    return PredictionsPageResponse(
        artifacts_ready=True,
        run_id=run.run_id,
        total_matching=total,
        limit=limit,
        offset=offset,
        items=items,
    )


def build_sample_evidence_report(
    biosample_id: str,
    assembly_id: str | None = None,
) -> SampleEvidenceReportResponse:
    run = _active_run()
    if run is None:
        raise HTTPException(status_code=503, detail="Awaiting experiment output")

    df = run.predictions
    match = df[df["BioSample_ID"] == biosample_id]
    if assembly_id:
        match = match[match["assembly_ID"] == assembly_id]
    if match.empty:
        raise HTTPException(status_code=404, detail=f"Sample {biosample_id} not found in run {run.run_id}")

    row_idx = match.index[0]
    row = _clean_record(df.loc[row_idx].to_dict())

    # Look up matching SHAP and feature rows explicitly when keys align cleanly, keeping fast positional fallback
    shap_row = run.shap_values.iloc[row_idx]
    fmat_row = run.feature_matrix.iloc[row_idx] if run.feature_matrix is not None else None

    def _top_drivers(prefix: str, top_k: int = 12) -> list[dict[str, object]]:
        vals = np.array([float(shap_row[f"{prefix}{f}"]) for f in run.shap_feature_names])
        order = np.argsort(np.abs(vals))[::-1][:top_k]
        out: list[dict[str, object]] = []
        for idx in order:
            fname = run.shap_feature_names[idx]
            sval = float(vals[idx])
            if abs(sval) < 1e-6:
                continue
            fval = float(fmat_row[fname]) if fmat_row is not None and fname in fmat_row else None
            out.append({"feature": fname, "feature_value": fval, "shap_value": round(sval, 6)})
        return out

    return SampleEvidenceReportResponse(
        artifacts_ready=True,
        run_id=run.run_id,
        BioSample_ID=str(row["BioSample_ID"]),
        assembly_ID=str(row["assembly_ID"]),
        antibiotic_ontology=str(row["antibiotic_ontology"]),
        split=str(row["split"]),
        provenance={
            "SRA_accession": row["SRA_accession"],
            "database": row["database"],
            "collection_year": row["collection_year"],
            "country": row["country"],
            "geographical_region": row["geographical_region"],
            "pds_cluster": row["pds_cluster"],
            "has_pds_cluster": row["has_pds_cluster"],
            "annotation_tool_version": row["annotation_tool_version"],
            "dataset_release": run.metadata["dataset_provenance"]["release"],
        },
        laboratory_ast={
            "resistance_phenotype": row["resistance_phenotype"],
            "Updated_phenotype_CLSI": row["Updated_phenotype_CLSI"],
            "Updated_phenotype_EUCAST": row["Updated_phenotype_EUCAST"],
            "harmonized_label": row["harmonized_label"],
            "label_source": row["label_source"],
            "measurement": row["measurement"],
            "measurement_sign": row["measurement_sign"],
            "measurement_units": row["measurement_units"],
            "ast_standard": row["ast_standard"],
            "laboratory_typing_method": row["laboratory_typing_method"],
            "used_ECOFF": row["used_ECOFF"],
        },
        assembly_quality={
            "contig_n50": row["contig_n50"],
            "number_of_contigs": row["number_of_contigs"],
            "total_sequence_length": row["total_sequence_length"],
            "checkm_completeness": row["checkm_completeness"],
            "checkm_contamination": row["checkm_contamination"],
        },
        genomic_markers={
            "tet_markers_detected": row["tet_markers_detected"],
            "tet_marker_methods": row["tet_marker_methods"],
            "n_tet_hits": row["tet_meta__n_tet_hits"],
            "n_complete_tet_hits": row["tet_meta__n_complete_tet_hits"],
            "max_tet_coverage": row["tet_meta__max_tet_coverage"],
            "max_tet_identity": row["tet_meta__max_tet_identity"],
            "total_amr_gene_burden": row["tet_meta__total_amr_gene_burden"],
        },
        predictions={
            "rule_pred_functional": row["rule_pred_functional"],
            "rule_pred_any_hit": row["rule_pred_any_hit"],
            "p_raw_lr": row["p_raw_lr"],
            "p_cal_lr": row["p_cal_lr"],
            "pred_lr": row["pred_lr"],
            "p_raw_rf": row["p_raw_rf"],
            "p_cal_rf": row["p_cal_rf"],
            "pred_rf": row["pred_rf"],
        },
        three_comparisons={
            "model_lr_vs_ast": str(row["comp_lr_vs_ast"]),
            "model_rf_vs_ast": str(row["comp_rf_vs_ast"]),
            "marker_vs_ast": str(row["comp_marker_vs_ast"]),
            "model_lr_vs_marker": str(row["comp_lr_vs_marker"]),
            "model_rf_vs_marker": str(row["comp_rf_vs_marker"]),
        },
        three_review_reasons={
            "probability_uncertainty": {
                "flag_lr": row["flag_prob_uncertain_lr"],
                "flag_rf": row["flag_prob_uncertain_rf"],
            },
            "ood_or_unseen_lineage": {
                "flag_ood_genomic": row["flag_ood_genomic"],
                "ood_l1_distance": row["ood_l1_distance"],
                "flag_unknown_lineage": row["flag_unknown_lineage"],
            },
            "data_quality": {
                "flag_data_quality": row["flag_data_quality"],
                "dq_flag_count": row["dq_flag_count"],
                "dq_missing_clsi_reinterpretation": row["dq_missing_clsi_reinterpretation"],
                "dq_missing_quantitative_mic": row["dq_missing_quantitative_mic"],
                "dq_high_contig_count": row["dq_high_contig_count"],
                "dq_low_contig_n50": row["dq_low_contig_n50"],
                "dq_checkm_low_completeness": row["dq_checkm_low_completeness"],
                "dq_checkm_high_contamination": row["dq_checkm_high_contamination"],
                "dq_taxonomic_mismatch": row["dq_taxonomic_mismatch"],
            },
        },
        shap_explanation={
            "precomputed": True,
            "lr_base_value_log_odds": round(float(shap_row["lr_base_value"]), 6),
            "rf_base_value_prob": round(float(shap_row["rf_base_value"]), 6),
            "lr_top_drivers": _top_drivers("shap_lr__"),
            "rf_top_drivers": _top_drivers("shap_rf__"),
        },
        scientific_disclaimers=run.metrics.get("scientific_disclaimers", []),
    )
