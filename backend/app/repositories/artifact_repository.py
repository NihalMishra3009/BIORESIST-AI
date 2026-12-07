"""Read-only repository for versioned BioResist-AI experiment artifacts."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.core.config import PROJECT_ROOT, get_settings

logger = logging.getLogger("bioresist.api.repository")

REQUIRED_ARTIFACT_FILES = (
    "predictions.parquet",
    "metrics.json",
    "shap_values.parquet",
    "calibration.json",
    "run_metadata.json",
)


@dataclass(frozen=True)
class LoadedRun:
    run_id: str
    run_dir: Path
    metadata: dict[str, Any]
    metrics: dict[str, Any]
    calibration: dict[str, Any]
    predictions: pd.DataFrame
    shap_values: pd.DataFrame
    shap_feature_names: list[str]
    feature_matrix: pd.DataFrame | None


def get_artifacts_root() -> Path:
    """Resolve artifact root from environment configuration independently of CWD."""
    return get_settings().artifacts_dir


def get_data_root() -> Path:
    """Resolve data root from environment configuration independently of CWD."""
    return get_settings().data_dir


def _clean_record(d: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in d.items():
        if isinstance(v, (np.integer,)):
            out[k] = int(v)
        elif isinstance(v, (np.floating,)):
            out[k] = None if np.isnan(v) else float(v)
        elif isinstance(v, (np.bool_,)):
            out[k] = bool(v)
        elif pd.isna(v):
            out[k] = None
        else:
            out[k] = v
    return out


def _resolve_run_dir(root: Path, latest: dict[str, Any]) -> Path | None:
    run_id = latest.get("latest_run_id")
    if not run_id:
        return None
    run_dir = root / "runs" / str(run_id)
    if run_dir.exists():
        return run_dir
    raw_run_path = latest.get("run_path")
    if not raw_run_path:
        return None
    alt = Path(raw_run_path)
    if not alt.is_absolute():
        alt = (PROJECT_ROOT / alt).resolve()
    return alt if alt.exists() else None


@lru_cache(maxsize=4)
def _load_run_cached(run_dir_str: str, run_id: str, latest_mtime_ns: int, fmat_path_str: str) -> LoadedRun | None:
    """Load validated artifacts from disk once per active run pointer."""
    _ = latest_mtime_ns
    run_dir = Path(run_dir_str)
    try:
        metadata = json.loads((run_dir / "run_metadata.json").read_text(encoding="utf-8"))
        metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
        calibration = json.loads((run_dir / "calibration.json").read_text(encoding="utf-8"))
        predictions = pd.read_parquet(run_dir / "predictions.parquet")
        shap_values = pd.read_parquet(run_dir / "shap_values.parquet")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load experiment run '%s' from '%s': %s", run_id, run_dir, exc)
        return None

    shap_feature_names = [
        c.removeprefix("shap_rf__")
        for c in shap_values.columns
        if c.startswith("shap_rf__")
    ]

    fmat_path = Path(fmat_path_str)
    feature_matrix = None
    if fmat_path.exists():
        try:
            feature_matrix = pd.read_parquet(fmat_path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Optional feature matrix '%s' could not be loaded: %s", fmat_path, exc)

    return LoadedRun(
        run_id=run_id,
        run_dir=run_dir,
        metadata=metadata,
        metrics=metrics,
        calibration=calibration,
        predictions=predictions,
        shap_values=shap_values,
        shap_feature_names=shap_feature_names,
        feature_matrix=feature_matrix,
    )


def load_latest_run(artifacts_root_str: str | None = None) -> LoadedRun | None:
    """Load frozen artifacts for the active run strictly read-only. Returns None if unavailable."""
    root = Path(artifacts_root_str).resolve() if artifacts_root_str else get_artifacts_root()
    latest_file = root / "latest.json"
    if not latest_file.exists():
        return None

    try:
        latest = json.loads(latest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    run_id = latest.get("latest_run_id")
    run_dir = _resolve_run_dir(root, latest)
    if not run_id or run_dir is None:
        return None

    if not all((run_dir / fname).exists() for fname in REQUIRED_ARTIFACT_FILES):
        return None

    mtime_ns = latest_file.stat().st_mtime_ns
    fmat_path = get_data_root() / "processed" / "tetracycline_feature_matrix.parquet"
    return _load_run_cached(str(run_dir.resolve()), str(run_id), mtime_ns, str(fmat_path))


load_latest_run.cache_clear = _load_run_cached.cache_clear  # type: ignore[attr-defined]


def inspect_run_readiness(artifacts_root_str: str | None = None) -> dict[str, Any]:
    """Perform explicit diagnostic checks on the active artifact pointer and required files."""
    root = Path(artifacts_root_str).resolve() if artifacts_root_str else get_artifacts_root()
    latest_file = root / "latest.json"
    checks: dict[str, bool] = {
        "artifacts_dir_exists": root.exists(),
        "latest_pointer_exists": latest_file.exists(),
        "latest_pointer_valid_json": False,
        "run_dir_exists": False,
        "required_files_present": False,
        "artifacts_readable": False,
        "feature_matrix_present": (get_data_root() / "processed" / "tetracycline_feature_matrix.parquet").exists(),
    }
    if not latest_file.exists():
        return {"ready": False, "run_id": None, "artifacts_dir": str(root), "checks": checks, "detail": "latest.json missing"}

    try:
        latest = json.loads(latest_file.read_text(encoding="utf-8"))
        checks["latest_pointer_valid_json"] = True
    except (OSError, json.JSONDecodeError) as exc:
        return {"ready": False, "run_id": None, "artifacts_dir": str(root), "checks": checks, "detail": f"Invalid latest.json: {exc}"}

    run_id = latest.get("latest_run_id")
    run_dir = _resolve_run_dir(root, latest)
    if not run_id or run_dir is None:
        return {"ready": False, "run_id": run_id, "artifacts_dir": str(root), "checks": checks, "detail": "Resolved run directory missing"}
    checks["run_dir_exists"] = True

    checks["required_files_present"] = all((run_dir / fname).exists() for fname in REQUIRED_ARTIFACT_FILES)
    if not checks["required_files_present"]:
        return {"ready": False, "run_id": str(run_id), "artifacts_dir": str(root), "checks": checks, "detail": "One or more required artifact files missing"}

    loaded = load_latest_run(str(root))
    checks["artifacts_readable"] = loaded is not None and not loaded.predictions.empty and not loaded.shap_values.empty
    if loaded is None:
        return {"ready": False, "run_id": str(run_id), "artifacts_dir": str(root), "checks": checks, "detail": "Artifact files exist but failed validation/deserialization"}
    if loaded.predictions.empty or loaded.shap_values.empty:
        return {"ready": False, "run_id": str(run_id), "artifacts_dir": str(root), "checks": checks, "detail": "Prediction or SHAP Parquet table is empty"}

    return {"ready": True, "run_id": loaded.run_id, "artifacts_dir": str(root), "checks": checks, "detail": None}


def row_to_summary_dict(row: pd.Series) -> dict[str, Any]:
    return _clean_record(row.to_dict())
