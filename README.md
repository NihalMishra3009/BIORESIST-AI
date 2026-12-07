# BioResist-AI

**An Evidence-Aware Framework for Auditing Genomic Predictions of Antibiotic Resistance in Bacteria**  
*University of Mumbai — Aavishkar 2026–27 (Category 3: Pure Sciences)*

> **Intended Use:** Research and surveillance-support exploration only. Genomic prediction does not replace laboratory antimicrobial susceptibility testing (AST), and this prototype is not for clinical diagnosis or treatment.

---

## Key Capabilities

- **Lineage-Disjoint Evaluation (`n = 845`):** Trains and evaluates Logistic Regression (Platt calibrated), Random Forest, and an antibiotic-specific Rule-Based Baseline on held-out NCBI SNP clusters (`test_lineage_disjoint`), keeping `unknown_lineage_audit` separated.
- **Exact Explainability (SHAP + Perturbation Sensitivity):** Separates statistical SHAP attributions (RF probability units & LR log-odds units) from AMRFinderPlus marker detections and controlled non-causal `0 → 1` perturbation sweeps.
- **Three-Channel Reliability Audit:** Evaluates **Probability Uncertainty**, **Outside Training Distribution (OOD)** genomic profiles, and **Data-Quality Concerns**, validated with one-sided Fisher exact error-enrichment tests (`7.5% vs 1.1%`, `p = 0.000277`).
- **Strict Offline / Online Separation:** Immutable versioned artifacts (`ecoli_tet_aro0000051_20261207`) are served over a cached, strictly read-only FastAPI REST API (`GET`-only) consumed by a React + TypeScript + Three.js research dashboard.

---

## System & Pipeline Architecture

BioResist-AI strictly decouples offline model training and artifact generation from the read-only production serving layer. Frozen experiment bundles (~6.1 MB Parquet/JSON) are resolved via `artifacts/latest.json` and cached in memory (`@lru_cache`), eliminating runtime database overhead while preserving cryptographic SHA-256 provenance.

### Software & Deployment Architecture

```mermaid
flowchart LR
    subgraph Offline["Offline Scientific Pipeline (src/bioresist/, scripts/)"]
        P1["Phase 1–2: EMBL-EBI AMR, NCBI Clusters & QC"] --> P2["Phase 3: 138 Genomic Features"]
        P2 --> P3["Phase 4: Cluster-Disjoint Training & Calibration"]
        P3 --> P4["Phase 5–6: Exact SHAP, OOD/DQ Audit & Export"]
    end

    subgraph Bundle["Immutable Artifacts & Models"]
        ART[("artifacts/runs/ecoli_tet_aro0000051_20261207/<br/>metrics.json, calibration.json,<br/>predictions.parquet, shap_values.parquet,<br/>run_metadata.json")]
        MOD[("models/<br/>logistic_regression.joblib<br/>random_forest.joblib")]
        PTR["artifacts/latest.json"]
    end

    subgraph Backend["Read-Only FastAPI Service (backend/app/, :8000)"]
        CFG["core/config.py & logging.py"]
        REPO["repositories/artifact_repository.py<br/>(@lru_cache + readiness checks)"]
        SVC["services/evidence_service.py<br/>(literal search, isolate report)"]
        API["api/routes/<br/>GET /api/health, /api/ready<br/>GET /api/runs/latest/*<br/>GET /api/samples/{id}"]
        CFG --> REPO --> SVC --> API
    end

    subgraph Frontend["Nginx (:8080) + React/Vite/Three.js Dashboard (frontend/src/)"]
        CLIENT["api/client.ts & useExperimentData.ts"]
        SPLASH["3D E. coli Splash (Three.js)"]
        MODS["7 Research Modules<br/>Overview · About · Sample Analysis · Genomic Evidence<br/>Model Performance · Reliability Audit · Resistance Patterns"]
        CLIENT --> SPLASH
        CLIENT --> MODS
    end

    P4 --> ART
    P4 --> MOD
    PTR --> REPO
    ART --> REPO
    API -->|"HTTP GET JSON (same-origin /api proxy in Docker)"| CLIENT
```

### Offline Scientific & Reliability Audit Flow

```mermaid
flowchart TD
    D1["EMBL-EBI AMR Portal 2026-07<br/>E. coli + Tetracycline (ARO_0000051)"] --> QC["Assembly & Metadata QC<br/>(CheckM, contigs, N50, MIC provenance)"]
    D2["NCBI Pathogen Detection PDG000000004.6503<br/>& Datasets v2"] --> QC
    QC --> COHORT["Binary Cohort: 10,092 (3,863 R / 6,229 S)<br/>+ 66 Intermediate retained separately"]
    COHORT --> SPLIT["SNP-Cluster-Disjoint Split<br/>train / val_calibration / test_lineage_disjoint (n=845)<br/>+ separate unknown_lineage_audit"]
    SPLIT --> TRAIN["Models (138 features)<br/>Rule Baseline · Logistic Regression · Random Forest"]
    TRAIN --> CAL["Validation-Only Calibration & Threshold Selection<br/>(val_calibration)"]
    CAL --> AUDIT["Independent 3-Channel Audit<br/>1. Probability Uncertainty<br/>2. OOD Genomic Profile<br/>3. Data-Quality Concerns"]
    CAL --> SHAP["Exact SHAP Attributions<br/>RF (probability) & LR (log-odds)"]
    AUDIT --> PKG["Frozen Release Bundle + SHA-256 Digest"]
    SHAP --> PKG
```

> Deeper architectural details are documented in [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md) and [docs/api/API_REFERENCE.md](docs/api/API_REFERENCE.md).

---

## UI Screenshots

All screenshots below were captured from the live BioResist-AI web interface connected to run `ecoli_tet_aro0000051_20261207`.

### 1. Introductory 3D *E. coli* Splash Experience
Interactive Three.js conceptual *Escherichia coli* visualization introducing the research platform and active organism/antibiotic/run context.

![BioResist-AI 3D Splash Screen](docs/screenshots/01-splash.png)

### 2. Overview Dashboard
Summarizes cohort size (`10,092` binary isolates, `3,863` Resistant / `6,229` Susceptible, `+66` Intermediate retained separately), `138` genomic features, the 6-stage audit workflow, primary `Lineage-Disjoint Test (n=845)` balanced accuracy (`98.21%` RF), and Fisher exact error enrichment (`7.5% vs 1.1%`, `p = 0.000277`).

![BioResist-AI Overview Dashboard](docs/screenshots/02-overview.png)

### 3. Sample Analysis (Isolate-Level Five-Part Hierarchy)
Inspects an individual isolate (`BioSample_ID`, assembly ID, SNP cluster, AST MIC/method) alongside model predictions, exact isolate-level SHAP drivers, three-channel review warnings, and an interactive conceptual 3D cell viewer.

![BioResist-AI Sample Analysis](docs/screenshots/03-sample-analysis.png)

### 4. Model Performance & Lineage-Disjoint Benchmarks
Compares the antibiotic-specific Rule-Based Baseline (`97.36%`), Logistic Regression (`98.03%`, `MCC 0.9589`), and Random Forest (`98.21%`, `MCC 0.9615`) with cluster-bootstrap 95% CIs, confusion matrices, and separated `Unknown-Lineage Audit` evaluation.

![BioResist-AI Model Performance](docs/screenshots/04-model-performance.png)

### 5. Genomic Evidence (SHAP Attribution vs. Marker Co-Selection)
Distinguishes global SHAP model attribution (`tet_meta__max_tet_identity`, `tet_meta__max_tet_coverage`, `tet_meta__n_complete_tet_hits`, `tet(A)`) from AMRFinderPlus marker detections and non-causal `0 → 1` single-gene sensitivity sweeps.

![BioResist-AI Genomic Evidence](docs/screenshots/05-genomic-evidence.png)

### 6. Reliability Audit & Error-Enrichment Validation
Evaluates **Probability Uncertainty**, **Outside Training Distribution (OOD)**, and **Data-Quality Concerns** independently using validation-frozen thresholds, 10-bin calibration curves, and one-sided Fisher exact error-concentration tests.

![BioResist-AI Reliability Audit](docs/screenshots/06-reliability-audit.png)

### 7. Resistance Patterns (Exploratory Cohort Stratification)
Explores sampled isolate counts and observed resistance percentages across Geographic Region, Collection Year, Marker Profiles, and Typing Method with explicit public-dataset scope caveats and a disabled future multi-species preview toggle.

![BioResist-AI Resistance Patterns](docs/screenshots/07-resistance-patterns.png)

---

## Repository Structure

```text
BIORESIST-AI/
├── backend/                  # Modular read-only FastAPI service (core, schemas, repositories, services, api/routes)
├── frontend/                 # React + Vite + TypeScript + Tailwind + Three.js dashboard & Nginx Dockerfile
├── src/bioresist/            # Reproducible offline 6-phase ML pipeline (phase1_feasibility → phase6_artifacts, shap_exact)
├── scripts/                  # Offline EMBL-EBI / NCBI / CheckM data download scripts
├── data/                     # Provenance manifests (data/README.md) & processed feature matrix (Git LFS)
├── models/                   # Frozen scikit-learn models: logistic_regression.joblib, random_forest.joblib (Git LFS)
├── artifacts/                # Active pointer (latest.json) & frozen bundle ecoli_tet_aro0000051_20261207 (Git LFS)
├── reports/                  # Phase 1–5 reports, research synthesis & independent MVP audit
├── docs/                     # Architecture, REST API, deployment docs & captured UI screenshots
├── tests/                    # Backend & pipeline pytest suite
├── docker-compose.yml        # Full-stack production orchestration (backend :8000, frontend :8080)
└── render.yaml               # Render blueprint for backend deployment
```

---

## Quick Start

### Option A: Docker Compose (Recommended Production Preview)

```powershell
docker compose up -d --wait
```

- Dashboard UI: `http://127.0.0.1:8080`
- Backend Health / Readiness: `http://127.0.0.1:8080/api/ready` (or `http://127.0.0.1:8000/api/ready`)

Stop containers when finished:

```powershell
docker compose down
```

### Option B: Local Development

#### 1. Environment Configuration
```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

#### 2. Python Environment & Backend Tests
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
```

#### 3. Run Read-Only FastAPI & React Dashboard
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

#### 4. Re-Run Offline Pipeline (Optional)
Raw data download (`scripts/download_data.py`, `scripts/download_ncbi_clusters.py`, `scripts/fetch_assembly_quality.py`) and Phases 1–6 (`python -m bioresist.phase1_feasibility` → `phase6_artifacts`) preserve all existing manifests and outputs.

---

## Documentation

- [System Architecture](docs/architecture/ARCHITECTURE.md)
- [REST API Reference](docs/api/API_REFERENCE.md)
- [Deployment Guide](docs/deployment/DEPLOYMENT.md)
- [Project Audit Report](docs/PROJECT_AUDIT_REPORT.md)
- [Data & Artifact Guide](data/README.md)
- [Project Status](PROJECT_STATUS.md) · [Decisions Log](DECISIONS_LOG.md) · [Experiment Log](EXPERIMENT_LOG.md)
- [Final Research Report](reports/research/final_research_report.md) · [Independent MVP Audit](reports/final_audit/FINAL_MVP_AUDIT_REPORT.md)
