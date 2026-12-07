# Aavishkar 2026–27 Poster & Presentation Outline (Category 3: Pure Sciences)

**Title:** BioResist-AI: An Evidence-Aware Framework for Auditing Genomic Predictions of Antibiotic Resistance in Bacteria

## Panel 1 — Motivation & Research Gap
- Genomic ML for AMR often achieves high headline accuracy, yet fails silently on unseen bacterial lineages, truncated/unexpressed genes, and heterogeneous laboratory AST standards.
- **Core biological rules:** Detected gene != resistance proof; absent gene != susceptibility proof; SHAP != causation; genomic prediction != lab AST replacement.
- **Research Question:** Can an evidence-aware framework improve interpretability and reliability assessment of genomic AMR predictions?

## Panel 2 — Data & Lineage-Aware Design
- **Source:** EMBL-EBI AMR Portal `2026-07` (`phenotype.parquet` + `genotype.parquet` direct join = `15,702` *E. coli* isolates, avoiding `phenotype_genotype_merged.parquet` selection bias).
- **Selected Candidate (Phase 1):** Tetracycline (`ARO_0000051`) — `10,092` binary R/S units (`3,863` R, `6,229` S), `66` CLSI `I` retained separately.
- **Lineage Grouping:** NCBI Pathogen Detection `PDG000000004.6503` SNP clusters (`PDS_acc`), `StratifiedGroupKFold` (`train=2,547`, `val=847`, `test=845` across `428` unseen clusters; `5,853` unclustered isolates isolated separately).

## Panel 3 — Evidence & Reliability Audit Results
- **Held-Out Test (`n = 845`):**
  - Rule Baseline: Bal Acc `0.9736`, VME `3.64%`
  - Logistic Regression: Bal Acc `0.9803`, VME `1.68%`, ECE `0.0186`
  - Random Forest: Bal Acc `0.9821`, VME `1.12%`, ECE `0.0145`
- **Audit Validation (Key Takeaway):**
  - RF flagged isolates (`107`) vs unflagged (`738`): **7.5% vs 1.1%** error ($p = 0.000277$).
  - LR flagged isolates (`112`) vs unflagged (`733`): **11.6% vs 0.5%** error ($p < 10^{-6}$).

## Panel 4 — System Prototype & Limitations
- Offline reproducible pipeline -> Frozen Parquet/JSON artifacts -> Read-only FastAPI -> 7-module React + Three.js dashboard.
- **Limitations:** Single species (*E. coli*) and antibiotic (`tetracycline`); 58% unclustered isolates lack `PDS_acc`; shared AMRFinderPlus features prevent claiming marker review as independent biological proof.
