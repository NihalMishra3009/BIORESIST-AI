# BioResist-AI — Literature Review & Positioning Matrix

**Project:** BioResist-AI: An Evidence-Aware Framework for Auditing Genomic Predictions of Antibiotic Resistance in Bacteria  
**Context:** University of Mumbai — Aavishkar 2026–27 (Category 3: Pure Sciences)

---

## 1. Verified Literature Matrix

| Study / Resource | Focus & Method | Key Contribution | Gaps Addressed by BioResist-AI |
|---|---|---|---|
| **Dickens et al. (2026)**, *Nucleic Acids Res.* 54(16), DOI: `10.1093/nar/gkag780` (CABBAGE / EMBL-EBI AMR Portal) | Reconciled multi-source bacterial genotype–phenotype database across PATRIC, NCBI Antibiogram, NDARO, NARMS, and PubMed | Standardizes AST metadata, re-interprets MIC/disk measurements under CLSI & EUCAST breakpoints, and links assemblies to AMRFinderPlus calls | Provides harmonized data views (`phenotype.parquet`, `genotype.parquet`), but `phenotype_genotype_merged.parquet` omits isolates lacking matching-subclass genes and lacks native SNP-cluster lineage splits or calibration audits |
| **Feldgarden et al. (2021)**, *Sci. Rep.* 11:12728, DOI: `10.1038/s41598-021-91456-0` (AMRFinderPlus) | Curated reference gene/mutation catalog & HMM/BLAST/point-mutation detection | High-precision *in silico* detection of AMR genes, internal stops, and point mutations | Rule-based gene presence/absence alone misses unannotated resistance mechanisms (causing Very Major Errors) and can overcall silent/truncated genes |
| **Alcock et al. (2023)**, *Nucleic Acids Res.*, DOI: `10.1093/nar/gkac920` (CARD 2023) | Antibiotic Resistance Ontology (ARO) and RGI curation | Standardized drug ontologies (`ARO_*`) and curated resistance mechanisms | Provides ontology grounding (`ARO_0000051` for tetracycline) but is not a calibrated sample-level reliability auditing pipeline |
| **Bortolaia et al. (2020)**, *J. Antimicrob. Chemother.* 75(12):3491–3500, DOI: `10.1093/jac/dkaa345` (ResFinder 4.0) | Rule-based genotype-to-phenotype resistance prediction | Demonstrates transparent species-specific marker rules for phenotype prediction | Rule tables are binary/deterministic without probability calibration, genomic OOD detection, or assembly/AST data-quality flags |
| **Moradigaravand et al. (2018)**, *PLOS Comput. Biol.*, DOI: `10.1371/journal.pcbi.1006258` | Pan-genome ML classification of *E. coli* antibiotic resistance | Showed tree/linear ML models achieve strong accuracy on large-scale *E. coli* cohorts | Emphasized predictive performance and population structure effects rather than separating Evidence vs. Reliability Audits |
| **Hicks et al. (2019)**, *PLOS Comput. Biol.*, DOI: `10.1371/journal.pcbi.1007349` | Systematic evaluation of ML-AST parameters, class imbalance, and lineage structure | Demonstrated that random splits leak clonal lineages and overestimate real-world generalization | Motivates BioResist-AI's strict `StratifiedGroupKFold` splitting on NCBI Pathogen Detection `PDS_acc` SNP clusters and isolation of unclustered isolates |
| **Nguyen et al. (2019)**, *J. Clin. Microbiol.* 57(2):e01260-18, DOI: `10.1128/JCM.01260-18` | ML-based MIC prediction from WGS k-mers | Showed ML can capture broader genomic signals beyond single-gene presence | K-mer black-box models require post-hoc interpretability and calibration validation to avoid spurious clonal/plasmid attribution |
| **Lundberg et al. (2020)**, *Nat. Mach. Intell.* 2:56–67, DOI: `10.1038/s42256-019-0138-9` (TreeSHAP) | Exact polynomial-time Shapley attribution for tree ensembles | Guarantees local accuracy and consistency for local + global feature explanations | SHAP reflects model attribution (including co-selected MDR markers like `floR`), not biological causation; requires explicit framing |
| **Niculescu-Mizil & Caruana (2005)**, *ICML*, DOI: `10.1145/1102351.1102430`; **Guo et al. (2017)**, *ICML* (PMLR 70:1321–1330) | Platt scaling, isotonic calibration, and Expected Calibration Error (ECE) | Establishes calibration diagnostics and reliability diagrams for classifier probabilities | Applied inside BioResist-AI on a cluster-disjoint validation partition (`val_calibration`) before test evaluation |

---

## 2. Honest Contribution Positioning

BioResist-AI does **not** claim to invent a new machine learning algorithm or claim "first-ever" global novelty in genomic AMR prediction. Instead, its contribution is an **integrated, transparent, evidence-aware auditing framework** that unifies:
1. **Leakage-safe cohort construction:** Joining `phenotype.parquet` and `genotype.parquet` directly (avoiding the susceptible-isolate selection bias of `phenotype_genotype_merged.parquet`) with strict NCBI Pathogen Detection `PDS_acc` SNP-cluster splitting.
2. **Baseline-anchored evaluation:** Comparing Logistic Regression and Random Forest against a prespecified functional marker rule baseline while explicitly disclosing circularity (shared AMRFinderPlus features).
3. **Strict separation of comparisons and review reasons:** Separating (A) Model vs. AST, (B) Marker vs. AST, and (C) Model vs. Marker, and independently auditing (1) Probability Uncertainty, (2) Genomic OOD, and (3) Data Quality — empirically demonstrating on held-out clusters that flagged isolates carry 6.9×–21× higher error rates than unflagged isolates.
