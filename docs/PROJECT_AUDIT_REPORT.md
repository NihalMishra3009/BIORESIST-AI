# BioResist-AI — Phase 1 Complete Project Audit & Restructuring Plan

**Audit Date:** 2026-12-08  
**Project Root:** `C:\Users\nihal\OneDrive\Desktop\BIORESIST-AI`  
**Status:** Pre-Restructuring Phase 1 Audit (Zero functional or scientific files modified)

---

## 1. Confirmed Technology Stack (Derived Directly from Source)

| Layer | Technologies Confirmed in Source |
|---|---|
| **Frontend** | React `18.3.1`, TypeScript `~5.7`, Vite `6.0.11`, Tailwind CSS `^4.0`, `three ^0.187.0` (`@types/three`), `lucide-react ^0.469.0`, Vitest `2.1.8` + `@testing-library/react` (`jsdom`) |
| **Backend API** | Python `3.11.9`, FastAPI `0.165.2`, Pydantic `2.14.4`, Uvicorn `0.56.0`, Pandas `3.0.6`, NumPy `2.4.6`, PyArrow `26.0.1` |
| **Offline ML & Scientific Pipeline (`src/bioresist/`)** | Scikit-learn `1.9.0`, SciPy `1.17.1`, Joblib `1.6.0`, PyYAML `6.0.4`, `shap==0.51.0` + exact NumPy/TreeSHAP module (`shap_exact.py`), Pytest `9.2.0` |
| **Data & Storage Architecture** | **File & Frozen-Artifact Architecture (NO SQL Database).** Local Parquet (`phenotype.parquet`, `genotype.parquet`, `predictions.parquet`, `shap_values.parquet`, etc.), TSV (`cluster_list.tsv`), JSON (`metrics.json`, `calibration.json`, `run_metadata.json`, `latest.json`), and Joblib (`.joblib`). *Note:* `duckdb==2.0.1` is present in `requirements.txt` but unused by any source file and blocked by host Windows Application Control (`_duckdb.pyd`). |

---

## 2. Complete Current Inventory & File Sizes

### A. Root & Configuration
- `.gitignore` (384 B) — ignores `.venv/`, `__pycache__/`, `data/raw/*.parquet`, `data/processed/*.parquet`, `*.joblib`, `frontend/{node_modules,dist,.vite}/`. **Gaps:** does NOT ignore `.env` / `.env.*`, `data/external/**/*.tsv` (`22.4 MB`!), `data/external/**/*.parquet`, or `logs/`. Missing `.dockerignore`, `LICENSE`, `Dockerfile`, `docker-compose.yml`, and `.env.example`.
- `pyproject.toml` (420 B), `requirements.txt` (1,464 B), `configs/cohort_selection_config.yaml` (2,009 B).
- Root docs: `README.md`, `PROJECT_STATUS.md`, `DECISIONS_LOG.md`, `EXPERIMENT_LOG.md`, `DATA_DICTIONARY.md`.
- Git state: `master` branch has **0 commits yet** (all files currently untracked `??`).

### B. Frontend (`frontend/`)
- `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts` (proxies `/api` to `http://127.0.0.1:8000` in dev; splits `three` vendor chunk), `frontend/index.html`, `frontend/tsconfig*.json`.
- `frontend/src/`:
  - `App.tsx`, `App.test.tsx`, `main.tsx`, `index.css`, `vite-env.d.ts`, `test/setup.ts`
  - `api/client.ts` (uses `import.meta.env.VITE_API_BASE_URL ?? ""`)
  - `types/api.generated.ts`
  - `components/`: `AppShell.tsx`, `SplashScreen.tsx`, `three/{BacteriaScene,BacteriaViewer,MicroscopicEnvironment,biologyAssets}`, `ui/{AnimatedMetric,ExpandableDetails,Glossary,InfoTooltip,MetricCard,ResearchCard,ScientificChart,SectionHeader,StateViews,StatusBadge}`
  - `modules/` (7 active modules): `OverviewModule`, `SampleAnalysisModule`, `ModelPerformanceModule`, `GenomicEvidenceModule`, `ReliabilityAuditModule`, `ResistancePatternsModule`, `AboutResearchModule`
- **Unused code found:** `frontend/src/components/ui/AnimatedMetric.tsx` is no longer imported anywhere (`OverviewModule.tsx` uses `MetricCard.tsx`).
- **Missing:** `frontend/.env.example`.

### C. Backend (`backend/`)
- `backend/app/`:
  - `main.py` (347 lines: FastAPI app, CORS hardcoded `localhost:5173`/`127.0.0.1:5173`, 8 `GET` endpoints, sample filtering & evidence formatting inline)
  - `artifact_loader.py` (138 lines: `BIORESIST_ARTIFACTS_DIR` env var, `PROJECT_ROOT`-anchored `artifacts/` and `data/processed/tetracycline_feature_matrix.parquet`, `@lru_cache`)
  - `schemas.py` (141 lines: Pydantic response models)
  - `backend/scripts/generate_ts_types.py`
- **Architectural gaps:** Monolithic `main.py` mixes routing, environment CORS config, filtering/repository logic, and sample report construction; `CORS_ORIGINS`, `APP_ENV`, `HOST`, `PORT`, `LOG_LEVEL`, `DATA_DIR` are not centralized in a `core/config.py` settings module; no `backend/.env.example` or `backend/requirements.txt`.

### D. Offline ML Pipeline, Data, Models, Artifacts & Reports
- `src/bioresist/`: `phase1_feasibility.py` .. `phase6_artifacts.py`, `shap_exact.py`
- `scripts/`: `download_data.py`, `download_ncbi_clusters.py`, `fetch_assembly_quality.py`
- `tests/`: `test_api.py`, `test_phase1.py` .. `test_phase6.py`, `test_shap_exact.py` (**13 passing tests**, tied directly to `data/`, `configs/`, `reports/`, `artifacts/`)
- `data/`:
  - `raw/`: `genotype.parquet` (28.4 MB), `phenotype.parquet` (8.7 MB), `phenotype_genotype_merged.parquet` (4.9 MB), manifests/md5sums
  - `external/`: `PDG000000004.6503.reference_target.cluster_list.tsv` (**22.4 MB**), `assembly_quality.parquet` (400 KB), source manifests
  - `processed/`: 7 Parquet files (~7.77 MB total)
- `models/`: `logistic_regression.joblib` (5.7 KB), `random_forest.joblib` (3.3 MB)
- `artifacts/`: `latest.json` + `runs/ecoli_tet_aro0000051_20261207/` (`predictions.parquet` 798 KB, `shap_values.parquet` 5.2 MB, `metrics.json` 31 KB, `calibration.json` 24 KB, `run_metadata.json` 8.2 KB)
- `reports/`: `phase1/`..`phase5/`, `research/` (4 docs), `final_audit/` (10 audit reports)

---

## 3. Database Determination (Phase 5 Preview)

BioResist-AI **does not use a database**. All serving endpoints are strictly read-only `GET` routes backed by cached, immutable Parquet/JSON experiment run files (`artifacts/runs/<run_id>/`) generated offline. Introducing PostgreSQL/DuckDB into the live API would add operational overhead without scientific or latency benefit. Therefore, **no `database/` directory will be created**, and the artifact-based read-only architecture will be preserved cleanly.

---

## 4. Proposed Restructuring & Cleanup Plan (Safe & Path-Preserving)

To keep all scientific tests (`tests/test_phase1..6.py`), pipeline scripts, and frozen experiment artifacts working cleanly without breaking paths:

1. **Checkpoint Before Editing:** Tag/record exact clean baseline state (`git init` safe or manifest verification snapshot without rewriting history).
2. **Backend Modularization (`backend/app/` — Zero Breaking API Changes):**
   - `backend/app/core/config.py`: Centralized `Settings` loaded from `APP_ENV`, `HOST`, `PORT`, `CORS_ORIGINS`, `ARTIFACTS_DIR` (preserving `BIORESIST_ARTIFACTS_DIR` alias), `DATA_DIR`, `LOG_LEVEL`, with startup validation.
   - `backend/app/core/logging.py`: Structured logging setup.
   - `backend/app/repositories/artifact_repository.py`: Cached artifact loading & dataset lookup (`load_latest_run`, `get_artifacts_root` cleanly factored; keep `backend/app/artifact_loader.py` as thin backward-compatible re-export shim so `tests/test_api.py` passes unchanged!).
   - `backend/app/services/evidence_service.py`: Sample search/filtering, pagination, and 3-comparison/SHAP report assembly separated from routes.
   - `backend/app/api/routes/{health,runs,samples}.py`: Modular FastAPI `APIRouter` endpoints preserving identical paths, schemas, and status codes, plus `/api/ready` readiness check.
   - `backend/app/schemas/`: Export `schemas.py` cleanly (keeping `from app.schemas import ...` backward-compatible).
   - Add `backend/.env.example` and `backend/requirements.txt` (runtime subset synced cleanly with root `requirements.txt`, excluding blocked `duckdb` or documenting clearly).
3. **Frontend Cleanup (`frontend/`):**
   - Confirm and remove unused `AnimatedMetric.tsx`; verify zero dead imports (`tsc -b` + `npm test`).
   - Organize cleanly without breaking working components (`src/hooks/useExperimentData.ts` extracting API bootstrap cleanly out of `App.tsx`, centralized env config in `src/api/config.ts`, `frontend/.env.example`).
   - Add Nginx SPA fallback config (`frontend/nginx.conf`) for container/static deployment so SPA routes and `/api` proxying work out of the box.
4. **Data, Docs & Deployment Artifacts:**
   - Add `data/README.md` documenting provenance, sizes, and non-commit rules.
   - Create `docs/deployment/DEPLOYMENT.md`, `docs/architecture/ARCHITECTURE.md`, and `docs/api/API_REFERENCE.md` (linking cleanly to `reports/research/` without moving/breaking `reports/phase*` paths tested by `pytest`).
   - Create root `.dockerignore`, `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` (backend + frontend static Nginx container mounting `./artifacts` and `./data/processed` read-only — **no database service**).
   - Update `.gitignore` to protect `.env` / `.env.*`, `data/external/*.tsv`, `data/external/*.parquet`, `logs/`, IDE/temp files, while retaining lightweight provenance manifests (`*.json`, `*.yaml`, `md5sums`).
   - Add `LICENSE` (MIT/academic open research license, or confirm preference).
5. **Post-Restructuring Verification:** Run `.\.venv\Scripts\python.exe -m pytest -v`, backend startup/health/readiness checks, `cd frontend; npm test; npm run build`, and live integration verification across both services.

---

**Ready for approval to execute Phases 2–9 incrementally.**
