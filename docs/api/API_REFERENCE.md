# BioResist-AI — Read-Only REST API Reference

Base URL (local): `http://127.0.0.1:8000`  
OpenAPI interactive docs: `/docs` · Schema: `/openapi.json`  
TypeScript types generator: `backend/scripts/generate_ts_types.py` -> `frontend/src/types/api.generated.ts`

All endpoints are strictly **read-only `GET`** routes. Mutating methods (`POST`, `PUT`, `DELETE`) return HTTP `405 Method Not Allowed`.

---

## Health & Readiness

- **`GET /api/health`**
  - Returns liveness, `read_only: true`, `artifacts_ready`, `data_status` (`"Experimental results"` or `"Awaiting experiment output"`), `active_run_id`, and the non-clinical disclaimer. Always returns `200 OK` when the HTTP process is alive.
- **`GET /api/ready`**
  - Performs diagnostic checks (`artifacts_dir_exists`, `latest_pointer_exists`, `latest_pointer_valid_json`, `run_dir_exists`, `required_files_present`, `artifacts_readable`, `feature_matrix_present`).
  - Returns **`200 OK`** (`status: "ready"`) when validated artifacts load cleanly, or **`503 Service Unavailable`** (`status: "not_ready"`) with granular boolean `checks` and `detail`.

---

## Experiment Artifacts (`/api/runs/latest/*`)

- **`GET /api/runs/latest/metadata`** — Full provenance (`run_metadata.json`), random seed, hyperparameters, dataset hashes, and artifact SHA-256 digests.
- **`GET /api/runs/latest/metrics`** — Cohort counts, `metrics_by_split` (`val_calibration`, `test_lineage_disjoint`, `unknown_lineage_audit`), `audit_validation` Fisher tests, `global_shap_top20`, and `resistance_patterns_ecoli`.
- **`GET /api/runs/latest/calibration`** — Validation-selected calibration methods (`platt_sigmoid`, `isotonic`), frozen decision/uncertainty/OOD thresholds, and 10-bin reliability diagrams per split.
- **`GET /api/runs/latest/sensitivity`** — Top SHAP global importance alongside controlled `0 -> 1` single-gene perturbation shifts across 300 cohort profiles (explicitly marked as non-causal).
- **`GET /api/runs/latest/patterns`** — Stratified counts and resistance rates (`by_region`, `by_year`, `by_marker_profile`, `by_typing_method`) plus `multi_species_status: "Future (disabled in E. coli prototype)"`.
- **`GET /api/runs/latest/predictions`**
  - Query params:
    - `split`: `test_lineage_disjoint` | `val_calibration` | `train` | `unknown_lineage_audit` | `all`
    - `review_reason`: `any` | `prob_uncertain` | `ood_genomic` | `data_quality` | `unknown_lineage`
    - `comp_rf_vs_ast`: `concordant_R` | `concordant_S` | `very_major_error` | `major_error`
    - `comp_marker_vs_ast`: e.g., `marker_detected_pheno_S`, `no_marker_pheno_R`
    - `search`: case-insensitive **literal substring** match (`regex=False`) across `BioSample_ID`, `assembly_ID`, `pds_cluster`, and `tet_markers_detected` (supports `tet(A)` safely)
    - `limit` (`1..200`, default `50`), `offset` (`>=0`)

---

## Sample-Level Evidence (`/api/runs/latest/samples/{biosample_id}`)

- **`GET /api/runs/latest/samples/{biosample_id}?assembly_id=...`**
  - Returns laboratory AST reference, NCBI provenance & assembly quality, detected tetracycline markers, Rule/LR/RF predictions, separated Three Comparisons (`model_*_vs_ast`, `marker_vs_ast`, `model_*_vs_marker`), Three Review Reasons, precomputed exact LR (log-odds) and RF (probability) SHAP drivers, and disclaimers.
  - Returns **`404`** if `biosample_id` is absent, or **`503`** if artifacts are unavailable.
