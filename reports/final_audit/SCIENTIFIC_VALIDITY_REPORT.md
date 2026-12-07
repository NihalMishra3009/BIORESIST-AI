# Scientific Validity Report

**Audited Pipeline:** `src/bioresist/` (`phase1_feasibility.py`, `phase2_qc.py`, `phase3_features.py`, `phase4_modelling.py`, `phase5_audits.py`, `shap_exact.py`, `phase6_artifacts.py`)  
**Audited Run:** `ecoli_tet_aro0000051_20261207`

---

## 1. Lineage Independence & Split Integrity

| Split | Isolates | Unique `PDS_acc` Clusters | Resistant (`1`) | Susceptible (`0`) | Resistant Rate |
|---|---:|---:|---:|---:|---:|
| `train` | 2,547 | 1,282 | 1,075 | 1,472 | 42.21% |
| `val_calibration` | 847 | 412 | 358 | 489 | 42.27% |
| `test_lineage_disjoint` | 845 | 428 | 357 | 488 | 42.25% |
| `unknown_lineage_audit` | 5,853 | 0 (`NaN`) | 2,073 | 3,780 | 35.42% |

- **Cluster, BioSample, and Assembly Overlap:** Independently recomputed pairwise intersections across all four partitions (`train`, `val_calibration`, `test_lineage_disjoint`, `unknown_lineage_audit`): **0 shared `pds_cluster`s**, **0 shared `BioSample_ID`s**, and **0 shared `assembly_ID`s**.
- **Lineage Isolation Validity:** Primary evaluation (`test_lineage_disjoint`, `n = 845`) is genuinely `PDS_acc` cluster-disjoint from `train` and `val_calibration`. Unclustered isolates (`n = 5,853`, 58.0% of the cohort) are isolated into `unknown_lineage_audit` and never mixed into the lineage-disjoint benchmark.
- **Limitation:** Clusters rely on NCBI Pathogen Detection single-linkage SNP clustering (`PDG000000004.6503`), leaving 58.0% of ENA/singleton assemblies unclustered; therefore generalizability across unclustered background lineages is tracked separately (`unknown_lineage_audit` Bal Acc: Rule `0.9710`, LR `0.9751`, RF `0.9770`).

---

## 2. Leakage Audit

- **Target / Phenotype Leakage:** Checked all 138 columns in `data/processed/tetracycline_feature_matrix.parquet`: `131` binary `amr__*` columns (`{0, 1}`) and `7` `tet_meta__*` genomic summary columns; zero phenotype, MIC, AST standard, collection year, geography, database, `pds_cluster`, or `dq_*` columns exist in `X`.
- **Train-Only Hyperparameter Selection & Fitting:** `phase4_modelling.py` subsets strictly to `train` (`n = 2,547`) for `StratifiedGroupKFold(5)` tuning (`LR C=0.05`, `RF max_depth=8, min_samples_leaf=1, n_estimators=400`).
- **Validation-Only Calibration & Threshold Freezing:** `phase5_audits.py` selects calibration methods (`platt_sigmoid` for LR, `isotonic` for RF), decision cutoffs (`tau_lr = 0.44`, `tau_rf = 0.50`), uncertainty intervals (`[0.34, 0.54]` LR, `[0.40, 0.60]` RF), and OOD L1 threshold (`99th` percentile of `val_calibration` L1 distance to `train` = `8`) exclusively using `train` and `val_calibration`, before touching `test_lineage_disjoint`.
- **Minor Pre-Split Feature Vocabulary Observation (`LOW`):** `phase3_features.py` applies `sym_iso_counts >= 10` across all `10,092` cohort assemblies prior to Phase 4 splitting. While strictly `X`-only (zero `y` leakage), 3 retained columns (`amr__blaTEM-30`, `amr__qnrB19`, `amr__tet(E)`) have zero occurrences inside `train` (`tet(E)` would still be included because all `TETRACYCLINE`-class symbols are explicitly retained).

---

## 3. Baseline Circularity & Biological Interpretation

- **Shared Upstream Annotations:** Both ML models and `rule_pred_functional` use AMRFinderPlus annotations from `data/raw/genotype.parquet`. Model comparison measures incremental predictive value over deterministic marker rules—not independent biological validation.
- **Co-Selected Plasmid Markers:** Feature attribution (`global_shap_top20` and `controlled_feature_sensitivity`) highlights MDR co-selection signals (`floR`, `aph(3'')-Ib`, `aph(6)-Id`, `blaTEM-1`). All modules and reports accurately state that SHAP reflects model statistical attribution rather than biological causation.

---

## 4. Calibration & Audit Flag Independence Assessment

- **Separation of Comparisons & Flags:** Model vs AST (`comp_*_vs_ast`), Marker vs AST (`comp_marker_vs_ast`), and Model vs Marker (`comp_*_vs_marker`) are stored and surfaced distinctly. The three review mechanisms (`flag_prob_uncertain_*`, `flag_ood_genomic`, `flag_data_quality`) are stored and evaluated independently.
- **Flag Utility on `test_lineage_disjoint` (`n = 845`):**
  - **Random Forest (`16/845` total errors):**
    - `Probability Uncertainty`: **`0/0` flagged (`0.00%`)**, `16/845` (`1.89%`) unflagged, Fisher `p = 1.0000`. **Does NOT contribute independent signal for RF** because Isotonic step calibration yields probabilities outside `[0.40, 0.60]`.
    - `Genomic OOD`: `2/9` (`22.22%`) flagged vs. `14/836` (`1.67%`) unflagged, Fisher `p = 0.0112`. Adds genuine error enrichment (notably catching rare `tet(M)` susceptible false-positives `SAMN10221620` & `SAMN10751934`).
    - `Data Quality`: `6/100` (`6.00%`) flagged vs. `10/745` (`1.34%`) unflagged, Fisher `p = 0.0070`. Independently enriches errors.
    - `Any Review Flag`: `8/107` (`7.48%`) vs. `8/738` (`1.08%`), Fisher `p = 0.000277`.
  - **Logistic Regression (`17/845` total errors):**
    - `Probability Uncertainty`: `4/6` (`66.67%`) vs. `13/839` (`1.55%`), Fisher `p = 0.000002`.
    - `Genomic OOD`: `3/9` (`33.33%`) vs. `14/836` (`1.67%`), Fisher `p = 0.000529`.
    - `Data Quality`: `7/100` (`7.00%`) vs. `10/745` (`1.34%`), Fisher `p = 0.001890`.
    - `Any Review Flag`: `13/112` (`11.61%`) vs. `4/733` (`0.55%`), Fisher `p = 0.000000` (`< 1e-6`).
- **Flag Overlap on Test:** For RF (`test_lineage_disjoint`), `ood=9`, `dq=100`, `ood & dq=2`, `uncertain=0`, `any=107` — confirming Genomic OOD and Data Quality capture almost entirely distinct isolate subsets.
