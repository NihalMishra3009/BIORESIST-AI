# SHAP Implementation Audit

**Module Audited:** `src/bioresist/shap_exact.py`  
**Saved Artifact:** `artifacts/runs/ecoli_tet_aro0000051_20261207/shap_values.parquet` (`10,092` rows × `282` columns: `4` keys + `2` base values + `138` LR + `138` RF)

---

## 1. Environment Check & Reference Library Parity

During original development, prior logs noted Windows Application Control blocked SHAP binary extensions. During this independent audit inside `.venv`:
- `duckdb==2.0.1` (`_duckdb.pyd`) remains **blocked** (`ImportError: DLL load failed while importing _duckdb: An Application Control policy has blocked this file.`).
- However, `shap==0.51.0`, `shap._cext`, `numba==0.68.1`, and `llvmlite==0.50.0` imported cleanly and executed directly without bypassing any control, enabling **direct reference parity verification** on representative `test_lineage_disjoint` isolates (`n = 25`).

---

## 2. LinearSHAP Verification (`compute_linear_shap`)

- **Mathematical Derivation:** For `StandardScaler -> LogisticRegression`, standardized features $z = \text{scaler}(x)$ satisfy linear log-odds $\eta(x) = b + \sum_j w_j z_j$. Under an interventional independent-feature background expectation over `X_train` ($\mu_z = E_{\text{train}}[z]$):
  $$\phi_0 = b + w^\top \mu_z, \qquad \phi_j(x) = w_j (z_j - \mu_{z,j})$$
- **Direct Reference Comparison (`n = 25` `test_lineage_disjoint` isolates):**
  - Default `shap.LinearExplainer(clf, scaler.transform(X_train))` subsamples to `max_samples=100` (`base diff = 0.2771`, `max diff = 0.0770`).
  - Passing the exact `2,547`-row `X_train` background via `shap.maskers.Independent(X_tr_s, max_samples=len(X_tr_s))` yields:
    - **Base value difference:** **`0.0`**
    - **SHAP values `max_abs_diff`:** **`0.0`**
- **Additivity Across All `10,092` Rows:** $\max_i |\sigma(\phi_0 + \sum_j \phi_{ij}) - p_{\text{raw, LR}}(x_i)| = 6.661 \times 10^{-16}$.
- **Assumptions & Limitations:**
  1. **Output Space:** Explains **uncalibrated log-odds** (`logit(p_raw_lr)`), NOT Platt-calibrated probabilities (`p_cal_lr`).
  2. **Independence Assumption:** Interventional LinearSHAP ignores feature correlations (notably MDR plasmid co-carriage among `tet(A)`, `floR`, `aph(3'')-Ib`, etc.); 13 feature pairs have $|r| \ge 0.85$.

---

## 3. Random Forest TreeSHAP Verification (`compute_rf_tree_shap`)

- **Algorithm Audit:** `_collect_leaf_paths` computes exact per-feature path branch fractions `pz = prod(w_child / w_node)` across all splits on a path and exact compound indicator `po` across all threshold constraints on repeated features (`po_mat[:, j] &= col <= th` or `> th`), followed by polynomial Shapley convolution/division (`_leaf_phi_for_pattern`) and exact tree averaging across all `400` trees (`19,811` leaves, including `1,677` leaves with repeated features along paths, `max_depth = 8`).
- **Independent Verification #1 — Custom Lundberg Algorithm 2 (`EXTEND`/`UNWIND`, first 5 test isolates × 400 trees):**
  - `max_abs_diff`: **`1.596e-16` to `3.192e-16`** (`rmse <= 3.76e-17`) even on repeated features (`tet_meta__n_tet_hits`, `tet_meta__max_tet_coverage`).
- **Independent Verification #2 — Official `shap.TreeExplainer(rf, feature_perturbation="tree_path_dependent")` (`n = 25` `test_lineage_disjoint` isolates):**
  - **Base value difference:** **`1.665e-16`**
  - **SHAP values `max_abs_diff`:** **`6.106e-16`**
- **Additivity Across All `10,092` Rows:** $\max_i |(\phi_0 + \sum_j \phi_{ij}) - p_{\text{raw, RF}}(x_i)| = 2.554 \times 10^{-15}$.
- **Output Space Limitation:** Explains **uncalibrated mean class-1 tree leaf probability** (`p_raw_rf`), NOT isotonic-calibrated `p_cal_rf` probabilities.

---

## 4. Saved Artifact Alignment Verification

- Row keys `(BioSample_ID, assembly_ID, antibiotic_ontology, split)` in `shap_values.parquet` match `predictions.parquet` and `tetracycline_feature_matrix.parquet` **1:1 (`True`)**.
- All `138` feature names (`shap_lr__*`, `shap_rf__*`) align identically with `feature_dictionary.json`.
- Recomputed `compute_linear_shap` and `compute_rf_tree_shap` on the 25-isolate subset match `shap_values.parquet` with **`max_abs_diff = 0.0`**.
