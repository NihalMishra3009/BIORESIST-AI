# BioResist-AI — Data & Artifact Architecture

This project uses a **file- and frozen-artifact-based architecture** (no SQL database). Offline phases transform verified EMBL-EBI and NCBI public releases into immutable experiment artifacts served read-only by FastAPI.

---

## 1. Directory Breakdown & Sizes

| Directory | Contents | Approx Size | Role |
|---|---|---:|---|
| `data/raw/` | EMBL-EBI AMR Portal `2026-07` (`phenotype.parquet`, `genotype.parquet`, `phenotype_genotype_merged.parquet`, `manifest.yaml`, `md5sums`, `source_manifest.json`) | ~42.0 MB | Immutable raw source snapshot (excluded from Git; verified via SHA-256/MD5 and re-downloadable via `scripts/download_data.py`). |
| `data/external/` | NCBI Pathogen Detection `PDG000000004.6503` SNP clusters (`cluster_list.tsv`) & NCBI Datasets v2 `assembly_quality.parquet` + `source_manifest.json` | ~22.8 MB | Lineage and assembly-QC cross-checks (large TSV/Parquet excluded from Git; manifests retained; re-downloadable via `scripts/`). |
| `data/processed/` | Intermediate Phase 2–5 Parquet tables (`tetracycline_feature_matrix.parquet`, `tetracycline_clean_cohort.parquet`, etc.) | ~7.8 MB | **Runtime dependency:** `tetracycline_feature_matrix.parquet` (309 KB) is read by FastAPI for isolate feature values; other intermediate parquets are offline-only. |
| `models/` | `logistic_regression.joblib` (5.7 KB), `random_forest.joblib` (3.3 MB) | ~3.3 MB | Trained Phase 4 scikit-learn models used by offline Phase 5–6 evaluation & SHAP verification. |
| `artifacts/` | `latest.json` + `runs/ecoli_tet_aro0000051_20261207/` (`predictions.parquet`, `shap_values.parquet`, `metrics.json`, `calibration.json`, `run_metadata.json`) | ~6.1 MB | **Deployment-critical:** Active frozen experiment artifacts served read-only by the FastAPI backend. |

---

## 2. Deployment Storage & Git Strategy

- **Tracked metadata & manifests:** Always commit `source_manifest.json`, `md5sums`, `manifest.yaml`, `configs/`, `artifacts/latest.json`, JSON metrics/metadata, and lightweight documentation.
- **Deployment-essential runtime files:** Production API containers require `artifacts/` (~6.1 MB) and `data/processed/tetracycline_feature_matrix.parquet` (309 KB), plus `models/*.joblib` (~3.3 MB) when bundling full reproducible ML verification artifacts.
- **Recommended storage for large raw/external datasets:** Keep `data/raw/*.parquet` and `data/external/*.tsv` out of standard Git history and regenerate from `scripts/download_data.py` + `scripts/download_ncbi_clusters.py` + `scripts/fetch_assembly_quality.py` (or use Git LFS / cloud object storage for team mirrors of `shap_values.parquet` and `random_forest.joblib`).
