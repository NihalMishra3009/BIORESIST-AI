# MVP Acceptance Checklist

Verification evaluated strictly under Section 16 Acceptance Rules against direct command outputs, file hashes, code inspections, and independent recalculations.

| # | Requirement | Status | Direct Verification Basis |
|---|---|---|---|
| 1 | Official EMBL-EBI AMR Portal `2026-07` provenance & checksums verified | **PASS** | `data/raw/source_manifest.json`, `md5sums`, independent MD5 + SHA-256 hash match across all 5 files (`1,714,486` / `1,370,205` / `109,338` rows). |
| 2 | *E. coli* tetracycline cohort & phenotype-genotype join justified and reconciled | **PASS** | Recalculated `15,702 / 15,941` (`98.5007%`), verified `merged` selection bias (`0` ciprofloxacin/ceftriaxone rows), reconciled `10,161` -> `10,092` binary + `66` `I` (`35` dups, `2` conflicts, `1` censored MIC). |
| 3 | Genomic feature matrix (`138` features) leakage-audited & baseline verified | **PASS** | Zero NaNs/constants/duplicates/target columns; `rule_pred_functional` (`3,796` pos) reproduced independently from raw `genotype.parquet`. (Minor note: 3 `X`-only features have 0 train prevalence). |
| 4 | Lineage-aware splits verified as genuinely cluster/isolate-disjoint | **PASS** | Independently verified 0 overlap of `pds_cluster`, `BioSample_ID`, and `assembly_ID` across `train` (`2,547`), `val_calibration` (`847`), `test_lineage_disjoint` (`845`), `unknown_lineage_audit` (`5,853`). |
| 5 | Model metrics, confusion matrices, and 1,000-resample cluster CIs recalculated | **PASS** | Exact 4-decimal match to `metrics.json` (`0.9736` / `0.9803` / `0.9821` Bal Acc) + RF CI `[0.9715, 0.9908]` + saved `.joblib` inference match (`<= 2.22e-16`). |
| 6 | Calibration, thresholds, OOD rules, and Fisher tests verified leakage-free | **PASS** | Platt (`0.44`) & Isotonic (`0.50`) & L1 OOD (`>=8`, `<3` rare tet) reproduced strictly from `val_calibration` (`max diff = 0.0`); all Fisher exact p-values verified (`RF any p=0.000277`). |
| 7 | SHAP implementation validated mathematically and against reference `shap` | **PASS** | `compute_rf_tree_shap` matches `shap.TreeExplainer` (`6.11e-16`) & Lundberg Alg 2 (`3.19e-16`); `compute_linear_shap` matches full-background `shap.LinearExplainer` (`0.0`); pre-calibration spaces documented. |
| 8 | Artifacts and FastAPI read-only endpoints verified (including error cases) | **PASS** | SHA-256 hashes verified (`True`); CWD root & `backend/` verified; 405 mutating rejection, 404 unknown sample, `tet(A)` literal search (`2,261`), corrupt-artifact fallback verified; `pytest` 13/13 passed. |
| 9 | Frontend 7 modules work end-to-end with real API & documentation matches | **PARTIAL** | Vitest `2/2` (`App.test.tsx`), `tsc -b && vite build`, live Vite proxy (`5173`), and 7-module doc/DOI sync passed; live headless Chrome WebGL check blocked by host `DevToolsActivePort` setting (`NOT VERIFIED` in browser UI). |
| 10 | Clean isolated reproducibility run documented | **PASS** *(isolated local raw)* | Phases 1–6 re-run in isolated `tempfile.TemporaryDirectory` (`0` exit codes, `0.0` diff on LR/SHAP, `1.12e-14` on RF); remote FTP/NCBI re-download omitted (verified via local checksums). |

**Final MVP Acceptance Decision:** **MVP CONDITIONALLY VERIFIED** — Scientifically valid and technically verified for demonstration once live browser WebGL rendering is visually confirmed locally at `http://localhost:5173`.
