# Phase 2 — Quality Control & Phenotype Harmonization Report

**Generated (UTC):** 2026-12-07T18:32:00.198482+00:00  
**Cohort:** *Escherichia coli* — `tetracycline` (`ARO_0000051`)  
**Observation Unit:** `(BioSample_ID, assembly_ID, antibiotic_ontology)`

---

## 1. Cohort Filtering & Attrition Flow

| Stage | Count | Notes |
|---|---:|---|
| Raw `phenotype.parquet` rows (`Escherichia coli` + `tetracycline`) | 10,844 | Includes rows missing `assembly_ID` or genotype |
| Matched units with `assembly_ID` & `genotype.parquet` | 10,161 | Unique `(BioSample_ID, assembly_ID, antibiotic_ontology)` |
| Concordant duplicate units deduplicated | 35 | Canonical quantitative row kept; `num_source_rows` recorded |
| Excluded — irreconcilable AST conflicts | 2 | Contradictory R vs S calls logged in `exclusion_log.csv` |
| Excluded from binary — Intermediate (`I`) retained | 66 | Preserved in `tetracycline_full_audited.parquet` |
| Excluded — ambiguous censored MIC (`<=8 mg/L`, etc.) | 1 | Spans CLSI S/I boundary |
| Excluded — missing phenotype label | 0 | No CLSI or original R/S call |
| **Clean binary modelling cohort (`R` + `S`)** | **10,092** | **3,863 Resistant (38.3%), 6,229 Susceptible (61.7%)** |

---

## 2. Label Provenance & Breakpoint Sensitivity

- **Label sources in clean binary cohort:** `{'clsi_updated': 9812, 'original_phenotype_fallback': 280}`
- **CLSI vs. EUCAST R/S disagreements on clean cohort:** 0
- **Intermediate (`I`) retention:** 66 units (0.65% of R/I/S) retained in `tetracycline_full_audited.parquet`.
- **Recommendation for Open Decision OD-01 (Secondary S/I/R):** **Defer 3-class S/I/R modelling** — only 66 `I` units exist overall (and 27 within SNP-clustered isolates), which is underpowered for multiclass lineage-aware generalization.

---

## 3. Lineage & Assembly Quality Audit (Non-Destructive Flags)

- **NCBI Pathogen Detection `PDS_acc` coverage in clean cohort:** 4,239 / 10,092 units (**42.00%**) across **2,122** unique SNP clusters.
- **`BioSample_ID` vs. `assembly_ID` `PDS_acc` disagreements:** 0
- **Data-quality flags recorded (not silently dropped; passed to Phase 5 Reliability Audit):**
  - `dq_missing_clsi_reinterpretation`: 280
  - `dq_missing_quantitative_mic`: 329
  - `dq_duplicate_rows_merged`: 35
  - `dq_missing_assembly_qc`: 0
  - `dq_high_contig_count` (> 300 contigs): 827
  - `dq_low_contig_n50` (< 20,000 bp): 2
  - `dq_checkm_low_completeness` (< 95%): 2
  - `dq_checkm_high_contamination` (> 5%): 1
  - `dq_taxonomic_mismatch` (NCBI organism not *E. coli* / *Shigella*): 0
  - `dq_missing_pds_cluster`: 5,853

---

## 4. Phase 2 Acceptance Gate Verification

- [x] Every included observation has a unique `(BioSample_ID, assembly_ID, antibiotic_ontology)` key and 100% traceable `label_source`.
- [x] All original phenotype labels, raw MIC values, signs, units, AST standards, typing methods, ECOFF flags, and collection years are preserved.
- [x] Intermediate (`I`) observations are preserved and reported without silent merging into `S` or `R`.
- [x] All excluded records (missing assembly/genotype, irreconcilable conflicts, ambiguous censored MICs, `I`, missing labels) are logged in `reports/phase2/exclusion_log.csv`.
- [x] Assembly quality and missing-MIC indicators are captured as explicit `dq_*` flags for Phase 5 validation.

**Phase 2 Gate Result:** **PASSED** — Ready for Phase 3 (Feature matrix and rule-based baseline).
