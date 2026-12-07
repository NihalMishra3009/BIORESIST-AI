# BioResist-AI — Scientific & Software Architecture Diagrams

## 1. Scientific Pipeline Architecture (Phases 1–6)

```mermaid
flowchart TD
    A["EMBL-EBI AMR Portal v2026-07<br/>phenotype.parquet + genotype.parquet"] --> B["Phase 1: E. coli Feasibility Audit<br/>59 candidates screened -> Tetracycline ARO_0000051 (GREEN)"]
    N["NCBI Pathogen Detection PDG000000004.6503<br/>SNP Clusters (PDS_acc)"] --> B
    Q["NCBI Datasets API v2<br/>Assembly Quality (N50, Contigs, CheckM)"] --> C
    B --> C["Phase 2: QC & Label Harmonization<br/>10,092 Binary R/S Units; 66 CLSI I Retained; 2 Conflicts Excluded"]
    C --> D["Phase 3: Traceable Feature Matrix & Baseline<br/>138 Genomic Features + Prespecified Rule Baseline"]
    D --> E["Phase 4: Lineage-Aware Splitting & Fitting<br/>StratifiedGroupKFold on PDS_acc (Train/Val/Test + Unknown-Lineage Audit)"]
    E --> F["Logistic Regression (C=0.05) + Random Forest (depth=8, 400 trees)"]
    F --> G["Phase 5A: Evidence Audit<br/>Exact LinearSHAP/TreeSHAP + Marker vs AST + Provenance"]
    F --> H["Phase 5B: Reliability Audit<br/>Platt/Isotonic Calibration + Uncertainty + Genomic OOD + DQ Flags"]
    G --> I["Phase 6: Frozen Versioned Artifacts<br/>predictions.parquet, metrics.json, shap_values.parquet, calibration.json, run_metadata.json"]
    H --> I
```

## 2. Software Architecture (Phases 7–8)

```mermaid
flowchart LR
    P["Offline Pipeline<br/>src/bioresist/*.py"] -->|Writes immutable files| ART["artifacts/runs/ecoli_tet_aro0000051_20261207/"]
    ART -->|Read-only load| API["FastAPI Backend (GET only)<br/>backend/app/main.py"]
    API -->|OpenAPI Schema| TS["Generated TypeScript Types<br/>api.generated.ts"]
    API -->|JSON over HTTP| UI["React + Vite + Tailwind + Three.js Dashboard<br/>7 Navigation Modules"]
```

## 3. Sample-Level Resistance Evidence Audit Flow

```mermaid
flowchart TD
    S["Isolate Unit: (BioSample_ID, assembly_ID, ARO_0000051)"] --> M["Calibrated ML Prediction + Rule Baseline"]
    S --> C1["Comparison A: Model vs Lab AST (VME / ME)"]
    S --> C2["Comparison B: Marker Evidence vs Lab AST"]
    S --> C3["Comparison C: Model vs Marker Evidence"]
    S --> R1["Review 1: Probability Uncertainty (Val-Frozen Band)"]
    S --> R2["Review 2: Genomic OOD (L1 Distance + Rare Markers)"]
    S --> R3["Review 3: Data Quality Flags (Missing MIC / Contigs / CheckM)"]
    C1 & C2 & C3 & R1 & R2 & R3 --> REP["Sample-Level Resistance Evidence Report"]
```
