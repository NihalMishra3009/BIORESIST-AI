# Final Verification Execution Log

Chronological log of all independent audit commands, observations, and post-fix verification checks executed on `C:\Users\nihal\OneDrive\Desktop\BIORESIST-AI`.

## 1. Phase 1–2 Data Provenance & QC Verification
- **Command:** `.\.venv\Scripts\python.exe` MD5/SHA-256/Parquet inspection on `data/raw/*`
  - **Result:** All 5 files matched `data/raw/source_manifest.json` & `md5sums`. Row counts: `phenotype.parquet = 1,714,486`, `genotype.parquet = 1,370,205`, `phenotype_genotype_merged.parquet = 109,338`. *E. coli* matched pairs: `15,702 / 15,941` (`98.5007%`).
- **Command:** `.\.venv\Scripts\python.exe` Phase 2 reconciliation script on raw `phenotype.parquet`, `tetracycline_full_audited.parquet`, `tetracycline_clean_cohort.parquet`, `exclusion_log.csv`
  - **Result:** Raw `E. coli + ARO_0000051` rows = `10,844`; missing assembly = `581` units; missing genotype = `61` units; matched units = `10,161`; duplicate units = `37` (`2` AST conflicts excluded, `35` deduplicated); retained Intermediate = `66`; ambiguous censored MIC = `1`; binary clean = `10,092` (`3,863 R`, `6,229 S`); fallback labels = `280` (`EUCAST=188`, `CLSI=68`, `NaN=24`, all `dq_missing_clsi_reinterpretation=True`).
- **Command:** `.\.venv\Scripts\python.exe` check on `data/external/ncbi_datasets/assembly_quality.parquet`
  - **Result:** `10,162` rows (`10,161` matched tetracycline units + `GCA_002284675.1`), explaining `10,162` vs `10,161`.

## 2. Phase 3–5 Feature, Split & Model Metric Verification
- **Command:** `.\.venv\Scripts\python.exe` feature/baseline & overlap & metric audit script
  - **Result:**
    - Features = `138` (`131` binary `amr__*` + `7` `tet_meta__*`), `0` NaNs, `0` constant cols, `0` duplicate cols, `rule_pred_functional` exact match (`3,796` positives).
    - Split counts verified: `train = 2,547` (`1,282` clusters), `val_calibration = 847` (`412`), `test_lineage_disjoint = 845` (`428`), `unknown_lineage_audit = 5,853`. All pairwise cluster/BioSample/assembly overlaps = `0`. Noted `3` `amr__*` features with `0` count in `train`.
    - Recalculated `test_lineage_disjoint` metrics matched `metrics.json` to 4 decimal places (`0.0000` diff); saved `models/*.joblib` matched `p_raw_lr` (`0.0`) and `p_raw_rf` (`2.22e-16`).

## 3. Phase 6–7 Calibration, Fisher Tests & SHAP Reference Parity
- **Command:** `.\.venv\Scripts\python.exe` cluster bootstrap CI, calibrator refit, OOD percentile & Fisher exact audit script
  - **Result:** RF Bal Acc cluster CI95 `[0.9715, 0.9908]` matched; Platt/Isotonic refits matched `p_cal_*` (`0.0` diff); Val L1 p99 = `8`; Fisher exact tests verified (`RF any p=0.000277`, noting `RF Prob Uncertain = 0/0, p=1.0`; `LR any p=0.000000`).
- **Command:** `.\.venv\Scripts\python.exe` Lundberg Algorithm 2 (`EXTEND`/`UNWIND`) & official `shap==0.51.0` parity script + artifact SHA-256 verification
  - **Result:**
    - `shap==0.51.0`, `shap._cext`, `numba==0.68.1`, `llvmlite==0.50.0` imported cleanly; `_duckdb` blocked by Windows Application Control.
    - Custom `compute_rf_tree_shap` vs Lundberg Alg 2 (`5` isolates × `400` trees): `max_abs_diff <= 3.19e-16`.
    - Custom `compute_rf_tree_shap` vs `shap.TreeExplainer` (`25` test isolates): base diff `1.665e-16`, `max_abs_diff = 6.106e-16`.
    - Custom `compute_linear_shap` vs `shap.LinearExplainer(clf, shap.maskers.Independent(X_tr_s, max_samples=2547))` (`25` test isolates): base diff `0.0`, `max_abs_diff = 0.0`.
    - All 4 artifact SHA-256 hashes in `run_metadata.json` verified `True`; full `10,092`-row additivity errors verified (`LR: 6.661e-16`, `RF: 2.554e-15`).

## 4. Phase 8–10 API, Frontend QA & Literature Citation Verification
- **Command:** `.\.venv\Scripts\python.exe` FastAPI CWD (`root` vs `backend/`), search, missing/corrupt/empty artifact check
  - **Result:** Discovered `?search=tet(A)` returned `0` matches and `?search=[` raised `ArrowInvalid`; discovered corrupt JSON caused uncaught `JSONDecodeError`. Both fixed cleanly in `backend/app/main.py` and `backend/app/artifact_loader.py`.
- **Web Search DOI Verification (`search_web`):**
  - Verified genuine DOIs: `10.1093/nar/gkag780` (Dickens et al., CABBAGE), `10.1038/s41598-021-91456-0` (Feldgarden et al., AMRFinderPlus), `10.1093/nar/gkac920` (Alcock et al., CARD 2023), `10.1093/jac/dkaa345` (Bortolaia et al., ResFinder 4.0), `10.1371/journal.pcbi.1006258` (Moradigaravand et al., last author **Leopold Parts**, fixing typo `Covey L.`), `10.1371/journal.pcbi.1007349` (Hicks et al.), `10.1128/JCM.01260-18` (Nguyen et al., 2019), `10.1038/s42256-019-0138-9` (Lundberg et al., 2020), `10.1145/1102351.1102430` (Niculescu-Mizil & Caruana, 2005).

## 5. Phase 11 Clean Isolated Reproducibility & Post-Fix Regression Runs
- **Command:** Isolated Phases 1–6 execution in `tempfile.TemporaryDirectory` (`task-730`)
  - **Result:** Exit code `0` on all 6 phases; `metrics.json`, `calibration.json`, `predictions.parquet` (`max diff LR = 0.0`, `RF = 1.12e-14`), and `shap_values.parquet` (`max diff = 0.0`) matched frozen experiment `ecoli_tet_aro0000051_20261207`.
- **Post-Fix Regression Commands (Executed After All Fixes):**
  - `.\.venv\Scripts\python.exe -m pytest -v` → **13 passed in 2.92s** (`exit 0`).
  - `cd frontend; npm test` → **1 test file, 2 passed** (`1.09s`, `exit 0`).
  - `cd frontend; npm run build` (`tsc -b && vite build`) → **exit 0** (`3.37s`).
  - Live `httpx` check on `http://127.0.0.1:8000/api/runs/latest/predictions?search=tet(A)&limit=2` → `200`, `total_matching = 2261`; `?search=[` → `200`, `total_matching = 0`.
