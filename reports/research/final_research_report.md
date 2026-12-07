# BioResist-AI: An Evidence-Aware Framework for Auditing Genomic Predictions of Antibiotic Resistance in *Escherichia coli*

**Author Context:** Undergraduate Research Project — B.Tech Artificial Intelligence & Data Science  
**Competition:** University of Mumbai — Aavishkar 2026–27 (Category 3: Pure Sciences)  
**Experiment Run ID:** `ecoli_tet_aro0000051_20261207`

> **Intended Use Disclaimer:** Research and surveillance-support exploration only. Genomic prediction does not replace laboratory antimicrobial susceptibility testing (AST), and this prototype is not for clinical diagnosis or treatment.

---

## Abstract

Machine learning (ML) models trained on bacterial whole-genome sequencing annotations frequently achieve high accuracy in antimicrobial resistance (AMR) benchmarks, yet standard accuracy metrics obscure clonal lineage leakage, uncalibrated probabilities, data-quality heterogeneity, and discordance between detected AMR markers and laboratory phenotypes. We developed **BioResist-AI**, an end-to-end, reproducible auditing framework evaluated on an *Escherichia coli* proof-of-concept using EMBL-EBI AMR Portal release `2026-07` cross-referenced with NCBI Pathogen Detection (`PDG000000004.6503`) single-nucleotide polymorphism (SNP) clusters and NCBI Datasets v2 assembly quality metrics. A Phase 1 feasibility audit across 59 *E. coli* antibiotics selected **tetracycline (`ARO_0000051`)** based on 10,161 genotype-matched isolates, 100% CLSI/EUCAST binary concordance, 97.3% MIC metadata coverage, and 2,065+ independent SNP clusters. After quality control (`10,092` binary R/S units; `66` Intermediate units retained separately; `2` AST conflicts and `1` ambiguous censored MIC excluded), models were trained and evaluated strictly on SNP-cluster-disjoint partitions (`train = 2,547`, `val_calibration = 847`, `test_lineage_disjoint = 845` across `428` unseen clusters; `5,853` unclustered isolates audited separately). On `test_lineage_disjoint`, calibrated Random Forest (`Balanced Accuracy = 0.9821 [0.9715, 0.9908]`, `VME = 1.12%`) and Logistic Regression (`0.9803 [0.9693, 0.9895]`, `VME = 1.68%`) reduced Very Major Errors relative to a prespecified functional tetracycline marker rule baseline (`0.9736 [0.9592, 0.9847]`, `VME = 3.64%`). Crucially, independent audit validation confirmed that isolates flagged by BioResist-AI's Reliability Audit (Probability Uncertainty, Genomic OOD, or Data Quality) exhibited **7.5% vs. 1.1%** error under Random Forest ($p = 2.77 \times 10^{-4}$) and **11.6% vs. 0.5%** error under Logistic Regression ($p < 10^{-6}$). Precomputed exact LinearSHAP and TreeSHAP values alongside controlled feature perturbations reveal both direct `tet` determinants (`tet(A)`, `tet(B)`, coverage/identity) and plasmid co-carriage markers (`floR`, `aph(3'')-Ib`), demonstrating why model attribution must remain distinct from biological causation.

---

## 1. Research Question & Scope

**Research Question:** Can an evidence-aware framework improve the interpretability and reliability assessment of genomic predictions of antibiotic resistance in bacteria?

**Prototype Boundaries:**
- **Included:** Single organism (*Escherichia coli*), single antibiotic (`tetracycline`, `ARO_0000051`), Logistic Regression, Random Forest, prespecified functional marker rule baseline, exact precomputed SHAP attribution, validation-set calibration, and independent Evidence and Reliability Audits.
- **Excluded (Future Scope):** Multi-species generalization (*K. pneumoniae*, *S. aureus*, *P. aeruginosa*), additional antibiotics, deep learning, temporal/geographic surveillance forecasting, and transcriptomics/proteomics.

---

## 2. Methodology

### 2.1 Data Acquisition & Structural Finding (Phase 1)
All three EMBL-EBI AMR Portal `2026-07` Parquet views (`phenotype.parquet`: 1,714,486 rows; `genotype.parquet`: 1,370,205 rows; `phenotype_genotype_merged.parquet`: 109,338 rows) were verified against official MD5 checksums and SHA-256 hashed in `data/raw/source_manifest.json`. Inspecting all three views revealed a critical selection bias in `phenotype_genotype_merged.parquet`: it omits isolates lacking an AMRFinderPlus hit whose `split_subclass` directly matches the tested antibiotic ontology (yielding only 5,515 *E. coli* assemblies and 0 rows for ciprofloxacin and ceftriaxone). Joining `phenotype.parquet` and `genotype.parquet` directly on `(BioSample_ID, assembly_ID)` recovered **15,702** matched *E. coli* isolates (98.50% of phenotyped isolates with assemblies), preserving susceptible isolates with zero tetracycline markers.

Because EMBL-EBI Parquet views lack native MLST or genomic cluster columns, we cross-checked NCBI Pathogen Detection (`PDG000000004.6503.reference_target.cluster_list.tsv`), mapping **7,208 / 15,702** *E. coli* isolates to **3,635** SNP clusters (`PDS_acc`), and retrieved genome-level assembly statistics (`contig_n50`, `number_of_contigs`, CheckM completeness/contamination) for all **10,162** candidate tetracycline assemblies via NCBI Datasets API v2.

### 2.2 Quality Control & Label Harmonization (Phase 2)
At the locked observation unit `(BioSample_ID, assembly_ID, ARO_0000051)` (`10,161` matched units):
- **35** concordant duplicate units were deduplicated deterministically (preferring CLSI-reinterpreted quantitative broth/agar dilution records while preserving source counts).
- **2** units with irreconcilable AST conflicts (`SAMN12414452 | GCA_011896265.2`, `SAMEA4652178 | GCA_018317325.1`) and **1** unit with an ambiguous censored MIC (`<= 8 mg/L` spanning CLSI `S <= 4` and `I = 8`) were excluded and logged in `reports/phase2/exclusion_log.csv`.
- **66** CLSI Intermediate (`I`) units (0.65%) were retained in `data/processed/tetracycline_full_audited.parquet` and excluded from binary modelling; because 66 units is underpowered for lineage-aware 3-class evaluation, Open Decision OD-01 resolved to retain binary `R` (`3,863`) vs `S` (`6,229`) (`n = 10,092`).
- Non-destructive data-quality flags (`dq_*`) recorded missing CLSI reinterpretation (`280`), missing quantitative MIC (`329`), and >300 contigs (`827`).

### 2.3 Feature Matrix, Rule Baseline & Lineage-Aware Splits (Phases 3–4)
We built a zero-missingness, leakage-free genomic feature matrix (`138` features: `131` binary AMRFinderPlus `amr_element_symbol` indicators including all 9 tetracycline-class elements `tet(A)`, `tet(B)`, `tet(C)`, `tet(D)`, `tet(E)`, `tet(H)`, `tet(M)`, `tet(X5)`, `acrB_R620C`, plus `7` hit-quality/burden summaries). The prespecified rule baseline (`rule_pred_functional`) predicts Resistant if >= 1 `TETRACYCLINE`-class hit has coverage >= 80% and is not `INTERNAL_STOP`, `PARTIALP`, or `PARTIAL_CONTIG_ENDP`.

Using 5-fold `StratifiedGroupKFold` grouped strictly by `pds_cluster` (`seed = 42`), the 4,239 SNP-clustered isolates were partitioned with zero cluster or BioSample overlap into `train` (`2,547` isolates, `1,282` clusters), `val_calibration` (`847` isolates, `412` clusters), and `test_lineage_disjoint` (`845` isolates, `428` clusters). Unclustered isolates (`5,853`) were isolated in `unknown_lineage_audit`.

### 2.4 Calibration, SHAP & Audits (Phases 5–6)
Probability calibration (Platt sigmoid for LR; isotonic regression for RF), decision thresholds (`tau_lr = 0.44`, `tau_rf = 0.50`), uncertainty intervals (`[0.34, 0.54]` LR; `[0.40, 0.60]` RF), and genomic OOD L1 distance (`>= 8` differing AMR genes or `< 3` Train occurrences of detected `tet` marker) were derived exclusively on `val_calibration` and frozen before touching `test_lineage_disjoint`. Exact LinearSHAP and vectorized Lundberg TreeSHAP (`max additivity error <= 2.55e-15`) were precomputed across all 10,092 isolates.

---

## 3. Experimental Results (Observed Outputs Only)

### 3.1 Held-Out Lineage-Disjoint Test Performance (`test_lineage_disjoint`, `n = 845`, `428` unseen clusters)
All 95% confidence intervals use 1,000-resample cluster-aware bootstrap on `pds_cluster`.

| Model | Balanced Acc (95% CI) | Sensitivity | Specificity | MCC | PR-AUC | VME Rate | ME Rate | Brier | ECE |
|---|---|---|---|---|---|---|---|---|---|
| Rule Baseline (`rule_pred_functional`) | 0.9736 [0.9592, 0.9847] | 0.9636 | 0.9836 | 0.9490 | — | 0.0364 | 0.0164 | — | — |
| Logistic Regression (Platt) | 0.9803 [0.9693, 0.9895] | 0.9832 | 0.9775 | 0.9589 | 0.9854 | 0.0168 | 0.0225 | 0.0178 | 0.0186 |
| Random Forest (Isotonic) | 0.9821 [0.9715, 0.9908] | 0.9888 | 0.9754 | 0.9615 | 0.9761 | 0.0112 | 0.0246 | 0.0175 | 0.0145 |

On `unknown_lineage_audit` (`n = 5,853`, isolate bootstrap): Rule Baseline Bal Acc = `0.9710`, LR = `0.9751`, RF = `0.9770`.

### 3.2 Three Separate Comparisons (`test_lineage_disjoint`)
- **A. Model vs. Laboratory AST:** RF achieved TP=353, TN=476, VME=4, ME=12; LR achieved TP=351, TN=477, VME=6, ME=11.
- **B. Marker Evidence vs. Laboratory AST:** `concordant_no_marker_S = 478`, `concordant_marker_R = 344`, `no_marker_pheno_R = 13`, `marker_detected_pheno_S = 10`.
- **C. Model vs. Marker Evidence:** RF agreed with functional marker rule on 832/845 isolates (`agree_S = 480`, `agree_R = 352`) and predicted R without a functional `tet` marker in `13` isolates (`model_R_marker_absent = 13`), recovering 9 phenotypic R cases missed by the rule baseline while introducing 4 false positives.

### 3.3 Empirical Validation of Reliability Audit Flags
| Split & Model | Review Reason | Flagged Err / N (Rate) | Unflagged Err / N (Rate) | Fisher p (one-sided) |
|---|---|---|---|---|
| `test_lineage_disjoint` — RF | Genomic OOD | 2 / 9 (22.2%) | 14 / 836 (1.7%) | 0.0112 |
| `test_lineage_disjoint` — RF | Data Quality | 6 / 100 (6.0%) | 10 / 745 (1.3%) | 0.0070 |
| `test_lineage_disjoint` — RF | **Any Review Flag** | **8 / 107 (7.5%)** | **8 / 738 (1.1%)** | **0.000277** |
| `test_lineage_disjoint` — LR | Probability Uncertainty | 4 / 6 (66.7%) | 13 / 839 (1.5%) | 0.000002 |
| `test_lineage_disjoint` — LR | Genomic OOD | 3 / 9 (33.3%) | 14 / 836 (1.7%) | 0.000529 |
| `test_lineage_disjoint` — LR | Data Quality | 7 / 100 (7.0%) | 10 / 745 (1.3%) | 0.001890 |
| `test_lineage_disjoint` — LR | **Any Review Flag** | **13 / 112 (11.6%)** | **4 / 733 (0.5%)** | **< 0.000001** |
| `unknown_lineage_audit` — RF | **Any Review Flag** | **33 / 635 (5.2%)** | **92 / 5,218 (1.8%)** | **0.000001** |

---

## 4. Scientific Interpretation & Limitations

1. **SHAP & Plasmid Co-Carriage:** While `tet(A)`, `tet(B)`, and `tet` hit coverage/identity dominate global SHAP values, co-carried MDR genes (`floR`, `aph(3'')-Ib`, `aph(6)-Id`, `blaTEM-1`) also shift model probabilities (e.g., `floR` perturbation yields `+0.1030` mean LR shift). This reflects statistical co-occurrence on MDR plasmids rather than direct tetracycline resistance causality.
2. **Circularity:** Both ML models and the rule baseline use AMRFinderPlus genotype features; baseline comparison assesses added ML predictive value, not independent biological validation.
3. **Lineage Coverage:** Only 42.0% of clean isolates had an NCBI `PDS_acc` SNP cluster; the remaining 58.0% were isolated in `unknown_lineage_audit` rather than mislabelled as lineage-disjoint.
4. **Tool Version & Scope:** `genotype.parquet` mixes AMRFinderPlus `1.5.0` and `1.6.0` annotations; results apply strictly to *E. coli* and tetracycline (`ARO_0000051`).

---

## 5. References

1. Dickens E, Derelle R, Beardmore R, et al. A comprehensive AMR genotype–phenotype database (CABBAGE). *Nucleic Acids Research*. 2026;54(16). doi:10.1093/nar/gkag780.
2. Feldgarden M, Brover V, Gonzalez-Escalona N, et al. AMRFinderPlus and the Reference Gene Catalog facilitate examination of the genomic links among antimicrobial resistance, stress response, and virulence. *Scientific Reports*. 2021;11:12728. doi:10.1038/s41598-021-91456-0.
3. Alcock BP, Huynh W, Chalil R, et al. CARD 2023: expanded curation, support for machine learning, and resistome prediction at the Comprehensive Antibiotic Resistance Database. *Nucleic Acids Research*. 2023;51(D1):D690–D699. doi:10.1093/nar/gkac920.
4. Bortolaia V, Kaas RS, Ruppe E, et al. ResFinder 4.0 for predictions of phenotypes from genotypes. *Journal of Antimicrobial Chemotherapy*. 2020;75(12):3491–3500. doi:10.1093/jac/dkaa345.
5. Moradigaravand D, Palm M, Farewell A, Mustonen V, Warringer J, Parts L. Prediction of antibiotic resistance in *Escherichia coli* from large-scale pan-genome data. *PLOS Computational Biology*. 2018;14(12):e1006258. doi:10.1371/journal.pcbi.1006258.
6. Hicks AL, Wheeler N, Sánchez-Busó L, Rakeman JL, Harris SR, Grad YH. Evaluation of parameters affecting performance and reliability of machine learning-based antibiotic susceptibility testing from whole genome sequencing data. *PLOS Computational Biology*. 2019;15(9):e1007349. doi:10.1371/journal.pcbi.1007349.
7. Nguyen M, Long SW, McDermott PF, et al. Using machine learning to predict antimicrobial MICs and associated genomic features for nontyphoidal *Salmonella*. *Journal of Clinical Microbiology*. 2019;57(2):e01260-18. doi:10.1128/JCM.01260-18.
8. Lundberg SM, Erion G, Chen H, et al. From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence*. 2020;2:56–67. doi:10.1038/s42256-019-0138-9.
9. Niculescu-Mizil A, Caruana R. Predicting good probabilities with supervised learning. *Proceedings of ICML*. 2005;625–632. doi:10.1145/1102351.1102430.
10. Guo C, Pleiss G, Sun Y, Weinberger KQ. On calibration of modern neural networks. *Proceedings of ICML (PMLR 70)*. 2017;1321–1330.
