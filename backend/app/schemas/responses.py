"""Pydantic response schemas for the BioResist-AI read-only API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    read_only: Literal[True]
    artifacts_ready: bool
    data_status: Literal["Experimental results", "Awaiting experiment output"]
    active_run_id: str | None = None
    disclaimer: str = "Research and surveillance-support exploration. Not for clinical diagnosis or treatment."


class ReadinessResponse(BaseModel):
    ready: bool
    status: Literal["ready", "not_ready"]
    read_only: Literal[True]
    active_run_id: str | None = None
    artifacts_dir: str
    checks: dict[str, bool]
    detail: str | None = None


class ArtifactStatusEnvelope(BaseModel):
    artifacts_ready: bool
    data_status: Literal["Experimental results", "Awaiting experiment output"]
    run_id: str | None = None
    message: str | None = None


class PredictionSummaryRow(BaseModel):
    BioSample_ID: str
    assembly_ID: str
    antibiotic_ontology: str
    split: str
    pds_cluster: str | None = None
    has_pds_cluster: bool
    harmonized_label: str
    binary_target: int
    label_source: str
    measurement: str | None = None
    measurement_sign: str | None = None
    measurement_units: str | None = None
    ast_standard: str | None = None
    laboratory_typing_method: str | None = None
    collection_year: int | None = None
    country: str | None = None
    geographical_region: str | None = None
    tet_markers_detected: str
    rule_pred_functional: int
    p_cal_lr: float
    pred_lr: int
    p_cal_rf: float
    pred_rf: int
    comp_lr_vs_ast: str
    comp_rf_vs_ast: str
    comp_marker_vs_ast: str
    comp_lr_vs_marker: str
    comp_rf_vs_marker: str
    flag_prob_uncertain_lr: bool
    flag_prob_uncertain_rf: bool
    flag_ood_genomic: bool
    ood_l1_distance: int
    flag_unknown_lineage: bool
    flag_data_quality: bool
    flag_any_review_rf: bool
    flag_any_review_lr: bool


class PredictionsPageResponse(BaseModel):
    artifacts_ready: bool
    run_id: str | None = None
    total_matching: int
    limit: int
    offset: int
    items: list[PredictionSummaryRow]


class ShapDriverItem(BaseModel):
    feature: str
    feature_value: float | None = None
    shap_value: float


class SampleEvidenceReportResponse(BaseModel):
    artifacts_ready: bool
    run_id: str | None = None
    BioSample_ID: str
    assembly_ID: str
    antibiotic_ontology: str
    split: str
    provenance: dict[str, Any]
    laboratory_ast: dict[str, Any]
    assembly_quality: dict[str, Any]
    genomic_markers: dict[str, Any]
    predictions: dict[str, Any]
    three_comparisons: dict[str, str]
    three_review_reasons: dict[str, Any]
    shap_explanation: dict[str, Any]
    scientific_disclaimers: list[str]


class RunMetadataResponse(BaseModel):
    artifacts_ready: bool
    data_status: str
    metadata: dict[str, Any] | None = None


class MetricsResponse(BaseModel):
    artifacts_ready: bool
    data_status: str
    metrics: dict[str, Any] | None = None


class CalibrationResponse(BaseModel):
    artifacts_ready: bool
    data_status: str
    calibration: dict[str, Any] | None = None


class SensitivityFeatureRow(BaseModel):
    feature: str
    amr_element_symbol: str
    cohort_prevalence: float
    mean_delta_lr_0_to_1: float
    mean_delta_rf_0_to_1: float
    max_abs_delta_rf: float


class SensitivityResponse(BaseModel):
    artifacts_ready: bool
    run_id: str | None = None
    note: str
    global_shap_top20: list[dict[str, Any]]
    controlled_feature_sensitivity: list[SensitivityFeatureRow]


class ResistancePatternsResponse(BaseModel):
    artifacts_ready: bool
    run_id: str | None = None
    organism: str | None = None
    antibiotic_name: str | None = None
    antibiotic_ontology: str | None = None
    intermediate_retained_count: int | None = None
    multi_species_status: str = "Future (disabled in E. coli prototype)"
    patterns: dict[str, Any] | None = None
