# BioResist-AI

**An Evidence-Aware Framework for Auditing Genomic Predictions of Antibiotic Resistance in Bacteria**  
*University of Mumbai — Aavishkar 2026–27 (Category 3: Pure Sciences)*

> **Intended Use:** Research and surveillance-support exploration only. Genomic prediction does not replace laboratory antimicrobial susceptibility testing (AST), and this prototype is not for clinical diagnosis or treatment.

---

## Repository Structure

- **`src/bioresist/`** — Reproducible offline 6-phase Python ML pipeline (`phase1_feasibility.py` → `phase6_artifacts.py`, `shap_exact.py`).
- **`backend/app/`** — Modular read-only FastAPI backend (`core/`, `schemas/`, `repositories/`, `services/`, `api/routes/`, `main.py`). Never trains models or modifies artifacts.
- **`frontend/`** — React + Vite + TypeScript + Tailwind CSS + Three.js dashboard with 7 grouped modules (`Overview`, `About Research`, `Sample Analysis`, `Genomic Evidence`, `Model Performance`, `Reliability Audit`, `Resistance Patterns` with `Multi-species — Future` disabled).
- **`data/`** — Provenance-verified raw/external data manifests and processed runtime feature matrix (`data/README.md`).
- **`models/`** — Saved scikit-learn models (`logistic_regression.joblib`, `random_forest.joblib`).
- **`artifacts/`** — Frozen versioned experiment bundle (`ecoli_tet_aro0000051_20261207`).
- **`reports/`** — Phase 1–5 technical reports, research synthesis (`reports/research/`), and independent MVP audit (`reports/final_audit/`).
- **`docs/`** — System architecture (`docs/architecture/ARCHITECTURE.md`), API reference (`docs/api/API_REFERENCE.md`), and deployment guide (`docs/deployment/DEPLOYMENT.md`).
- **`tests/`** — Pytest suite covering pipeline phases, SHAP additivity, and FastAPI endpoints.

---

## Quick Start (Local Development)

### 1. Environment Configuration
```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

### 2. Python Environment & Tests
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Run Read-Only FastAPI & React Dashboard
```powershell
# Terminal 1: FastAPI backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# Terminal 2: React Vite frontend
cd frontend
npm install
npm run dev
```

Frontend verification:
```powershell
cd frontend
npm test
npm run build
```

### 4. Re-Run Offline Pipeline (Optional)
Raw data download (`scripts/download_data.py`, `scripts/download_ncbi_clusters.py`, `scripts/fetch_assembly_quality.py`) and Phases 1–6 (`python -m bioresist.phase1_feasibility` → `phase6_artifacts`) preserve all existing manifests and outputs.

---

## Documentation

- [System Architecture](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/docs/architecture/ARCHITECTURE.md)
- [REST API Reference](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/docs/api/API_REFERENCE.md)
- [Deployment Guide](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/docs/deployment/DEPLOYMENT.md)
- [Data & Artifact Guide](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/data/README.md)
- [Project Status](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/PROJECT_STATUS.md) · [Decisions Log](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/DECISIONS_LOG.md) · [Experiment Log](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/EXPERIMENT_LOG.md)
- [Final Research Report](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/reports/research/final_research_report.md) · [Independent MVP Audit](file:///C:/Users/nihal/OneDrive/Desktop/BIORESIST-AI/reports/final_audit/FINAL_MVP_AUDIT_REPORT.md)
