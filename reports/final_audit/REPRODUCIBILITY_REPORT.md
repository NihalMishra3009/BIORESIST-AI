# Clean Reproducibility Report

**Test Type:** Isolated End-to-End Pipeline Reproduction (Phases 1–6)  
**Sandbox:** Ephemeral `tempfile.TemporaryDirectory` (`C:\Users\nihal\AppData\Local\Temp\bioresist_repro_*`) — **original `artifacts/`, `data/processed/`, `models/`, and `reports/phase*/` preserved untouched**.  
**Python Environment:** `.\.venv\Scripts\python.exe` (Python `3.11.9`, Windows `win32`)

---

## 1. Environment & Checksum Verification

- **Dependencies:** `requirements.txt` pinned (notably `pandas==3.0.6`, `pyarrow==26.0.1`, `scikit-learn==1.9.0`, `scipy==1.17.1`, `fastapi==0.165.2`, `shap==0.51.0`). Windows Application Control blocks `_duckdb.pyd`, which is unused by any pipeline or backend module.
- **Raw Data Checksums:** Verified locally against `data/raw/source_manifest.json` and `data/raw/md5sums` (100% size, MD5, and SHA-256 match for all 5 files).
- **Network Re-Download (`NOT RE-FETCHED`):** Remote FTP/API calls (`scripts/download_data.py`, `scripts/download_ncbi_clusters.py`, `scripts/fetch_assembly_quality.py`) were not re-executed to avoid unnecessary 42 MB+ network transfer and transient API variability; reproducibility was tested starting from the checksum-verified `data/raw/` and `data/external/` snapshots.

---

## 2. Exact Commands & Exit Codes

| Step | Command / Entrypoint | Exit Code | Runtime |
|---|---|---:|---:|
| Phase 1 | `python.exe -m bioresist.phase1_feasibility --raw-dir data/raw --ncbi-clusters ... --reports-dir <tmp>/reports/phase1 --config-path <tmp>/cohort_selection_config.yaml` | `0` | `15.26s` |
| Phase 2 | `python.exe -m bioresist.phase2_qc --config <tmp>/cohort_selection_config.yaml --raw-dir data/raw --ncbi-clusters ... --assembly-qc ... --processed-dir <tmp>/processed --reports-dir <tmp>/reports/phase2` | `0` | `22.36s` |
| Phase 3 | `python.exe -m bioresist.phase3_features --cohort <tmp>/processed/tetracycline_clean_cohort.parquet --genotype data/raw/genotype.parquet --processed-dir <tmp>/processed --reports-dir <tmp>/reports/phase3` | `0` | `3.39s` |
| Phase 4 | `python.exe -m bioresist.phase4_modelling --cohort ... --features ... --feature-dict ... --processed-dir <tmp>/processed --models-dir <tmp>/models --reports-dir <tmp>/reports/phase4` | `0` | `29.41s` |
| Phase 5 | `python.exe -m bioresist.phase5_audits --cohort ... --features ... --feature-dict ... --phase4-preds ... --models-dir <tmp>/models --processed-dir <tmp>/processed --reports-dir <tmp>/reports/phase5` | `0` | `126.64s` |
| Phase 6 | `bioresist.phase6_artifacts.build_versioned_artifacts(run_id="repro_ecoli_tet_audit", artifacts_root=<tmp>/artifacts, ...)` | `0` | `3.91s` |
| Backend Tests | `.\.venv\Scripts\python.exe -m pytest -v` | `0` | `2.92s` |
| Frontend QA | `cd frontend; npm test; npm run build` | `0` | `14.0s` |

*CLI Note (`ISSUE-05`):* `phase6_artifacts.py` `main()` CLI currently accepts only `--run-id` and `--artifacts-root`, hardcoding `data/processed/*` and `reports/phase*` paths; full path isolation uses its Python entrypoint `build_versioned_artifacts(...)` directly.

---

## 3. Reproduced Output Comparison vs. Frozen Run (`ecoli_tet_aro0000051_20261207`)

| Comparison Check | Observed Result |
|---|---|
| Phase 1 `candidate_antibiotic_summary.csv` byte-identical | **`True`** |
| `metrics.json` `cohort_counts` exact equality | **`True`** |
| `metrics.json` `intermediate_retained_count` (`66`) exact equality | **`True`** |
| `metrics.json` `metrics_by_split` (all splits, models, CIs) exact equality | **`True`** |
| `metrics.json` `audit_validation` (all Fisher p-values & counts) exact equality | **`True`** |
| `metrics.json` `global_shap_top20` & `controlled_feature_sensitivity` exact equality | **`True`** |
| `calibration.json` `frozen_thresholds` exact equality | **`True`** |
| `predictions.parquet` keys `(BioSample_ID, assembly_ID, split, binary_target)` exact equality | **`True`** |
| `predictions.parquet` `max_abs_diff(p_cal_lr)` | **`0.0`** |
| `predictions.parquet` `max_abs_diff(p_cal_rf)` | **`1.1213e-14`** |
| `predictions.parquet` `pred_lr` & `pred_rf` 100% classification equality | **`True`** |
| `shap_values.parquet` max abs diff across all `10,092 × 276` SHAP entries | **`0.0`** |
