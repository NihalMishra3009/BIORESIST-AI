# BioResist-AI — Data Dictionary

Verified schema definitions inspected from actual downloaded datasets (`reports/phase1/data_dictionary.json`).

## 1. EMBL-EBI AMR Portal — Release `2026-07`

### 1.1 `phenotype.parquet` (1,714,486 rows; 34 columns)
Experimental antimicrobial susceptibility testing (AST) antibiograms reconciled from PATRIC, NCBI Antibiogram, NDARO, NARMS, CDC, COMPARE_ML, and CABBAGE PubMed curation.

| Column | Arrow Type | Scientific Role |
|---|---|---|
| `BioSample_ID` | `string` | INSDC BioSample accession (`SAMEA*`, `SAMN*`, `SAMD*`); part 1 of locked observation unit |
| `assembly_ID` | `string` | Genome assembly accession (`GCA_*`), nullable; part 2 of locked observation unit |
| `SRA_accession` | `string` | Sequence Read Archive run/sample accession |
| `antibiotic_ontology` | `string` | Antibiotic Resistance Ontology (`ARO_*`) identifier; part 3 of locked observation unit |
| `antibiotic_name` | `string` | Standardized antibiotic name (e.g., `tetracycline`) |
| `antibiotic_ontology_link` | `string` | CARD ARO URI |
| `resistance_phenotype` | `string` | Original reported categorical phenotype (`susceptible`, `resistant`, `intermediate`, `susceptible-dose dependent`, `non-susceptible`, or null) |
| `Updated_phenotype_CLSI` | `string` | Re-interpreted SIR phenotype under CLSI breakpoints |
| `Updated_phenotype_EUCAST` | `string` | Re-interpreted SIR phenotype under EUCAST breakpoints/ECOFF |
| `used_ECOFF` | `string` | Whether Epidemiological Cutoff (ECOFF) was used (`yes` / `no` / null) |
| `ast_standard` | `string` | Reported AST guideline (`CLSI`, `EUCAST`, `EU`, `SFM`, `CA-SFM`, `NARMS`, or null) |
| `laboratory_typing_method` | `string` | AST assay method (`broth dilution`, `disk diffusion`, `agar dilution`, `E-test`, or null) |
| `measurement` | `string` | Raw numeric MIC value or disk zone diameter |
| `measurement_sign` | `string` | Measurement censoring sign (`<=`, `==`, `>`, `=`, `>=`, `<`, or null) |
| `measurement_units` | `string` | Measurement unit (`mg/L`, `mm`, or null) |
| `platform` | `string` | Automated AST platform if reported |
| `database` | `string` | Contributing source database(s) |
| `collection_year` | `int32` | Year isolate was collected |
| `ISO_country_code` / `country` | `string` | Country of isolation |
| `geographical_region` / `geographical_subregion` | `string` | UN M49 geographical region/subregion |
| `host` / `host_age` / `host_sex` | `string` | Host metadata |
| `isolate` / `isolation_source` / `isolation_source_category` | `string` | Isolate identifier and source metadata |
| `isolation_latitude` / `isolation_longitude` | `string` | Geographic coordinates |
| `genus` / `species` / `organism` | `string` | Taxonomic strings (filtered to exact `species == 'Escherichia coli'`) |
| `AMR_associated_publications` | `string` | Linked literature citations |

### 1.2 `genotype.parquet` (1,370,205 rows; 33 columns)
*In silico* AMRFinderPlus AMR gene and point mutation detections per assembled genome.

| Column | Arrow Type | Scientific Role |
|---|---|---|
| `BioSample_ID`, `assembly_ID` | `string` | Sample and assembly identifiers matching `phenotype.parquet` |
| `genus`, `species`, `organism`, `taxon_id` | `string` / `int64` | Taxonomic metadata |
| `region`, `region_start`, `region_end`, `strand` | `string` / `int64` | Contig coordinates of detected AMR element |
| `gene_symbol` | `string` | Base gene symbol (e.g., `tetA`, `gyrA`, `ampC`) |
| `amr_element_symbol` | `string` | Specific AMRFinderPlus allele/mutation symbol (e.g., `tet(A)`, `gyrA_S83L`) |
| `element_type`, `element_subtype` | `string` | `AMR` type; subtype `AMR` (acquired gene) or `POINT` (point mutation) |
| `class`, `subclass`, `split_subclass` | `string` | Drug class and subclass hierarchy (e.g., `TETRACYCLINE`, `BETA-LACTAM`, `EFFLUX`) |
| `antibiotic_name`, `antibiotic_ontology` | `string` | Class/drug ARO mapping (often class-level, e.g., `ARO_0000032` cephalosporin) |
| `amrfinderplus_method` | `string` | Detection method (`EXACTP`, `BLASTP`, `POINTP`, `PARTIALP`, `ALLELEP`, `HMM`, `INTERNAL_STOP`, `PARTIAL_CONTIG_ENDP`) |
| `reference_sequence_coverage`, `reference_sequence_identity` | `decimal128(5, 2)` | Percent alignment coverage and sequence identity against reference |
| `annotation_tool_version`, `annotation_tool_mode` | `string` | Pipeline/tool version (`1.5.0`, `1.6.0`) |

### 1.3 `phenotype_genotype_merged.parquet` (109,338 rows; 55 columns)
Pre-joined subset linking phenotypes and genotypes on `(BioSample_ID, assembly_ID, antibiotic_ontology)`. **Phase 1 finding:** omits susceptible isolates lacking antibiotic-matching resistance genes and drugs whose genotype annotations are class-level; therefore BioResist-AI joins `phenotype.parquet` and `genotype.parquet` on `(BioSample_ID, assembly_ID)` directly.

## 2. External Provenance-Tracked Cross-Checks

### 2.1 NCBI Pathogen Detection (`PDG000000004.6503.reference_target.cluster_list.tsv`)
- `PDS_acc`: Single-linkage SNP cluster accession (Tier 1 genomic cluster for lineage-aware splitting)
- `target_acc`, `biosample_acc`, `gencoll_acc`: Pathogen Detection target, BioSample, and GenBank assembly accessions

### 2.2 NCBI Datasets API v2 (`assembly_quality.parquet`)
- `assembly_ID`, `assembly_level`, `total_sequence_length`, `number_of_contigs`, `contig_n50`, `gc_percent`, `checkm_completeness`, `checkm_contamination`, `ncbi_organism_name`, `ncbi_tax_id`
