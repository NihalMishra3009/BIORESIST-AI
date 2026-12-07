# Phase 5 — Calibration, Evidence Audit & Reliability Audit Report

**Generated (UTC):** 2026-12-07T18:42:14.239629+00:00  
**Calibration & Threshold Freeze Set:** `val_calibration` (`n = 847`, `412` clusters)  
**Held-Out Lineage-Disjoint Test Set:** `test_lineage_disjoint` (`n = 845`, `428` unseen clusters)  
**Unknown-Lineage Sensitivity Audit:** `unknown_lineage_audit` (`n = 5,853`)

---

## 1. Calibration & Frozen Thresholds (Validation Only)

- **Logistic Regression:** selected `platt_sigmoid`, frozen threshold `tau = 0.44`, uncertainty band `[0.34, 0.54]`
- **Random Forest:** selected `isotonic`, frozen threshold `tau = 0.5`, uncertainty band `[0.4, 0.6]`
- **OOD Genomic Distance Threshold:** L1 >= `8` differing AMR genes from Train or `< 3` Train isolates for detected tetracycline marker.
- **Exact SHAP Additivity Verification:** LR max error = `6.66e-16`; RF max error = `2.55e-15`.

---

## 2. Held-Out Lineage-Disjoint Test Performance (`test_lineage_disjoint`, 95% Cluster Bootstrap CIs)

| Model | Bal Acc (95% CI) | Sens | Spec | MCC | PR-AUC | VME Rate | ME Rate | Brier | ECE |
|---|---|---|---|---|---|---|---|---|---|
| Rule Baseline | 0.9736 [0.9592, 0.9847] | 0.9636 | 0.9836 | 0.949 | — | 0.0364 | 0.0164 | — | — |
| Logistic Regression | 0.9803 [0.9693, 0.9895] | 0.9832 | 0.9775 | 0.9589 | 0.9854 | 0.0168 | 0.0225 | 0.0178 | 0.0186 |
| Random Forest | 0.9821 [0.9715, 0.9908] | 0.9888 | 0.9754 | 0.9615 | 0.9761 | 0.0112 | 0.0246 | 0.0175 | 0.0145 |

---

## 3. Three Separate Comparisons on `test_lineage_disjoint`

- **Comparison A (Model vs Laboratory AST):**
  - LR: TP=351, TN=477, VME(FN)=6, ME(FP)=11
  - RF: TP=353, TN=476, VME(FN)=4, ME(FP)=12
- **Comparison B (Marker Evidence vs Laboratory AST):** `{'concordant_no_marker_S': 478, 'concordant_marker_R': 344, 'no_marker_pheno_R': 13, 'marker_detected_pheno_S': 10}`
- **Comparison C (Model vs Marker Evidence):**
  - LR vs Marker: `{'agree_S': 482, 'agree_R': 351, 'model_R_marker_absent': 11, 'model_S_marker_present': 1}`
  - RF vs Marker: `{'agree_S': 480, 'agree_R': 352, 'model_R_marker_absent': 13}`

---

## 4. Audit Validation — Error Rates in Flagged vs. Unflagged Cases (Random Forest)

### `test_lineage_disjoint` (`n = 845`)
| Review Reason | Flagged Errors / N (Rate) | Unflagged Errors / N (Rate) | One-sided Fisher p |
|---|---:|---:|---:|
| Probability Uncertainty | 0/0 (0.0%) | 16/845 (1.9%) | 1.0 |
| Genomic OOD | 2/9 (22.2%) | 14/836 (1.7%) | 0.011208 |
| Data Quality | 6/100 (6.0%) | 10/745 (1.3%) | 0.007048 |
| **Any Review Flag** | **8/107 (7.5%)** | **8/738 (1.1%)** | **0.000277** |

### `unknown_lineage_audit` (`n = 5,853`)
| Review Reason | Flagged Errors / N (Rate) | Unflagged Errors / N (Rate) | One-sided Fisher p |
|---|---:|---:|---:|
| Probability Uncertainty | 1/1 (100.0%) | 124/5852 (2.1%) | 0.021357 |
| Genomic OOD | 7/99 (7.1%) | 118/5754 (2.1%) | 0.005016 |
| Data Quality | 25/565 (4.4%) | 100/5288 (1.9%) | 0.000297 |
| **Any Review Flag** | **33/635 (5.2%)** | **92/5218 (1.8%)** | **1e-06** |

---

## 5. Phase 5 Acceptance Gate Verification

- [x] Calibration and decision/uncertainty thresholds derived exclusively on `val_calibration` (zero test-set tuning).
- [x] Three comparisons (Model vs AST, Marker vs AST, Model vs Marker) kept strictly separate.
- [x] Three review reasons (Probability Uncertainty, Genomic OOD, Data Quality) kept strictly independent.
- [x] Cluster-aware 95% bootstrap confidence intervals and reliability diagrams computed.
- [x] Audit flags empirically validated against actual error rates.

**Phase 5 Gate Result:** **PASSED** — Ready for Phase 6 (Versioned artifact generation).
