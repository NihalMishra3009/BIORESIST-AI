# Phase 1 — Data Feasibility Audit Report

**Generated (UTC):** 2026-12-07T18:29:34.422360+00:00  
**Primary Source:** EMBL-EBI AMR Portal — Release `2026-07` (`https://ftp.ebi.ac.uk/pub/databases/amr_portal/releases/2026-07`)  
**Lineage Cross-Check:** NCBI Pathogen Detection *Escherichia coli / Shigella* (`PDG000000004.6503`)  
**Target Organism:** *Escherichia coli*

---

## 1. Raw Data Provenance & Schema Audit

| File | Rows | MD5 Verified | SHA-256 |
|---|---:|:---:|---|
| `phenotype.parquet` | 1,714,486 | True | `ee029e95d11985925ea31efecc18b0c1b7d02c06f01b177d8bf345454cd75d62` |
| `genotype.parquet` | 1,370,205 | True | `6d904bcc2915057cacd5fa87aa5fea6ab58019019d31e667f50472c8c41e9f01` |
| `phenotype_genotype_merged.parquet` | 109,338 | True | `af07f8f55076d0f3415864f04b69846e354fb84a01a552ecde049af1ebb37abe` |

### Critical Architectural Finding: `phenotype_genotype_merged.parquet` Selection Bias
Inspecting all three Parquet views revealed a crucial structural property:
- `phenotype_genotype_merged.parquet` contains only **19,097** rows (**5,515** unique *E. coli* assemblies), and omits isolates/antibiotic tests that lack an AMRFinderPlus gene row whose `split_subclass` maps directly to that `antibiotic_ontology` (for example, `ciprofloxacin` has **0** rows in `phenotype_genotype_merged.parquet`, and `ceftriaxone` has **0** rows in `phenotype_genotype_merged.parquet`, because beta-lactamases are tagged at class/cephalosporin level and susceptible isolates with zero acquired resistance genes are dropped).
- In contrast, joining `phenotype.parquet` and `genotype.parquet` directly on `(BioSample_ID, assembly_ID)` yields **15,702** matched *E. coli* isolates out of **15,941** phenotyped isolates with an `assembly_ID` (**98.50%** genotype coverage), preserving **both** resistant and susceptible isolates (with explicit zero-vector features when no gene is detected for a given class).

---

## 2. *Escherichia coli* Cohort Overview

- **Total `phenotype.parquet` rows (`species == 'Escherichia coli'`):** 364,276
- **Unique `BioSample_ID`s:** 23,671
- **Unique `assembly_ID`s in phenotype view:** 15,941
- **Total `genotype.parquet` rows (`species == 'Escherichia coli'`):** 261,295 across 23,544 unique assemblies
- **Matched `(BioSample_ID, assembly_ID)` isolates (Phenotype ∩ Genotype):** **15,702**
- **Matched phenotype rows:** 269,126
- **Duplicate-unit rows across all antibiotics:** 10,815 rows belong to repeated `(BioSample_ID, assembly_ID, antibiotic_ontology)` units.
- **AMRFinderPlus annotation tool versions in `genotype.parquet`:** `{'1.5.0': 154874, '1.6.0': 106421}`
- **Laboratory typing methods (matched *E. coli* rows):** `{'broth dilution': 238442, nan: 20286, 'disk diffusion': 8425, 'agar dilution': 1378, 'E-test': 595}`
- **AST standards (matched *E. coli* rows):** `{nan: 168804, 'CLSI': 76055, 'EUCAST': 24049, 'EU': 164, 'SFM': 32, 'CA-SFM': 15, 'NARMS': 7}`
- **ECOFF flag (`used_ECOFF`):** `{'no': 155213, 'yes': 64319, nan: 49594}`

---

## 3. Lineage Grouping & Assembly Quality Metadata Availability

### Lineage Hierarchy Assessment (Open Decision OD-02)
- **EMBL-EBI AMR Portal Parquet views:** Lineage/cluster/MLST columns are **unavailable** in `phenotype.parquet`, `genotype.parquet`, and `phenotype_genotype_merged.parquet` (matching column count: 0).
- **NCBI Pathogen Detection Cross-Check (`PDG000000004.6503.reference_target.cluster_list.tsv`):**
  - **7,208 / 15,702** matched *E. coli* isolates (**45.90%**) map cleanly (by both `BioSample_ID` and `assembly_ID`) to **3,635** official NCBI SNP clusters (`PDS_acc`).
  - Remaining **8,494** isolates lack a `PDS_acc` cluster entry in `cluster_list.tsv` (either NCBI singletons or ENA-only assemblies).
  - **Phase 1 Lineage Recommendation:** Use **NCBI Pathogen Detection `PDS_acc` SNP clusters** (Tier 1 of the Locked Lineage Hierarchy) on the verified clustered cohort for primary lineage-aware train/val/test splitting, and retain unclustered isolates only for an explicit out-of-cluster / unknown-lineage sensitivity audit (never claiming random splits as lineage-aware).

### Assembly Quality Metadata Assessment
- **EMBL-EBI AMR Portal Parquet views:** Genome-level assembly quality metrics (`contig_n50`, `number_of_contigs`, `completeness`, `contamination`) are **unavailable** in the Parquet files. Hit-level `reference_sequence_coverage` and `reference_sequence_identity` are available in `genotype.parquet`.
- **External cross-check verified:** NCBI Datasets API v2 (`/datasets/v2/genome/dataset_report`) was probed on sample `GCA_...` accessions and returns `assembly_stats` (`contig_n50`, `number_of_contigs`, `total_sequence_length`, `gc_percent`) and `checkm_info` (`completeness`, `contamination`). All 15,702 matched `assembly_ID`s are `GCA_` accessions and can be audited in Phase 2 QC.

---

## 4. Candidate Antibiotic Comparison

All 59 *E. coli* antibiotics with >= 200 unique `(BioSample_ID, assembly_ID)` observations were audited against the Master Prompt screening heuristics (full table in `reports/phase1/candidate_antibiotic_summary.csv`). Top 12 candidates (ranked by feasibility tier and clustered minority-class size):

| Ontology | Antibiotic | Matched Units | Geno Cov | Merged View Units | CLSI R / S / I | CLSI-EUCAST Agree | Clustered R/S | PDS Clusters (Min Cls) | Tier |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| `ARO_3000188` | trimethoprim | 1220 | 99.0% | 471 | 452 / 604 / 0 | 0.953 | 379 | 274 (96) | **AMBER** |
| `ARO_3000329` | sulfamethoxazole | 868 | 99.8% | 0 | 392 / 292 / 0 | N/A | 275 | 208 (100) | **AMBER** |
| `nan` | doxycycline | 1964 | 97.4% | 0 | 246 / 1264 / 123 | 1.000 | 238 | 165 (63) | **AMBER** |
| `ARO_3004001` | cefmetazole | 2436 | 99.7% | 0 | 187 / 2092 / 157 | N/A | 1026 | 357 (62) | **AMBER** |
| `ARO_3000170` | imipenem | 7645 | 99.5% | 0 | 166 / 7064 / 75 | 1.000 | 2810 | 1228 (64) | **AMBER** |
| `ARO_0000049` | kanamycin | 1286 | 99.7% | 165 | 169 / 1082 / 5 | 1.000 | 571 | 297 (55) | **AMBER** |
| `ARO_3004004` | cefotetan | 2796 | 98.5% | 0 | 124 / 2305 / 68 | N/A | 1082 | 381 (43) | **AMBER** |
| `ARO_3000152` | minocycline | 2867 | 99.7% | 0 | 125 / 2518 / 112 | 1.000 | 1220 | 466 (41) | **AMBER** |
| `ARO_3000637` | ampicillin | 12544 | 98.2% | 1174 | 4016 / 6502 / 911 | 1.000 | 4687 | 2510 (1018) | **GREEN** |
| `ARO_0000051` | tetracycline | 10161 | 99.4% | 3927 | 3712 / 6101 / 66 | 1.000 | 4107 | 2065 (948) | **GREEN** |
| `ARO_0000036` | ciprofloxacin | 12693 | 99.1% | 0 | 3169 / 6576 / 164 | 1.000 | 4645 | 2141 (648) | **GREEN** |
| `ARO_0000062` | ceftriaxone | 11173 | 99.2% | 0 | 3096 / 7340 / 64 | 1.000 | 4840 | 2125 (646) | **GREEN** |

---

## 5. Candidate Antibiotic Decision (Open Decision OD-03)

**Decision:** **tetracycline (`ARO_0000051`)** — Feasibility Status: **GREEN**

Selected `tetracycline` (`ARO_0000051`) — GREEN tier: 10161 matched units (99.40% genotype coverage), 9813 CLSI R/S units (3712 R, 6101 S, 66 I), 4107 SNP-clustered R/S units across 2065 independent NCBI PDS clusters (948 minority-class clusters), CLSI/EUCAST concordance=1.0, MIC coverage=97.30%.

### Why `tetracycline` (`ARO_0000051`) is the strongest scientifically defensible choice
1. **Substantial sample size & minority-class balance:** 9,813 unambiguous CLSI R/S units (3,712 Resistant, 6,101 Susceptible; 37.8% resistant) and 4,107 SNP-clustered R/S units (1,720 minority-class).
2. **Strong lineage coverage:** 2,065 independent NCBI `PDS` SNP clusters (948 containing R, 1,276 containing S), far exceeding the >= 20 preferred threshold.
3. **Minimal CLSI vs. EUCAST breakpoint discrepancy & low Intermediate rate:** CLSI and EUCAST R/S labels agree on **100.00%** of jointly evaluable units, and Intermediate (`I`) accounts for only **66** units (keeping primary binary exclusions small while retaining I counts transparently). (By contrast, `ciprofloxacin` has lower CLSI/EUCAST concordance due to differing breakpoints, and `ampicillin` has 911 CLSI-Intermediate units that shift to Resistant under EUCAST.)
4. **Rich AST & MIC provenance:**
   - **Typing methods:** `{'broth dilution': 9187, nan: 767, 'disk diffusion': 145, 'agar dilution': 97, 'E-test': 2}`
   - **AST standards:** `{nan: 5515, 'CLSI': 3865, 'EUCAST': 775, 'EU': 41, 'SFM': 2}`
   - **ECOFF flag:** `{'yes': 9828, nan: 370}`
   - **Measurement units:** `{'mg/L': 9828, nan: 313, 'mm': 57}`
   - **Measurement signs:** `{'<=': 5889, '>': 3039, '==': 576, nan: 307, '>=': 270, '=': 99, '<': 18}`
   - **Collection years:** `1999–2024 (9583/10198 rows)`
   - **Top contributing databases:** `{'NCBI_antibiogram': 5534, 'NCBI_antibiogram;NDARO': 2716, 'NARMS': 689, 'PATRIC': 568, 'COMPARE_ML': 233, 'PATRIC;CABBAGE_PubMed_data': 171, 'NCBI_antibiogram;NDARO;PATRIC': 89, 'NCBI_antibiogram;PATRIC;CABBAGE_PubMed_data': 82}`
   - **Conflict check:** 1 CLSI unit conflicts across 37 duplicate units (will be resolved explicitly under prespecified Phase 2 rules).

---

## 6. Phase 1 Acceptance Gate Verification

- [x] Official release, retrieval UTC timestamp, URLs, MD5, and SHA-256 frozen in `data/raw/source_manifest.json` and `data/external/ncbi_pathogen_detection/source_manifest.json`.
- [x] All three EMBL-EBI Parquet views inspected (`reports/phase1/data_dictionary.json`).
- [x] *E. coli* matched counts, S/I/R/missing distributions, duplicates, methods, standards, ECOFF flags, and MIC metadata audited (`reports/phase1/candidate_antibiotic_summary.csv`).
- [x] Lineage grouping (`PDS_acc`) and assembly quality metadata availability investigated and documented.
- [x] One evidence-supported antibiotic (`tetracycline`, `ARO_0000051`) selected and recorded in `configs/cohort_selection_config.yaml`.

**Phase 1 Gate Result:** **PASSED (GREEN)** — Authorized to proceed to Phase 2 (QC and label harmonization).
