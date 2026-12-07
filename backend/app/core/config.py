"""Environment-driven application configuration for the BioResist-AI FastAPI service."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

# Anchor default paths to the repository root so FastAPI works from any CWD (root, backend/, or container).
DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _resolve_project_root() -> Path:
    """Resolve workspace/container root containing artifacts/ and data/."""
    env_root = os.environ.get("BIORESIST_PROJECT_ROOT")
    if env_root:
        return Path(env_root).resolve()
    # Inside containers `/app` may contain `app/` directly while artifacts/ sit in `/app/artifacts`
    if (DEFAULT_PROJECT_ROOT / "artifacts").exists() or (DEFAULT_PROJECT_ROOT / "data").exists():
        return DEFAULT_PROJECT_ROOT
    backend_parent = Path(__file__).resolve().parents[2]
    if (backend_parent / "artifacts").exists() or (backend_parent / "data").exists():
        return backend_parent
    return DEFAULT_PROJECT_ROOT


PROJECT_ROOT = _resolve_project_root()


def _parse_cors_origins(raw: str | None) -> tuple[str, ...]:
    if not raw or not raw.strip():
        return ("http://localhost:5173", "http://127.0.0.1:5173")
    stripped = raw.strip()
    if stripped.startswith("["):
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return tuple(str(x).strip() for x in parsed if str(x).strip())
        except json.JSONDecodeError:
            pass
    return tuple(item.strip() for item in stripped.split(",") if item.strip())


def _resolve_path_env(value: str | None, default_rel: str) -> Path:
    if value and value.strip():
        p = Path(value.strip())
        if p.is_absolute() or p.exists():
            return p.resolve()
        return (PROJECT_ROOT / p).resolve()
    return (PROJECT_ROOT / default_rel).resolve()


@dataclass(frozen=True)
class Settings:
    app_env: str
    host: str
    port: int
    cors_origins: tuple[str, ...]
    data_dir: Path
    artifacts_dir: Path
    log_level: str


def get_settings() -> Settings:
    """Load and validate environment settings dynamically on read."""
    app_env = os.environ.get("APP_ENV", "development").strip().lower()
    if app_env not in {"development", "staging", "production", "test"}:
        app_env = "development"

    host = os.environ.get("HOST", "127.0.0.1").strip() or "127.0.0.1"
    raw_port = os.environ.get("PORT", "8000").strip()
    try:
        port = int(raw_port)
        if not (1 <= port <= 65535):
            raise ValueError("PORT out of range")
    except ValueError as exc:
        raise RuntimeError(f"Invalid PORT configuration: {raw_port!r}") from exc

    # Maintain backward compatibility: BIORESIST_ARTIFACTS_DIR overrides ARTIFACTS_DIR if explicitly set.
    raw_art = os.environ.get("BIORESIST_ARTIFACTS_DIR") or os.environ.get("ARTIFACTS_DIR")
    artifacts_dir = _resolve_path_env(raw_art, "artifacts")
    data_dir = _resolve_path_env(os.environ.get("DATA_DIR"), "data")

    log_level = os.environ.get("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
        log_level = "INFO"

    cors_origins = _parse_cors_origins(os.environ.get("CORS_ORIGINS"))
    return Settings(
        app_env=app_env,
        host=host,
        port=port,
        cors_origins=cors_origins,
        data_dir=data_dir,
        artifacts_dir=artifacts_dir,
        log_level=log_level,
    )
