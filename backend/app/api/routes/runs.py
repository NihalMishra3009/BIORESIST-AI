"""Read-only run-level metadata, metrics, calibration, patterns, and paginated predictions routes."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query

from app.schemas import (
    CalibrationResponse,
    MetricsResponse,
    PredictionsPageResponse,
    ResistancePatternsResponse,
    RunMetadataResponse,
    SensitivityResponse,
)
from app.services.evidence_service import (
    get_latest_calibration_payload,
    get_latest_metadata_payload,
    get_latest_metrics_payload,
    get_latest_patterns_payload,
    get_latest_sensitivity_payload,
    query_predictions,
)

router = APIRouter(prefix="/api/runs/latest", tags=["Experiment Artifacts"])


@router.get("/metadata", response_model=RunMetadataResponse, summary="Latest experiment provenance metadata")
def get_latest_metadata() -> RunMetadataResponse:
    return get_latest_metadata_payload()


@router.get("/metrics", response_model=MetricsResponse, summary="Model evaluation metrics and SHAP summaries")
def get_latest_metrics() -> MetricsResponse:
    return get_latest_metrics_payload()


@router.get("/calibration", response_model=CalibrationResponse, summary="Validation calibration & frozen thresholds")
def get_latest_calibration() -> CalibrationResponse:
    return get_latest_calibration_payload()


@router.get("/sensitivity", response_model=SensitivityResponse, summary="Controlled 0->1 feature sensitivity")
def get_latest_sensitivity() -> SensitivityResponse:
    return get_latest_sensitivity_payload()


@router.get("/patterns", response_model=ResistancePatternsResponse, summary="E. coli cohort stratification patterns")
def get_latest_patterns() -> ResistancePatternsResponse:
    return get_latest_patterns_payload()


@router.get("/predictions", response_model=PredictionsPageResponse, summary="Filter and paginate evaluated isolates")
def list_predictions(
    split: str | None = Query(default=None),
    review_reason: Literal["any", "prob_uncertain", "ood_genomic", "data_quality", "unknown_lineage"] | None = Query(
        default=None
    ),
    comp_rf_vs_ast: str | None = Query(default=None),
    comp_marker_vs_ast: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> PredictionsPageResponse:
    return query_predictions(
        split=split,
        review_reason=review_reason,
        comp_rf_vs_ast=comp_rf_vs_ast,
        comp_marker_vs_ast=comp_marker_vs_ast,
        search=search,
        limit=limit,
        offset=offset,
    )
