# BioResist-AI — Experiment Log

All experimental runs, dataset releases, commands, random seeds, and observed results are recorded here. No fabricated or unverified numbers are permitted.

## Run 1 — `ecoli_tet_aro0000051_20261207` (Phase 4–6 Lineage-Aware Benchmark)

- **Date (UTC):** 2026-12-07
- **Primary Dataset:** EMBL-EBI AMR Portal release `2026-07` (`phenotype.parquet`, `genotype.parquet`)
- **Lineage Grouping:** NCBI Pathogen Detection `PDG000000004.6503` (`PDS_acc` SNP clusters)
- **Assembly QC Cross-Check:** NCBI Datasets API v2 (`10,162` assemblies)
- **Organism / Antibiotic:** *Escherichia coli* — `tetracycline` (`ARO_0000051`)
- **Cohort Size:** `10,092` binary R/S units (`3,863` R, `6,229` S); `66` CLSI `I` retained separately; `2` irreconcilable AST conflicts and `1` ambiguous censored MIC excluded.
- **Lineage-Aware Splits (`StratifiedGroupKFold` on `pds_cluster`, seed `42`):**
  - `train`: `2,547` isolates (`1,282` clusters)
  - `val_calibration`: `847` isolates (`412` clusters)
  - `test_lineage_disjoint`: `845` isolates (`428` unseen clusters)
  - `unknown_lineage_audit`: `5,853` unclustered isolates (isolated from lineage-disjoint test)
- **Model Configs (tuned on Train 5-fold `StratifiedGroupKFold` only):**
  - Logistic Regression: `C = 0.05`, `penalty = l2`, calibration = `platt_sigmoid`, frozen threshold = `0.44`, uncertainty = `[0.34, 0.54]`
  - Random Forest: `n_estimators = 400`, `max_depth = 8`, `min_samples_leaf = 1`, calibration = `isotonic`, frozen threshold = `0.50`, uncertainty = `[0.40, 0.60]`
- **Held-Out `test_lineage_disjoint` (`n = 845`, 95% 1,000-resample cluster bootstrap CIs):**
  - **Rule Baseline (`rule_pred_functional`):** Bal Acc `0.9736 [0.9592, 0.9847]`, Sens `0.9636`, Spec `0.9836`, MCC `0.9490`, VME `0.0364`, ME `0.0164`
  - **Logistic Regression:** Bal Acc `0.9803 [0.9693, 0.9895]`, Sens `0.9832`, Spec `0.9775`, MCC `0.9589`, PR-AUC `0.9854`, VME `0.0168`, ME `0.0225`, Brier `0.0178`, ECE `0.0186`
  - **Random Forest:** Bal Acc `0.9821 [0.9715, 0.9908]`, Sens `0.9888`, Spec `0.9754`, MCC `0.9615`, PR-AUC `0.9761`, VME `0.0112`, ME `0.0246`, Brier `0.0175`, ECE `0.0145`
- **Audit Validation (Random Forest on `test_lineage_disjoint`):**
  - Flagged (`Any Review Flag`, `n = 107`): `8/107` errors (`7.5%`) vs. Unflagged (`n = 738`): `8/738` errors (`1.1%`), Fisher one-sided $p = 0.000277$.
