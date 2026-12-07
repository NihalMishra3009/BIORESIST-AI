"""Read-only FastAPI application entrypoint serving BioResist-AI experiment artifacts."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import health, runs, samples
from app.core.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    """Create and configure the read-only BioResist-AI FastAPI application."""
    settings = get_settings()
    logger = configure_logging(settings.log_level)
    logger.info(
        "Initializing BioResist-AI API (env=%s, artifacts_dir=%s, data_dir=%s)",
        settings.app_env,
        settings.artifacts_dir,
        settings.data_dir,
    )

    application = FastAPI(
        title="BioResist-AI Read-Only Research API",
        version="0.1.0",
        description=(
            "Read-only REST API serving completed BioResist-AI experiment artifacts. "
            "Does not trigger model training or live SHAP computation. "
            "Research and surveillance-support exploration only; not for clinical diagnosis or treatment."
        ),
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @application.exception_handler(Exception)
    async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("bioresist.api").exception("Unhandled server error on %s", request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error while serving read-only experiment artifacts."},
        )

    application.include_router(health.router)
    application.include_router(runs.router)
    application.include_router(samples.router)
    return application


app = create_app()
