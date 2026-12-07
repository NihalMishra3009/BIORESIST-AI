# BioResist-AI — Decisions Log

This document records locked constraints, open decisions, and approved resolutions with date, rationale, and evidence.

## Locked Decisions (Baseline from Master Project Prompt v1.0)

| ID | Area | Decision | Status | Date | Rationale |
|---|---|---|---|---|---|
| LD-01 | Primary data source | EMBL-EBI AMR Portal (`phenotype_genotype_merged.parquet`, `phenotype.parquet`, `genotype.parquet`) | Locked | 2026-12-07 | Uniform reconciled CABBAGE-derived antibiogram + in silico genotype resource |
| LD-02 | Initial organism | *Escherichia coli* (*E. coli*) proof-of-concept | Locked | 2026-12-07 | Single-organism prototype scope; no multi-species generalization claimed |
| LD-03 | Antibiotic selection | One antibiotic selected only after Phase 1 feasibility audit | Locked | 2026-12-07 | Evidence-driven selection based on sample counts, class balance, and lineage coverage |
| LD-04 | Analysis unit | Distinct `(BioSample_ID, assembly_ID, antibiotic_ontology)` (verified against actual schema) | Locked | 2026-12-07 | Prevents pseudoreplication from repeated marker/AST rows |
| LD-05 | Primary classification | Resistant (R) vs Susceptible (S); Intermediate (I) excluded from primary binary modelling and retained in counts | Locked | 2026-12-07 | Binary clinical interpretability while preserving I transparency |
| LD-06 | ML models & comparator | Logistic Regression, Random Forest, and antibiotic-specific rule-based marker baseline | Locked | 2026-12-07 | Interpretable ML models compared against prespecified marker baseline |
| LD-07 | Audits | Separate Evidence Audit (SHAP, marker support, phenotype comparison, provenance) and Reliability Audit (calibration, uncertainty, OOD, data-quality flags) | Locked | 2026-12-07 | Keeps evidence attribution distinct from reliability/uncertainty assessment |
| LD-08 | Execution architecture | Offline Python pipeline writing versioned artifacts -> Read-only FastAPI -> React + Vite + TypeScript + Tailwind CSS dashboard | Locked | 2026-12-07 | Reproducibility, no live training from UI, precomputed SHAP |
| LD-09 | Intended use | Research and surveillance-support exploration only; not for clinical diagnosis or treatment | Locked | 2026-12-07 | Scientific and ethical boundary |

## Open Decisions Register

| ID | Decision | Status | Resolution Rule | Evidence / Notes |
|---|---|---|---|---|
| OD-01 | Secondary S/I/R analysis | RESOLVED (Phase 2) | Defer 3-class S/I/R modelling; retain and report Intermediate counts transparently | Phase 2 QC found only 66 CLSI `I` units (0.65% of R/I/S; 27 in PDS-clustered cohort), far below the >=50 minority-class threshold for reliable lineage-aware multiclass modelling |
| OD-02 | Lineage grouping source | RESOLVED (Phase 1) | Use NCBI Pathogen Detection SNP clusters (`PDS_acc`) as Tier 1 genomic clusters; keep unclustered isolates in explicit unknown-lineage sensitivity bucket | EMBL-EBI Parquet views contain 0 MLST/cluster columns; `PDG000000004.6503` covers 7,208 / 15,702 matched *E. coli* isolates (3,635 clusters) and 4,107 tetracycline CLSI R/S units (2,065 clusters) |
| OD-03 | Final antibiotic | RESOLVED (Phase 1) | Select only after Phase 1 candidate antibiotic comparison | Selected **tetracycline (`ARO_0000051`)** — GREEN tier (9,813 CLSI R/S units, 4,107 clustered R/S across 2,065 PDS clusters, 1.000 CLSI/EUCAST agreement, 97.3% MIC coverage) |
| OD-04 | External validation | OPEN | Decide based on independent data availability and feasible phenotype harmonization | Pending Phase 2–4 progress |
