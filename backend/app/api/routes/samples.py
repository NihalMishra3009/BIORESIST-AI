"""Sample-level evidence, AST provenance, SHAP attribution, and reliability routes."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.schemas import SampleEvidenceReportResponse
from app.services.evidence_service import build_sample_evidence_report

router = APIRouter(prefix="/api/runs/latest/samples", tags=["Sample Analysis"])


@router.get(
    "/{biosample_id}",
    response_model=SampleEvidenceReportResponse,
    summary="Detailed single-isolate AST, prediction, SHAP, and reliability report",
)
def get_sample_evidence_report(
    biosample_id: str,
    assembly_id: str | None = Query(default=None),
) -> SampleEvidenceReportResponse:
    return build_sample_evidence_report(biosample_id=biosample_id, assembly_id=assembly_id)
