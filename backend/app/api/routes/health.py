"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas import HealthResponse, ReadinessResponse
from app.services.evidence_service import get_health_payload, get_readiness_payload

router = APIRouter(tags=["Health & Readiness"])


@router.get("/api/health", response_model=HealthResponse, summary="Service liveness and artifact status")
def get_health() -> HealthResponse:
    return get_health_payload()


@router.get(
    "/api/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe verifying active run files are readable",
)
def get_ready():
    ready, payload = get_readiness_payload()
    if not ready:
        return JSONResponse(status_code=503, content=payload.model_dump())
    return payload
