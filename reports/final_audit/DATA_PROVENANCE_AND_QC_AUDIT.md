# Data Provenance & Quality Control Audit

**Primary Data Source:** EMBL-EBI AMR Portal (`https://ftp.ebi.ac.uk/pub/databases/amr_portal/releases/2026-07`)  
**Retrieved Timestamp (Manifest):** `2026-12-07T18:13:36.684210+00:00`  
**External Cross-Checks:** NCBI Pathogen Detection `PDG000000004.6503` · NCBI Datasets API v2

---

## 1. Phase 1 — Cryptographic & File Integrity Verification

Direct local verification of `data/raw/` against `data/raw/source_manifest.json` and `data/raw/md5sums`:

| File | Actual Size (B) | Manifest Match | Actual MD5 | `md5sums` Match | SHA-256 Match |
|---|---:|:---:|---|:---:|:---:|
| `manifest.yaml` | 450 | Yes | `4339c8934c200fd5db1eb7e4e5d91c9e` | N/A | Yes |
| `md5sums` | 387 | Yes | `fdb74b2a36629d55d9edf86ca4d6ff88` | N/A | Yes |
| `phenotype_genotype_merged.parquet` | 4,940,372 | Yes | `1c445ca217a9b8f7369e9a57131f24e7` | Yes | Yes |
| `phenotype.parquet` | 8,666,443 | Yes | `d2ccca428bf39462f9ba6aefb33ffdf9` | Yes | Yes |
| `genotype.parquet` | 28,428,782 | Yes | `957b14ed00eaf20b5c48700a601eb283` | Yes | Yes |

### Direct Row & Schema Audit
- `phenotype.parquet`: **1,714,486** rows, 34 columns, 0 exact duplicate rows. Labels: `susceptible=1,040,897`, `resistant=302,729`, `intermediate=35,332`, `non-susceptible=828`, `susceptible-dose dependent=213`, `NaN=334,487`.
- `genotype.parquet`: **1,370,205** rows, 33 columns, 0 exact duplicate rows.
- `phenotype_genotype_merged.parquet`: **109,338** rows, 55 columns, 0 exact duplicate rows. Labels: `resistant=90,726`, `susceptible=14,407`, `intermediate=4,201`, `susceptible-dose dependent=4`.

### Justification of Separate Phenotype + Genotype Join
Directly verified against `phenotype_genotype_merged.parquet`:
- Across all species, `phenotype.parquet` is majority susceptible (`77.5%` of R+S), whereas `phenotype_genotype_merged.parquet` is heavily inverted (`86.3%` resistant) because it omits isolates lacking an AMRFinderPlus gene hit matching the antibiotic subclass.
- Within `Escherichia coli`:
  - `phenotype_genotype_merged.parquet` contains only **19,097** rows across **5,515** assemblies (`tetracycline`: 7,129 rows / 3,927 units; `ciprofloxacin`: **0**; `ceftriaxone`: **0**).
  - Direct `(BioSample_ID, assembly_ID)` inner join between `phenotype.parquet` (`15,941` unique *E. coli* `(BioSample_ID, assembly_ID)` pairs) and `genotype.parquet` (`23,544` pairs) recovers **15,702 matched *E. coli* isolates** (`15,702 / 15,941 = 98.5007%` genotype coverage), preserving susceptible isolates with zero acquired `tet` genes.

---

## 2. Phase 2 — Cohort Reconciliation Report

Recalculated independently from raw `phenotype.parquet` (`species == 'Escherichia coli'` and `antibiotic_ontology == 'ARO_0000051'`):

| Stage | Count | Audit Verification Note |
|---|---:|---|
| Raw `phenotype.parquet` rows (`E. coli` + `tetracycline`) | 10,844 | Exact match (`10,803` unique BioSamples; `584` rows missing `assembly_ID`) |
| Excluded — `missing_assembly_id` | 581 units | `584` rows deduplicated per `(BioSample_ID, ARO_0000051)` |
| Unique `(BioSample_ID, assembly_ID)` with assembly | 10,222 | Verified directly |
| Excluded — `missing_genotype_annotations` | 61 units | Assemblies absent from `genotype.parquet` |
| **Matched candidate tetracycline units** | **10,161** | **Note:** `10,162` cited in `EXPERIMENT_LOG.md`/audit prompt reflects NCBI Datasets API queries (`10,161 + GCA_002284675.1`), while true matched units = `10,161`. |
| Duplicate matched units (`>1` AST row) | 37 units | Verified (`37` extra rows) |
| Excluded — `irreconcilable_ast_conflict` | 2 units | `SAMEA4652178 \| GCA_018317325.1` and `SAMN12414452 \| GCA_011896265.2` |
| Concordant duplicate units deduplicated | 35 units | `37 - 2 = 35` deterministically resolved by CLSI -> quantitative MIC -> method priority |
| Full audited observation units (`tetracycline_full_audited.parquet`) | 10,159 | `10,161 - 2` conflicts |
| Excluded from binary — `intermediate_excluded_from_binary` | 66 units | Retained separately in `tetracycline_full_audited.parquet` (`harmonized_label == 'intermediate'`) |
| Excluded — `ambiguous_censored_mic` | 1 unit | `SAMN10937951 \| GCA_020316795.1` (`<= 8 mg/L`, spanning CLSI `S <= 4` and `I = 8`) |
| **Clean binary cohort (`tetracycline_clean_cohort.parquet`)** | **10,092** | **`3,863` Resistant (38.28%), `6,229` Susceptible (61.72%)** |

---

## 3. Phenotype Standards, Conflicts, and Data-Quality Flags

- **Observation Unit Key Integrity:** `full_audited` (`10,159`) and `clean_cohort` (`10,092`) both have 100% unique `(BioSample_ID, assembly_ID, antibiotic_ontology)` keys.
- **Label Source Provenance (`clean_cohort`):**
  - `clsi_updated`: **9,812** units (`9,763` quantitative `mg/L` MICs + `49` `mm` disk zones). Across all `9,763` units having both `Updated_phenotype_CLSI` and `Updated_phenotype_EUCAST`, **disagreements = 0**.
  - `original_phenotype_fallback`: **280** units (`151` R, `129` S). All `280` lack quantitative MIC (`measurement_units == NaN`) and `Updated_phenotype_CLSI/EUCAST`; `ast_standard` spans `EUCAST=188`, `CLSI=68`, `NaN=24`. Every fallback unit is explicitly flagged via `dq_missing_clsi_reinterpretation=True` and `dq_missing_quantitative_mic=True`.
- **Verification of Raw vs CLSI Disagreements (`n = 2`):**
  - `SAMN05774079` (`>= 16 mg/L`): originally submitted `susceptible`, correctly reinterpreted `resistant` by both CLSI and EUCAST.
  - `SAMN10748607` (`== 6 mm` disk zone): originally submitted `susceptible`, correctly reinterpreted `resistant` by CLSI.
- **Preserved Non-Destructive `dq_*` Flags:** `dq_missing_clsi_reinterpretation` (`280`), `dq_missing_quantitative_mic` (`329`), `dq_duplicate_rows_merged` (`35`), `dq_missing_assembly_qc` (`0`), `dq_high_contig_count` (`827`), `dq_low_contig_n50` (`2`), `dq_checkm_low_completeness` (`2`), `dq_checkm_high_contamination` (`1`), `dq_taxonomic_mismatch` (`0`), `dq_missing_pds_cluster` (`5,853`). Zero DQ flags are converted into phenotype labels.

---

## 4. Observation-Level Final Data Dictionary (`predictions.parquet`)

Key audited columns served from `artifacts/runs/ecoli_tet_aro0000051_20261207/predictions.parquet` (`10,092` rows):
- **Primary Key:** `BioSample_ID`, `assembly_ID`, `antibiotic_ontology` (`ARO_0000051`)
- **Labels & Provenance:** `binary_target` (`0`/`1`), `harmonized_label`, `label_source`, `resistance_phenotype`, `Updated_phenotype_CLSI`, `Updated_phenotype_EUCAST`, `measurement`, `measurement_sign`, `measurement_units`, `ast_standard`, `laboratory_typing_method`, `used_ECOFF`, `database`, `collection_year`, `country`, `geographical_region`
- **Lineage & Assembly Quality:** `split`, `pds_cluster`, `has_pds_cluster`, `number_of_contigs`, `contig_n50`, `total_sequence_length`, `checkm_completeness`, `checkm_contamination`, `annotation_tool_version`
- **Genomic Summary & Baseline:** `tet_markers_detected`, `tet_marker_methods`, `tet_meta__n_tet_hits`, `tet_meta__n_complete_tet_hits`, `tet_meta__max_tet_coverage`, `tet_meta__max_tet_identity`, `tet_meta__total_amr_gene_burden`, `rule_pred_functional`, `rule_pred_any_hit`
- **Model Probabilities & Comparisons:** `p_raw_lr`, `p_cal_lr`, `pred_lr`, `p_raw_rf`, `p_cal_rf`, `pred_rf`, `comp_lr_vs_ast`, `comp_rf_vs_ast`, `comp_marker_vs_ast`, `comp_lr_vs_marker`, `comp_rf_vs_marker`
- **Reliability Flags:** `flag_prob_uncertain_lr`, `flag_prob_uncertain_rf`, `ood_l1_distance`, `flag_ood_genomic`, `flag_unknown_lineage`, `flag_data_quality`, `dq_*`, `flag_any_review_lr`, `flag_any_review_rf`
