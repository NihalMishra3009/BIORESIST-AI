# BioResist-AI — Final MVP Audit Report

**Audit Date:** 2026-12-08  
**Project Root:** `C:\Users\nihal\OneDrive\Desktop\BIORESIST-AI`  
**Audited Experiment Run:** `ecoli_tet_aro0000051_20261207`  
**Scope Locked:** *Escherichia coli* · `tetracycline` (`ARO_0000051`) · Binary Resistant (`1`) vs. Susceptible (`0`) with `66` Intermediate (`I`) preserved · Logistic Regression, Random Forest, and `rule_pred_functional` comparator · Research and surveillance-support use only.

---

## A. Executive Verdict

### **MVP CONDITIONALLY VERIFIED**

BioResist-AI passes all core data-provenance, cohort-construction, lineage-split integrity, independent metric/CI recalculation, leakage-free calibration, exact SHAP parity (verified directly against both Lundberg Algorithm 2 and official `shap==0.51.0`), FastAPI contract, and isolated Phases 1–6 pipeline reproducibility checks.

An **unconditional** `MVP VERIFIED` verdict is withheld strictly in accordance with Section 16 acceptance rules because of **three verified verification/methodological boundaries**:
1. **Live Headless Browser DOM/WebGL Check (`NOT VERIFIED` in headless Chrome):** While Vite compilation (`tsc -b && vite build`), Vitest `jsdom` tests (covering all 7 modules and SVG WebGL fallback), and live HTTP/Vite proxy routes (`http://127.0.0.1:8000` and `http://localhost:5173`) passed, live headless Chrome DevTools inspection failed to attach because host Chrome remote debugging (`DevToolsActivePort`) was disabled.
2. **External Network Re-Download (`PARTIAL` in Phase 11):** Phases 1–6 reproduced deterministically from verified, MD5/SHA-256-matched local raw files (`2026-07` Parquet views, NCBI Pathogen Detection TSV, NCBI Datasets assembly QC) into an isolated temporary directory without re-downloading upstream datasets from EMBL-EBI FTP or NCBI APIs during the audit.
3. **Methodological Conditions Observed (Transparently Documented):** Random Forest isotonic calibration leaves `0/0` test isolates inside its `[0.40, 0.60]` uncertainty band on `test_lineage_disjoint` (meaning RF audit enrichment is driven by Genomic OOD and Data Quality flags, whereas Logistic Regression benefits from all three review categories), and 280 clean isolates lack CLSI MIC reinterpretation and fall back to mixed-standard original phenotypes (flagged via `dq_missing_clsi_reinterpretation=True`).

During the audit, two genuine non-destructive bugs (`tet(A)` regex literal mismatch in `backend/app/main.py` search; unhandled corrupt-artifact exceptions in `backend/app/artifact_loader.py`) and several documentation inconsistencies (stale 6-module references vs. the current 7-module UI, plus author/DOI fixes in research reports) were identified and cleanly resolved without modifying any locked scientific methodology, labels, splits, models, thresholds, or frozen experiment artifacts.

---

## B. Phase-by-Phase Audit Status

| Audit Phase | Domain | Status | Summary Evidence |
|---|---|---|---|
| Phase 1 | Data Source & Provenance | **PASS** | All 5 raw files verified (size, MD5, SHA-256). `phenotype.parquet` (`1,714,486`), `genotype.parquet` (`1,370,205`), `phenotype_genotype_merged.parquet` (`109,338`) verified. Matched *E. coli* cohort recalculated as `15,702 / 15,941` (`98.5007%`). |
| Phase 2 | Cohort & Data Quality QC | **PASS** | `10,161` matched units -> `35` duplicate units merged, `2` AST conflicts + `1` censored MIC excluded, `66` `I` retained, `10,092` binary (`3,863 R`, `6,229 S`). Explains `10,162` NCBI Datasets query vs `10,161` matched units. |
| Phase 3 | Genomic Features & Baseline | **PASS** | `138` features (`131` `amr__*` + `7` `tet_meta__*`), 0 NaNs, 0 duplicates, 0 constants, 0 phenotype columns; `rule_pred_functional` (`3,796` pos) matches raw genotype recomputation 100%. Note: 3 `amr__*` features have 0 train prevalence (cohort-wide `X`-only threshold >=10). |
| Phase 4 | Lineage-Aware Splits | **PASS** | `StratifiedGroupKFold(n_splits=5, seed=42)` on `pds_cluster`. Zero cluster, BioSample, or assembly overlap across `train` (`2,547` / `1,282`), `val_calibration` (`847` / `412`), `test_lineage_disjoint` (`845` / `428`), `unknown_lineage_audit` (`5,853`). |
| Phase 5 | Models & Metric Recalculation | **PASS** | Independent recalculation from `predictions.parquet` and `models/*.joblib` matches `metrics.json` to 4 decimals (`0.9736`, `0.9803`, `0.9821` Bal Acc) and reproduces RF cluster-bootstrap 95% CI `[0.9715, 0.9908]`. |
| Phase 6 | Calibration & Reliability Audit | **PASS** | Platt (`tau=0.44`) & Isotonic (`tau=0.50`) & L1 OOD (`>=8` / `<3` rare tet) fitted/frozen exclusively on `val_calibration` (max diff `0.0`). Fisher p-values verified (`RF any p=0.000277`, `LR any p<1e-6`). Notes RF Prob Uncertain is `0/0` on test. |
| Phase 7 | SHAP Implementation Audit | **PASS** | Both `shap.TreeExplainer` (`max diff = 6.11e-16`) and `shap.LinearExplainer` with full background (`max diff = 0.0`) match `src/bioresist/shap_exact.py` + Lundberg Alg 2 (`3.19e-16`). Explains pre-calibration log-odds (LR) / raw probability (RF). |
| Phase 8 | Artifacts & FastAPI Audit | **PASS** | SHA-256 hashes verified (`True`). CWD-independent loading from root and `backend/`. Two bugs found & fixed (`regex=False` literal search fixing `tet(A)` 0-match / `[` crash; corrupt-file graceful handling). `pytest` 13/13 passed. |
| Phase 9 | Frontend End-to-End QA | **PARTIAL** | All 7 modules, API bindings, progressive disclosure, reduced motion, Three.js lazy SVG fallback, Vitest (2/2), `tsc -b && vite build`, and live Vite proxy (`5173`) passed. Live headless Chrome WebGL inspection `NOT VERIFIED` (`DevToolsActivePort` disabled). |
| Phase 10 | Research Documentation Audit | **PASS** | Citations & DOIs verified via web search (`gkag780`, `s41598-021-91456-0`, `gkac920`, `dkaa345`, `pcbi.1006258`, `pcbi.1007349`, `JCM.01260-18`, `s42256-019-0138-9`, `1102430`). Stale 6-module text and `Covey L.` author error fixed cleanly. |
| Phase 11 | Clean Reproducibility Test | **PASS** *(isolated local raw)* | Phases 1–6 re-executed into isolated `tempfile.TemporaryDirectory()`: exit `0` across all phases; `0.0` diff on LR/SHAP (`1.12e-14` on RF). Remote FTP re-download not repeated; `phase6_artifacts.py` CLI lacks dir overrides (`build_versioned_artifacts` invoked). |

---

## C. Key Evidence Summary

- **File Integrity & Checksums:** `data/raw/{phenotype,genotype,phenotype_genotype_merged}.parquet` sizes, MD5 (`d2ccca428bf39462f9ba6aefb33ffdf9`, `957b14ed00eaf20b5c48700a601eb283`, `1c445ca217a9b8f7369e9a57131f24e7`), and SHA-256 matched `source_manifest.json` and `md5sums` 100%.
- **Artifact SHA-256 Verification (`artifacts/runs/ecoli_tet_aro0000051_20261207/run_metadata.json`):** `predictions.parquet`, `shap_values.parquet`, `metrics.json`, and `calibration.json` all returned `sha256_match=True`.
- **Official SHAP Cross-Check:** `shap==0.51.0` ran directly in `.venv` (`TreeExplainer` diff `6.106e-16`; full-background `LinearExplainer` diff `0.0`); `duckdb==2.0.1` (`_duckdb.pyd`) remains the only blocked extension under Windows Application Control.
- **Post-Fix Regression Suite:** `.\.venv\Scripts\python.exe -m pytest -v` → **13 passed** (`2.92s`); live `http://127.0.0.1:8000/api/runs/latest/predictions?search=tet(A)` → `200` with `total_matching=2261`; `cd frontend; npm test; npm run build` verified cleanly.

---

## D. Scientific Concerns & Limitations

1. **RF Isotonic Step Calibration Sparsity (`MEDIUM`):** Isotonic regression maps RF probabilities into coarse steps, yielding `0/0` isolates inside `[0.40, 0.60]` on `test_lineage_disjoint`. Probability Uncertainty does not independently flag RF errors on the test split (only LR shows `4/6` errors in uncertainty band).
2. **Mixed-Standard Fallback Phenotypes (`MEDIUM`):** `280 / 10,092` binary isolates lack `Updated_phenotype_CLSI` and quantitative MICs; labels fall back to submitter `resistance_phenotype` (`188 EUCAST`, `68 CLSI`, `24 NaN`). Preserved with `dq_missing_clsi_reinterpretation=True` (`dq_missing_quantitative_mic=True`).
3. **Post-Split Zero-Count Features (`LOW`):** Pre-split unsupervised frequency filtering (`count >= 10` on `n = 10,092`) yields 3 `amr__*` columns with zero occurrences in `train` (`amr__blaTEM-30`, `amr__qnrB19`, `amr__tet(E)`). No target leakage, as `y` is unused.
4. **Circular Baseline Comparison (`SCIENTIFIC SCOPE`):** Both ML models and `rule_pred_functional` share AMRFinderPlus annotations from `genotype.parquet`. Thus ML vs. marker comparisons evaluate incremental model improvement over prespecified marker rules, not independent biological validation.
5. **Unclustered Cohort Fraction (`SCIENTIFIC SCOPE`):** `5,853 / 10,092` (58.0%) isolates lack an NCBI `PDS_acc` SNP cluster and are isolated in `unknown_lineage_audit` rather than treated as lineage-independent.
6. **SHAP Output Space & Collinearity (`LOW`):** `LinearSHAP` explains pre-Platt log-odds assuming independent features; `TreeSHAP` explains pre-isotonic raw probabilities. Positive attributions on MDR co-carried genes (`floR`, `aph(3'')-Ib`) reflect plasmid co-selection, not tetracycline resistance causality.

---

## E. MVP Readiness Assessment

| Dimension | Rating | Notes |
|---|---|---|
| Research Functionality | **Ready** | End-to-end E. coli tetracycline prediction, evidence explorer, calibration, OOD/DQ queue, and pattern exploration work on real artifacts. |
| Scientific Validity | **Strong (with disclosed scope)** | Zero lineage leakage, frozen validation thresholds, exact cluster CIs, and verified SHAP parity; single-organism/single-drug prototype boundaries cleanly stated. |
| Technical Functionality | **Ready** | 13/13 backend pytest tests, CWD-independent artifact loader, literal marker search fixed, corrupt JSON/Parquet graceful fallback added. |
| User Experience | **Ready (pending live Chrome check)** | 7-module linear/dark UI (`Overview` → `About Research`), conceptual 3D *E. coli* disclaimers present, `jsdom` + Vite proxy verified; manual WebGL check in local Chrome recommended. |
| Documentation | **Ready** | Citations, DOIs, 7-module architecture, and artifact/assembly counts synchronized across `README.md`, `PROJECT_STATUS.md`, and `reports/research/`. |
| Demonstration Readiness | **Ready** | Suitable for University of Mumbai Aavishkar 2026–27 presentation using real artifacts and live FastAPI + React stack. |

---

## F. Final Action Plan

### Critical Fixes
- None remaining (no data leakage, metric error, or fabrication found).

### High-Priority Fixes (Completed During Audit)
- **[FIXED]** `backend/app/main.py` lines 197–200: Added `regex=False` to `.str.contains(...)` search so marker names containing `(` / `)` (e.g., `tet(A)`) return real matches (`2,261`) instead of `0`, and regex characters like `[` no longer return HTTP 500.

### Medium-Priority Fixes (Partially Completed / Remaining)
- **[FIXED]** `backend/app/artifact_loader.py` lines 67–78: Added exception guard around JSON/Parquet reading in `_load_run_cached` so corrupt run artifacts degrade cleanly (`artifacts_ready: False`) instead of HTTP 500.
- **[FIXED]** Corrected 6-module stale UI descriptions (`README.md`, `PROJECT_STATUS.md`, `architecture_and_diagrams.md`, `poster_outline.md`) and fixed citation #5 author (`Parts L`) + citation #7 DOI (`10.1128/JCM.01260-18`) in `final_research_report.md` and `literature_matrix.md`.
- **[RECOMMENDED BEFORE DEMO]** Open `http://localhost:5173` in a local desktop browser to visually verify live WebGL 3D rendering of `BacteriaScene` across modules (`splash`, `overview`, `sample`, `genomic`, `reliability`, `patterns`), since headless Chrome DevTools (`DevToolsActivePort`) was unavailable in this environment.

### Improvements That Can Wait (Post-MVP)
- Replace hardcoded `"428 unseen NCBI SNP clusters"` in `frontend/src/modules/OverviewModule.tsx` line 129 with a serialized field in `metrics.json`.
- Expose `--processed-dir`, `--reports-dir`, and `--models-dir` CLI arguments on `src/bioresist/phase6_artifacts.py` `main()` (currently only exposed on `build_versioned_artifacts(...)`).
- Index `sample` detail lookup in `backend/app/main.py` by `(BioSample_ID, assembly_ID)` rather than assuming positional `iloc[row_idx]` parity across `predictions.parquet`, `shap_values.parquet`, and `tetracycline_feature_matrix.parquet`.
- Move Phase 3 feature prevalence cutoff (`>= 10`) strictly inside the `train` split in any future multi-antibiotic pipeline iteration.
