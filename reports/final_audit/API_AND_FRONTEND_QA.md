# FastAPI Backend & React Frontend QA Report

**Backend:** `backend/app/{main.py,artifact_loader.py,schemas.py}` (uvicorn on `http://127.0.0.1:8000`)  
**Frontend:** `frontend/src/` (Vite dev proxy on `http://localhost:5173`, `frontend/dist/`)

---

## 1. Phase 8 — Backend Artifact & API Audit

- **Artifact Hash Integrity (`ecoli_tet_aro0000051_20261207`):** Verified SHA-256 checksums of `predictions.parquet`, `shap_values.parquet`, `metrics.json`, and `calibration.json` against `run_metadata.json["artifact_hashes"]`: **all 4 match (`True`)**.
- **Metadata & Count Consistency:** `predictions.parquet` (`10,092` rows) and `shap_values.parquet` (`10,092` rows) align 1:1 on keys `(BioSample_ID, assembly_ID, antibiotic_ontology, split)` and match `data/processed/tetracycline_feature_matrix.parquet` (`10,092` rows).
- **CWD Independence:** Tested `TestClient` with `os.chdir(PROJECT_ROOT)` and `os.chdir(PROJECT_ROOT / "backend")`: both resolve `(PROJECT_ROOT / "artifacts").resolve()` cleanly and return `active_run_id = ecoli_tet_aro0000051_20261207`, including resolving `feature_value` on sample SHAP endpoints.
- **Read-Only Enforcement:** `POST` requests to `/api/health`, `/api/runs/latest/metrics`, and `/api/runs/latest/predictions` return HTTP `405`.
- **Edge & Error Handling Verified:**
  - Unknown sample ID (`/api/runs/latest/samples/NONEXISTENT_ID`): HTTP `404` with explicit detail message.
  - Nonexistent run pointer / missing `calibration.json`: `artifacts_ready: false`, `data_status: "Awaiting experiment output"`.
  - Empty dataset (`0`-row parquets): HTTP `200`, `total_matching: 0`, `items: []`.
  - **Bug #1 Fixed (`backend/app/main.py` lines 197–200):** Initial QA found `?search=tet(A)` returned `0` results (vs. `2,261` real isolates) and `?search=[` raised `ArrowInvalid` HTTP 500 due to regex mode. Fixed with `regex=False`; verified live HTTP `200` returning `total_matching = 2261` for `tet(A)` and `0` for `[`.
  - **Bug #2 Fixed (`backend/app/artifact_loader.py` lines 67–78):** Initial QA found invalid JSON in `calibration.json` raised uncaught `JSONDecodeError`. Wrapped artifact reads cleanly; verified regression test returns `artifacts_ready: false`, `"Awaiting experiment output"` instead of HTTP 500.
- **Residual Backend Architectural Note (`LOW`):** `get_sample_evidence_report` (`backend/app/main.py` lines 233–238) joins `run.shap_values` and `run.feature_matrix` using positional `iloc[row_idx]`; this is exact for the active run (`10,092 == 10,092`), though future multi-run deployments should join explicitly on `(BioSample_ID, assembly_ID)`.

---

## 2. Phase 9 — Frontend End-to-End QA

### Modules Verified (`App.tsx`, `AppShell.tsx`, `modules/*.tsx`)
1. **Overview (`OverviewModule.tsx`):** Consumes `/api/runs/latest/metrics` for cohort counts (`10,092`, `3,863`, `6,229`), RF test Bal Acc (`98.21%`), model comparison bar chart, reliability Fisher insight (`7.5%` vs `1.1%`, `p=0.000277`), cohort attrition details, and scientific caveats. Minor cosmetic note: subtitle line 129 hardcodes `"428 unseen NCBI SNP clusters"`.
2. **Sample Analysis (`SampleAnalysisModule.tsx`):** Server-backed search/split/review-reason pagination (`/api/runs/latest/predictions`) + detail fetch (`/api/runs/latest/samples/{id}`). Preserves 3-tab report (`1. Prediction`, `2. Genomic Evidence`, `3. Reliability`), distinguishes `Lab AST` vs ML probability vs SHAP (`log-odds` LR / `prob` RF), and labels conceptual 3D viewer `"Conceptual E. coli visualization — not an isolate-specific reconstruction."`
3. **Model Performance (`ModelPerformanceModule.tsx`):** Clean split selector (`test_lineage_disjoint` `n=845`, `val_calibration` `n=847`, `unknown_lineage_audit` `n=5,853`), confusion matrices, 95% CIs, calibration tab wired to `calibration` prop, and circularity disclosure.
4. **Genomic Evidence (`GenomicEvidenceModule.tsx`):** Separates global SHAP importance, Marker vs. AST counts (`comparison_b_marker_vs_ast_counts`), and controlled `0 -> 1` sensitivity (`/api/runs/latest/sensitivity`) with explicit non-causation caveats.
5. **Reliability Audit (`ReliabilityAuditModule.tsx`):** Separates Probability Uncertainty, Genomic OOD, and Data Quality badges/thresholds, renders empirical Fisher validation (`audit_validation`), SVG reliability diagram, and interactive review queue.
6. **Resistance Patterns (`ResistancePatternsModule.tsx`):** Stratifies real cohort counts (`by_region`, `by_year >= 10`, `by_marker_profile`, `by_typing_method`), discloses `66` retained `I` units, keeps `Multi-species — Future` disabled.
7. **About Research (`AboutResearchModule.tsx`):** Displays EMBL-EBI release `2026-07`, NCBI PD `PDG000000004.6503`, Datasets v2, non-clinical notice, and scope limitations.

### Runtime & Build Verification Results
- **Vitest (`npm test`):** 1 file, **2 tests passed** (`App.test.tsx`, `1092ms` in `jsdom`): verified Splash transition, graceful WebGL error fallback to `StaticBacteriaIllustration`, all 7 modules + interactive tabs, and `Awaiting experiment output` empty state.
- **TypeScript + Vite Production Build (`npm run build`):** `tsc -b && vite build` exited `0` (`3.37s`), splitting `BacteriaScene` (`10.51 kB`) and `three` (`549.91 kB` vendor chunk).
- **Live Vite Dev Proxy (`http://localhost:5173`):** HTTP `200` on `/` and `/api/runs/latest/metrics` verified via `httpx`.
- **Verification Limitation (`NOT VERIFIED` in headless Chrome):** Live headless Chrome DevTools (`chrome-devtools` MCP) could not attach because host Chrome remote debugging (`DevToolsActivePort`) was disabled; live WebGL canvas rendering and browser visual responsive inspection should be confirmed locally at `http://localhost:5173`.
