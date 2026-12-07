"""Backward-compatible re-export facade for app.repositories.artifact_repository."""

from __future__ import annotations

from app.core.config import PROJECT_ROOT
from app.repositories.artifact_repository import (
    REQUIRED_ARTIFACT_FILES,
    LoadedRun,
    _clean_record,
    get_artifacts_root,
    get_data_root,
    inspect_run_readiness,
    load_latest_run,
    row_to_summary_dict,
)

__all__ = [
    "PROJECT_ROOT",
    "REQUIRED_ARTIFACT_FILES",
    "LoadedRun",
    "_clean_record",
    "get_artifacts_root",
    "get_data_root",
    "inspect_run_readiness",
    "load_latest_run",
    "row_to_summary_dict",
]
