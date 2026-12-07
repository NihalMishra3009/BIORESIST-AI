# Phase 4 — Lineage-Aware Splitting & Model Training Report

**Generated (UTC):** 2026-12-07T18:35:14.051932+00:00  
**Random Seed:** `42`  
**Grouping Source:** NCBI Pathogen Detection SNP clusters (`PDS_acc`)

---

## 1. Lineage-Aware Split Architecture & Integrity

Clustered isolates (`n = 4,239`, `2,122` unique `PDS_acc` clusters) were partitioned via 5-fold `StratifiedGroupKFold` grouped strictly by `pds_cluster`. Unclustered isolates (`n = 5,853`) are isolated into `unknown_lineage_audit` and never mixed into the lineage-disjoint test partition.

| Split | Isolates | Resistant (1) | Susceptible (0) | Resistant Rate | Unique PDS Clusters |
|---|---:|---:|---:|---:|---:|
| `train` | 2,547 | 1,075 | 1,472 | 42.2% | 1,282 |
| `val_calibration` | 847 | 358 | 489 | 42.3% | 412 |
| `test_lineage_disjoint` | 845 | 357 | 488 | 42.2% | 428 |
| `unknown_lineage_audit` | 5,853 | 2,073 | 3,780 | 35.4% | 0 |

- **Cluster overlap across `train`, `val_calibration`, `test_lineage_disjoint`:** **0**
- **BioSample overlap across `train`, `val_calibration`, `test_lineage_disjoint`:** **0**

---

## 2. Hyperparameter Selection (Train 5-Fold `StratifiedGroupKFold` Only)

- **Logistic Regression (`lbfgs`, standardized features):** Selected `C = 0.05`
- **Random Forest (`n_estimators = 400`):** Selected `max_depth = 8`, `min_samples_leaf = 1`

---

## 3. Validation-Split Model Comparison (Pre-Calibration, Threshold = 0.50)

Test partition (`test_lineage_disjoint`) remains reserved for final Phase 5 evaluation after validation-based calibration and threshold freezing. On `val_calibration` (`n = 847`):

| Model | Balanced Acc | Sensitivity | Specificity | MCC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Rule Baseline (`rule_pred_functional`) | 0.9736 | 0.9553 | 0.9918 | 0.9518 | — | — |
| Logistic Regression (raw) | 0.9795 | 0.9693 | 0.9898 | 0.9613 | 0.9821 | 0.0183 |
| Random Forest (raw) | 0.9736 | 0.9553 | 0.9918 | 0.9518 | 0.9854 | 0.0188 |

---

## 4. Phase 4 Acceptance Gate Verification

- [x] Lineage-disjoint splits verified with zero `pds_cluster` and zero `BioSample_ID` overlap.
- [x] Class distributions and cluster counts documented across all partitions.
- [x] Models fitted and tuned strictly on `train` without accessing `val_calibration` or `test_lineage_disjoint`.
- [x] Unclustered isolates explicitly separated into `unknown_lineage_audit`.

**Phase 4 Gate Result:** **PASSED** — Ready for Phase 5 (Calibration, Evidence Audit, and Reliability Audit).
