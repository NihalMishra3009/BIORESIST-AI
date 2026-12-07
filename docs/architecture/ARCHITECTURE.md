# BioResist-AI — System Architecture

## 1. High-Level Layers

BioResist-AI strictly separates offline scientific computation from online read-only serving and presentation:

1. **Offline Scientific Pipeline (`src/bioresist/`, `scripts/`):**
   - Downloads and verifies EMBL-EBI AMR Portal (`2026-07`), NCBI Pathogen Detection (`PDG000000004.6503`), and NCBI Datasets v2 data.
   - Executes QC (`phase2_qc.py`), genomic feature construction (`phase3_features.py`), SNP-cluster-disjoint training (`phase4_modelling.py`), validation-only calibration, exact SHAP, reliability audits (`phase5_audits.py`), and versioned artifact packaging (`phase6_artifacts.py`).
   - Writes immutable run bundles under `artifacts/runs/<run_id>/` plus trained models under `models/`.

2. **Read-Only FastAPI Service (`backend/app/`):**
   - `core/config.py` & `core/logging.py`: Validates environment configuration (`APP_ENV`, `HOST`, `PORT`, `CORS_ORIGINS`, `ARTIFACTS_DIR`, `BIORESIST_ARTIFACTS_DIR`, `DATA_DIR`, `LOG_LEVEL`) and resolves paths independently of working directory.
   - `repositories/artifact_repository.py`: Cached read-only artifact loading (`@lru_cache`) with explicit corruption guards and readiness inspection (`inspect_run_readiness`).
   - `services/evidence_service.py`: Paginated filtering (literal substring matching), isolate evidence & SHAP report assembly, and health/readiness reporting.
   - `api/routes/{health,runs,samples}.py`: Modular `GET`-only routers preserving backward-compatible schemas (`schemas/responses.py`).

3. **React + Vite Dashboard (`frontend/src/`):**
   - `api/config.ts` & `api/client.ts`: Centralized environment-driven REST client (`VITE_API_BASE_URL`).
   - `hooks/useExperimentData.ts`: Parallel artifact bootstrap state (`loading`, `error`, `artifactsReady`).
   - `components/`: App shell, splash screen, reusable UI cards/tooltips, and lazy Three.js conceptual *E. coli* engine (`components/three/`).
   - `modules/`: Seven research modules (`Overview`, `About Research`, `Sample Analysis`, `Genomic Evidence`, `Model Performance`, `Reliability Audit`, `Resistance Patterns`).

---

## 2. Storage & Why No Database Is Used

BioResist-AI does **not** use PostgreSQL, SQLite, or DuckDB in runtime serving. Frozen runs (~6.1 MB Parquet/JSON) fit comfortably in memory once per active run pointer (`artifacts/latest.json`) via `@lru_cache`, providing deterministic reproducibility, zero DB migrations, and immutable audit provenance (`run_metadata.json` SHA-256 hashes).
