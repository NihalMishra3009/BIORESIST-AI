# Phase 3 — Genomic Feature Matrix & Baseline QC Report

**Generated (UTC):** 2026-12-07T18:33:16.516197+00:00  
**Input Cohort:** `data/processed/tetracycline_clean_cohort.parquet` (10,092 unique *E. coli* isolates)  
**Output Matrix:** `data/processed/tetracycline_feature_matrix.parquet`

---

## 1. Feature Matrix Summary

- **Total observations:** 10,092 (exact 1:1 alignment with clean cohort keys)
- **Total features:** 138 (131 binary AMR element presence features + 7 tetracycline hit-quality/burden summary features)
- **Missing values across all feature columns:** 0 (explicit absence = 0 verified for isolates matched in `genotype.parquet`)
- **Zero-leakage verification:** Passed (no phenotype, MIC, AST standard, database, year, country, PDS cluster, or DQ columns included in features)
- **Tetracycline-class features retained (including rare determinants):** `['acrB_R620C', 'tet(A)', 'tet(B)', 'tet(C)', 'tet(D)', 'tet(E)', 'tet(H)', 'tet(M)', 'tet(X5)']`

---

## 2. Prespecified Rule-Based Marker Baseline

- **Primary rule (`rule_pred_functional`):** Predict Resistant (1) if >= 1 `class == 'TETRACYCLINE'` hit has `reference_sequence_coverage >= 80.0` and `amrfinderplus_method` not in `{INTERNAL_STOP, PARTIALP, PARTIAL_CONTIG_ENDP}`. Positive predictions across full cohort: **3,796 / 10,092**.
- **Sensitivity rule (`rule_pred_any_hit`):** Any `class == 'TETRACYCLINE'` hit regardless of truncation/stop. Positive predictions: **3,811 / 10,092**.
- **Circularity disclosure:** Both ML models and the rule baseline use AMRFinderPlus annotations from `genotype.parquet`; therefore, the baseline tests whether ML improves on deterministic marker rules and does **not** constitute independent biological validation.

---

## 3. Correlated Feature Pairs (`|r| >= 0.85`)

High collinearity among co-located plasmid/transposon genes and summary counts is expected in bacterial genomics and informs SHAP interpretation (attribution can split across correlated features rather than indicating biological causation):

| Feature A | Feature B | Pearson r |
|---|---|---:|
| `tet_meta__max_tet_identity` | `tet_meta__max_tet_coverage` | 0.9997 |
| `tet_meta__n_tet_hits` | `tet_meta__n_complete_tet_hits` | 0.9931 |
| `amr__aph(3'')-Ib` | `amr__aph(6)-Id` | 0.9816 |
| `amr__aac(3)-IVa` | `amr__aph(4)-Ia` | 0.9803 |
| `amr__blaEC` | `amr__blaEC-5` | -0.9489 |
| `amr__parE_I529L` | `amr__ptsI_V25I` | 0.9331 |
| `amr__oqxA` | `amr__oqxB` | 0.9238 |
| `amr__blaCARB-2` | `amr__qnrA1` | 0.8999 |
| `tet_meta__n_complete_tet_hits` | `tet_meta__max_tet_coverage` | 0.8763 |
| `tet_meta__n_complete_tet_hits` | `tet_meta__max_tet_identity` | 0.8750 |
| `tet_meta__n_tet_hits` | `tet_meta__max_tet_identity` | 0.8724 |
| `tet_meta__n_tet_hits` | `tet_meta__max_tet_coverage` | 0.8722 |
| `amr__aadA5` | `amr__dfrA17` | 0.8642 |

*(Total pairs with `|r| >= 0.85`: 13)*

---

## 4. AMRFinderPlus Annotation Tool Version Diagnostic

| `annotation_tool_version` | Isolates | Resistant Rate | Rule-Baseline Positive Rate | Mean AMR Gene Burden |
|---|---:|---:|---:|---:|
| `1.5.0` | 7,297 | 35.0% | 34.2% | 6.73 |
| `1.6.0` | 2,795 | 46.9% | 46.5% | 5.34 |

---

## 5. Phase 3 Acceptance Gate Verification

- [x] Every feature is traceable in `reports/phase3/feature_dictionary.json`.
- [x] Observation unit `(BioSample_ID, assembly_ID, antibiotic_ontology)` matches Phase 2 clean cohort 1:1 with zero missing values.
- [x] Leakage check passed (no target, AST, cluster, or metadata columns in feature matrix).
- [x] Antibiotic-specific rule-based baseline prespecified in `reports/phase3/baseline_spec.json`.

**Phase 3 Gate Result:** **PASSED** — Ready for Phase 4 (Lineage-aware modelling).
