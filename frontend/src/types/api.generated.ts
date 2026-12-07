/* Auto-generated from FastAPI OpenAPI schema (backend/scripts/generate_ts_types.py). Do not edit manually. */

export interface CalibrationResponse {
  artifacts_ready: boolean;
  data_status: string;
  calibration?: Record<string, unknown> | null;
}

export interface HTTPValidationError {
  detail?: Array<ValidationError>;
}

export interface HealthResponse {
  status: "ok";
  read_only: true;
  artifacts_ready: boolean;
  data_status: "Experimental results" | "Awaiting experiment output";
  active_run_id?: string | null;
  disclaimer?: string;
}

export interface MetricsResponse {
  artifacts_ready: boolean;
  data_status: string;
  metrics?: Record<string, unknown> | null;
}

export interface PredictionSummaryRow {
  BioSample_ID: string;
  assembly_ID: string;
  antibiotic_ontology: string;
  split: string;
  pds_cluster?: string | null;
  has_pds_cluster: boolean;
  harmonized_label: string;
  binary_target: number;
  label_source: string;
  measurement?: string | null;
  measurement_sign?: string | null;
  measurement_units?: string | null;
  ast_standard?: string | null;
  laboratory_typing_method?: string | null;
  collection_year?: number | null;
  country?: string | null;
  geographical_region?: string | null;
  tet_markers_detected: string;
  rule_pred_functional: number;
  p_cal_lr: number;
  pred_lr: number;
  p_cal_rf: number;
  pred_rf: number;
  comp_lr_vs_ast: string;
  comp_rf_vs_ast: string;
  comp_marker_vs_ast: string;
  comp_lr_vs_marker: string;
  comp_rf_vs_marker: string;
  flag_prob_uncertain_lr: boolean;
  flag_prob_uncertain_rf: boolean;
  flag_ood_genomic: boolean;
  ood_l1_distance: number;
  flag_unknown_lineage: boolean;
  flag_data_quality: boolean;
  flag_any_review_rf: boolean;
  flag_any_review_lr: boolean;
}

export interface PredictionsPageResponse {
  artifacts_ready: boolean;
  run_id?: string | null;
  total_matching: number;
  limit: number;
  offset: number;
  items: Array<PredictionSummaryRow>;
}

export interface ReadinessResponse {
  ready: boolean;
  status: "ready" | "not_ready";
  read_only: true;
  active_run_id?: string | null;
  artifacts_dir: string;
  checks: Record<string, boolean>;
  detail?: string | null;
}

export interface ResistancePatternsResponse {
  artifacts_ready: boolean;
  run_id?: string | null;
  organism?: string | null;
  antibiotic_name?: string | null;
  antibiotic_ontology?: string | null;
  intermediate_retained_count?: number | null;
  multi_species_status?: string;
  patterns?: Record<string, unknown> | null;
}

export interface RunMetadataResponse {
  artifacts_ready: boolean;
  data_status: string;
  metadata?: Record<string, unknown> | null;
}

export interface SampleEvidenceReportResponse {
  artifacts_ready: boolean;
  run_id?: string | null;
  BioSample_ID: string;
  assembly_ID: string;
  antibiotic_ontology: string;
  split: string;
  provenance: Record<string, unknown>;
  laboratory_ast: Record<string, unknown>;
  assembly_quality: Record<string, unknown>;
  genomic_markers: Record<string, unknown>;
  predictions: Record<string, unknown>;
  three_comparisons: Record<string, string>;
  three_review_reasons: Record<string, unknown>;
  shap_explanation: Record<string, unknown>;
  scientific_disclaimers: Array<string>;
}

export interface SensitivityFeatureRow {
  feature: string;
  amr_element_symbol: string;
  cohort_prevalence: number;
  mean_delta_lr_0_to_1: number;
  mean_delta_rf_0_to_1: number;
  max_abs_delta_rf: number;
}

export interface SensitivityResponse {
  artifacts_ready: boolean;
  run_id?: string | null;
  note: string;
  global_shap_top20: Array<Record<string, unknown>>;
  controlled_feature_sensitivity: Array<SensitivityFeatureRow>;
}

export interface ValidationError {
  loc: Array<string | number>;
  msg: string;
  type: string;
  input?: unknown;
  ctx?: Record<string, unknown>;
}
