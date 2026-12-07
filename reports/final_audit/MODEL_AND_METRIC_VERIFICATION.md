# Model, Calibration & Metric Verification Report

**Evaluated Run:** `ecoli_tet_aro0000051_20261207`  
**Saved Models Verified:** `models/logistic_regression.joblib`, `models/random_forest.joblib`  
**Positive Class Definition:** `binary_target = 1` (`harmonized_label == 'resistant'`)

---

## 1. Saved Model Parity & Hyperparameters

- **Logistic Regression (`Pipeline(StandardScaler, LogisticRegression)`):** `C = 0.05`, `lbfgs`, L2 regularization (selected via 5-fold `StratifiedGroupKFold` CV strictly on `train`, `n = 2,547`). Direct inference on `X_all` matches `p_raw_lr` in `predictions.parquet` with **`max_abs_diff = 0.0`**.
- **Random Forest (`RandomForestClassifier`):** `n_estimators = 400`, `max_depth = 8`, `min_samples_leaf = 1`, `random_state = 42` (hyperparameters selected via 300-tree 5-fold `StratifiedGroupKFold` CV strictly on `train`). Direct inference on `X_all` matches `p_raw_rf` in `predictions.parquet` with **`max_abs_diff = 2.22e-16`**.

---

## 2. Independent Recalculation on Held-Out `test_lineage_disjoint` (`n = 845`, `428` clusters)

Every classification, error-rate, and calibration metric was recalculated independently from `predictions.parquet` and compared against `metrics.json`:

| Model | N | TP | FP | TN | FN | Bal Acc | Sens | Spec | MCC | VME | ME | PR-AUC | Brier | ECE | Discrepancy vs `metrics.json` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Rule Baseline | 845 | 344 | 8 | 480 | 13 | 0.9736 | 0.9636 | 0.9836 | 0.9490 | 0.0364 | 0.0164 | — | — | — | **0.0000** |
| Logistic Regression | 845 | 351 | 11 | 477 | 6 | 0.9803 | 0.9832 | 0.9775 | 0.9589 | 0.0168 | 0.0225 | 0.9854 | 0.0178 | 0.0186 | **0.0000** |
| Random Forest | 845 | 353 | 12 | 476 | 4 | 0.9821 | 0.9888 | 0.9754 | 0.9615 | 0.0112 | 0.0246 | 0.9761 | 0.0175 | 0.0145 | **0.0000** |

### Confidence Interval Verification
- **Method (`compute_metrics_with_ci`):** Resamples `428` unique `pds_cluster` groups with replacement across `1,000` iterations (`np.random.default_rng(42)`) strictly on held-out `test_lineage_disjoint` (for `val_calibration`, resamples `412` clusters; for `unknown_lineage_audit`, uses isolate-level bootstrap).
- Independent recalculation of RF Balanced Accuracy 95% CI on `test_lineage_disjoint`: **`[0.9715, 0.9908]`**, matching `metrics.json` identically.

---

## 3. Calibration & Threshold Freezing Verification

Verified by refitting calibrators exclusively on `val_calibration` (`n = 847`, `412` clusters):
- **Logistic Regression (`platt_sigmoid`):** Fitting `LogisticRegression(C=1e6)` on `logit(clip(p_raw_lr[val]))` reproduces `p_cal_lr` across all `10,092` rows with **`max_abs_diff = 0.0`**. Frozen decision threshold `tau = 0.44` (max validation MCC) and uncertainty band `[0.34, 0.54]` use `val_calibration` only.
- **Random Forest (`isotonic`):** Fitting `IsotonicRegression(y_min=1e-4, y_max=1-1e-4, out_of_bounds='clip')` on `p_raw_rf[val]` reproduces `p_cal_rf` across all `10,092` rows with **`max_abs_diff = 0.0`**. Frozen decision threshold `tau = 0.50` and uncertainty band `[0.40, 0.60]` use `val_calibration` only.
- **Genomic OOD Threshold:** Nearest-neighbor L1 distance from `val_calibration` binary AMR gene profiles to unique `train` profiles has `p50 = 0.0`, `p95 = 4.70`, `p99 = 8.0` -> `ceil(p99) = 8`, matching `calibration.json` (`ood_l1_distance_threshold = 8`, `rare_tet_marker_min_train_count = 3`).
- **ECE Binning:** Verified 10 uniform probability bins `[0.0, 0.1), ..., [0.9, 1.0]`, weighting `|mean_y - mean_p|` by `count / N`.

---

## 4. Audit Flag Statistical Verification (`test_lineage_disjoint`, `n = 845`)

Independent one-sided Fisher exact (`alternative='greater'`) verification from `predictions.parquet`:

| Model | Review Flag | Flagged Err/N (Rate) | Unflagged Err/N (Rate) | Fisher p | Matches `metrics.json` |
|---|---|---:|---:|---:|:---:|
| Random Forest | Probability Uncertainty | 0 / 0 (0.00%) | 16 / 845 (1.89%) | 1.000000 | Yes |
| Random Forest | Genomic OOD | 2 / 9 (22.22%) | 14 / 836 (1.67%) | 0.011208 | Yes |
| Random Forest | Data Quality | 6 / 100 (6.00%) | 10 / 745 (1.34%) | 0.007048 | Yes |
| Random Forest | **Any Review Flag** | **8 / 107 (7.48%)** | **8 / 738 (1.08%)** | **0.000277** | **Yes** |
| Logistic Regression | Probability Uncertainty | 4 / 6 (66.67%) | 13 / 839 (1.55%) | 0.000002 | Yes |
| Logistic Regression | Genomic OOD | 3 / 9 (33.33%) | 14 / 836 (1.67%) | 0.000529 | Yes |
| Logistic Regression | Data Quality | 7 / 100 (7.00%) | 10 / 745 (1.34%) | 0.001890 | Yes |
| Logistic Regression | **Any Review Flag** | **13 / 112 (11.61%)** | **4 / 733 (0.55%)** | **0.000000** | **Yes** |
