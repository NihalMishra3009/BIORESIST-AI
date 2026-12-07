import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import App from "./App";

const mockMetrics = {
  run_id: "ecoli_tet_aro0000051_20261207",
  organism: "Escherichia coli",
  antibiotic_name: "tetracycline",
  antibiotic_ontology: "ARO_0000051",
  intermediate_retained_count: 66,
  cohort_counts: {
    raw_species_antibiotic_rows: 10844,
    clean_binary_units: 10092,
    clean_binary_resistant: 3863,
    clean_binary_susceptible: 6229,
    clean_binary_pds_clustered_units: 4239,
    clean_binary_unique_pds_clusters: 2122,
  },
  metrics_by_split: {
    test_lineage_disjoint: {
      rule_baseline: {
        n: 845, tp: 344, fp: 8, tn: 480, fn: 13,
        balanced_accuracy: 0.9736, balanced_accuracy_ci95: [0.9592, 0.9847],
        sensitivity: 0.9636, specificity: 0.9836, mcc: 0.949,
        very_major_error_rate: 0.0364, major_error_rate: 0.0164,
      },
      logistic_regression: {
        n: 845, tp: 351, fp: 11, tn: 477, fn: 6,
        balanced_accuracy: 0.9803, balanced_accuracy_ci95: [0.9693, 0.9895],
        sensitivity: 0.9832, specificity: 0.9775, mcc: 0.9589, pr_auc: 0.9854,
        very_major_error_rate: 0.0168, major_error_rate: 0.0225,
        brier_score: 0.0178, ece: 0.0186,
      },
      random_forest: {
        n: 845, tp: 353, fp: 12, tn: 476, fn: 4, ci_method: "cluster_bootstrap_1000",
        balanced_accuracy: 0.9821, balanced_accuracy_ci95: [0.9715, 0.9908],
        sensitivity: 0.9888, specificity: 0.9754, mcc: 0.9615, pr_auc: 0.9761,
        very_major_error_rate: 0.0112, major_error_rate: 0.0246,
        brier_score: 0.0175, ece: 0.0145,
      },
      comparison_b_marker_vs_ast_counts: {
        concordant_no_marker_S: 478, concordant_marker_R: 344,
        no_marker_pheno_R: 13, marker_detected_pheno_S: 10,
      },
      comparison_c_rf_vs_marker_counts: { agree_S: 480, agree_R: 352, model_R_marker_absent: 13 },
      comparison_c_lr_vs_marker_counts: { agree_S: 479, agree_R: 352, model_R_marker_absent: 10 },
    },
    unknown_lineage_audit: {
      rule_baseline: {
        n: 5853, tp: 1995, fp: 41, tn: 3739, fn: 78,
        balanced_accuracy: 0.9710, sensitivity: 0.9624, specificity: 0.9892, mcc: 0.9560,
        very_major_error_rate: 0.0376, major_error_rate: 0.0108,
      },
      logistic_regression: {
        n: 5853, tp: 2012, fp: 68, tn: 3712, fn: 61,
        balanced_accuracy: 0.9751, sensitivity: 0.9706, specificity: 0.9820, mcc: 0.9531, pr_auc: 0.9810,
        very_major_error_rate: 0.0294, major_error_rate: 0.0180,
        brier_score: 0.0211, ece: 0.0155,
      },
      random_forest: {
        n: 5853, tp: 2021, fp: 73, tn: 3707, fn: 52, ci_method: "isolate_bootstrap_1000",
        balanced_accuracy: 0.9770, sensitivity: 0.9749, specificity: 0.9807, mcc: 0.9554, pr_auc: 0.9742,
        very_major_error_rate: 0.0251, major_error_rate: 0.0193,
        brier_score: 0.0201, ece: 0.0121,
      },
      comparison_b_marker_vs_ast_counts: { concordant_no_marker_S: 3739, concordant_marker_R: 1995 },
      comparison_c_rf_vs_marker_counts: { agree_S: 3707, agree_R: 2021 },
      comparison_c_lr_vs_marker_counts: { agree_S: 3712, agree_R: 2012 },
    },
    val_calibration: {
      rule_baseline: {
        n: 847, tp: 345, fp: 10, tn: 479, fn: 13,
        balanced_accuracy: 0.9716, sensitivity: 0.9637, specificity: 0.9796, mcc: 0.9445,
        very_major_error_rate: 0.0363, major_error_rate: 0.0204,
      },
      logistic_regression: {
        n: 847, tp: 350, fp: 11, tn: 478, fn: 8,
        balanced_accuracy: 0.9809, sensitivity: 0.9777, specificity: 0.9775, mcc: 0.9540, pr_auc: 0.9870,
        very_major_error_rate: 0.0223, major_error_rate: 0.0225,
        brier_score: 0.0169, ece: 0.0120,
      },
      random_forest: {
        n: 847, tp: 352, fp: 11, tn: 478, fn: 6, ci_method: "cluster_bootstrap_1000",
        balanced_accuracy: 0.9819, sensitivity: 0.9832, specificity: 0.9775, mcc: 0.9589, pr_auc: 0.9830,
        very_major_error_rate: 0.0168, major_error_rate: 0.0225,
        brier_score: 0.0161, ece: 0.0102,
      },
    },
  },
  audit_validation: {
    test_lineage_disjoint: {
      random_forest: {
        flag_prob_uncertain: { n_flagged: 0, errors_flagged: 0, error_rate_flagged: 0, n_unflagged: 845, errors_unflagged: 16, error_rate_unflagged: 0.0189, fisher_one_sided_p: 1.0 },
        flag_ood_genomic: { n_flagged: 9, errors_flagged: 2, error_rate_flagged: 0.2222, n_unflagged: 836, errors_unflagged: 14, error_rate_unflagged: 0.0167, fisher_one_sided_p: 0.0112 },
        flag_data_quality: { n_flagged: 100, errors_flagged: 6, error_rate_flagged: 0.06, n_unflagged: 745, errors_unflagged: 10, error_rate_unflagged: 0.0134, fisher_one_sided_p: 0.007 },
        flag_any_review: { n_flagged: 107, errors_flagged: 8, error_rate_flagged: 0.0748, n_unflagged: 738, errors_unflagged: 8, error_rate_unflagged: 0.0108, fisher_one_sided_p: 0.000277 },
      },
      logistic_regression: {
        flag_any_review: { n_flagged: 112, errors_flagged: 13, error_rate_flagged: 0.1161, n_unflagged: 733, errors_unflagged: 4, error_rate_unflagged: 0.0055, fisher_one_sided_p: 0.0 },
      },
    },
    unknown_lineage_audit: {
      random_forest: {
        flag_prob_uncertain: { n_flagged: 5, errors_flagged: 1, error_rate_flagged: 0.2, n_unflagged: 5848, errors_unflagged: 124, error_rate_unflagged: 0.0212, fisher_one_sided_p: 0.10 },
        flag_ood_genomic: { n_flagged: 52, errors_flagged: 11, error_rate_flagged: 0.2115, n_unflagged: 5801, errors_unflagged: 114, error_rate_unflagged: 0.0197, fisher_one_sided_p: 0.00001 },
        flag_data_quality: { n_flagged: 590, errors_flagged: 22, error_rate_flagged: 0.0373, n_unflagged: 5263, errors_unflagged: 103, error_rate_unflagged: 0.0196, fisher_one_sided_p: 0.005 },
        flag_any_review: { n_flagged: 635, errors_flagged: 33, error_rate_flagged: 0.052, n_unflagged: 5218, errors_unflagged: 92, error_rate_unflagged: 0.0176, fisher_one_sided_p: 0.000001 },
      },
    },
  },
  global_shap_top20: [
    { feature: "amr__tet(A)", mean_abs_shap_rf_test: 0.0337, mean_abs_shap_lr_test: 0.466 },
  ],
};

const mockPredictionRow = {
  BioSample_ID: "SAMN12345678",
  assembly_ID: "GCA_000001.1",
  split: "test_lineage_disjoint",
  pds_cluster: "PDS000001.1",
  harmonized_label: "resistant",
  tet_markers_detected: "tet(A)",
  p_cal_rf: 0.972,
  p_cal_lr: 0.961,
  pred_rf: 1,
  pred_lr: 1,
  rule_pred_functional: 1,
  flag_any_review_rf: false,
  flag_ood_genomic: false,
  flag_data_quality: false,
};

const mockSampleDetail = {
  artifacts_ready: true,
  run_id: "ecoli_tet_aro0000051_20261207",
  BioSample_ID: "SAMN12345678",
  assembly_ID: "GCA_000001.1",
  split: "test_lineage_disjoint",
  laboratory_ast: {
    harmonized_label: "resistant",
    measurement_sign: ">",
    measurement: 16,
    measurement_units: "mg/L",
    laboratory_typing_method: "broth dilution",
    ast_standard: "CLSI",
    Updated_phenotype_CLSI: "Resistant",
    Updated_phenotype_EUCAST: "Resistant",
    used_ECOFF: false,
  },
  provenance: {
    pds_cluster: "PDS000001.1",
    database: "NCBI",
    collection_year: 2022,
    country: "USA",
    geographical_region: "Americas",
  },
  genomic_markers: {
    tet_markers_detected: "tet(A)",
    max_tet_coverage: 100,
    max_tet_identity: 100,
  },
  assembly_quality: {
    number_of_contigs: 42,
    contig_n50: 145000,
    checkm_completeness: 99.6,
  },
  predictions: {
    p_cal_rf: 0.972,
    p_cal_lr: 0.961,
    pred_rf: 1,
    pred_lr: 1,
    rule_pred_functional: 1,
  },
  three_comparisons: {
    model_rf_vs_ast: "Concordant Resistant",
    marker_vs_ast: "Concordant Marker & Resistant",
  },
  three_review_reasons: {
    probability_uncertainty: { flag_rf: false, flag_lr: false },
    ood_or_unseen_lineage: { flag_ood_genomic: false, ood_l1_distance: 1 },
    data_quality: { flag_data_quality: false, dq_missing_quantitative_mic: false },
  },
  shap_explanation: {
    rf_top_drivers: [{ feature: "amr__tet(A)", feature_value: 1, shap_value: 0.3412 }],
    lr_top_drivers: [{ feature: "amr__tet(A)", feature_value: 1, shap_value: 2.185 }],
  },
};

function setupReadyMocks() {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
    const u = String(url);
    if (u.includes("/api/health")) {
      return new Response(
        JSON.stringify({
          status: "ok",
          read_only: true,
          artifacts_ready: true,
          data_status: "Experimental results",
          active_run_id: "ecoli_tet_aro0000051_20261207",
        }),
      );
    }
    if (u.includes("/api/runs/latest/metadata")) {
      return new Response(
        JSON.stringify({
          artifacts_ready: true,
          data_status: "Experimental results",
          metadata: {
            run_id: "ecoli_tet_aro0000051_20261207",
            random_seed: 42,
            dataset_provenance: { release: "2026-07" },
          },
        }),
      );
    }
    if (u.includes("/api/runs/latest/metrics")) {
      return new Response(
        JSON.stringify({ artifacts_ready: true, data_status: "Experimental results", metrics: mockMetrics }),
      );
    }
    if (u.includes("/api/runs/latest/calibration")) {
      return new Response(
        JSON.stringify({
          artifacts_ready: true,
          data_status: "Experimental results",
          calibration: {
            frozen_thresholds: {
              logistic_regression: { decision_threshold: 0.44, uncertainty_low: 0.34, uncertainty_high: 0.54 },
              random_forest: { decision_threshold: 0.5, uncertainty_low: 0.4, uncertainty_high: 0.6 },
              ood: { ood_l1_distance_threshold: 8, rare_tet_marker_min_train_count: 3 },
            },
            reliability_diagrams: {
              test_lineage_disjoint: {
                rf_calibrated: [
                  { mean_predicted_prob: 0.02, fraction_positive: 0.01, count: 480 },
                  { mean_predicted_prob: 0.98, fraction_positive: 0.99, count: 365 },
                ],
                lr_calibrated: [
                  { mean_predicted_prob: 0.03, fraction_positive: 0.01, count: 480 },
                  { mean_predicted_prob: 0.97, fraction_positive: 0.98, count: 365 },
                ],
              },
              unknown_lineage_audit: {
                rf_calibrated: [
                  { mean_predicted_prob: 0.02, fraction_positive: 0.01, count: 3750 },
                  { mean_predicted_prob: 0.97, fraction_positive: 0.98, count: 2103 },
                ],
                lr_calibrated: [
                  { mean_predicted_prob: 0.03, fraction_positive: 0.01, count: 3750 },
                  { mean_predicted_prob: 0.96, fraction_positive: 0.97, count: 2103 },
                ],
              },
            },
          },
        }),
      );
    }
    if (u.includes("/api/runs/latest/sensitivity")) {
      return new Response(
        JSON.stringify({
          artifacts_ready: true,
          run_id: "ecoli_tet_aro0000051_20261207",
          note: "Controlled sensitivity reflects model behavior only.",
          global_shap_top20: mockMetrics.global_shap_top20,
          controlled_feature_sensitivity: [
            {
              feature: "amr__tet(A)",
              amr_element_symbol: "tet(A)",
              cohort_prevalence: 0.224,
              mean_delta_lr_0_to_1: 0.0628,
              mean_delta_rf_0_to_1: 0.0601,
              max_abs_delta_rf: 0.1472,
            },
          ],
        }),
      );
    }
    if (u.includes("/api/runs/latest/patterns")) {
      return new Response(
        JSON.stringify({
          artifacts_ready: true,
          run_id: "ecoli_tet_aro0000051_20261207",
          organism: "Escherichia coli",
          antibiotic_name: "tetracycline",
          antibiotic_ontology: "ARO_0000051",
          intermediate_retained_count: 66,
          multi_species_status: "Future",
          patterns: {
            by_region: [{ region: "Americas", total: 8745, resistant: 3086 }],
            by_year: [
              { year: 1999, total: 5, resistant: 2 },
              { year: 2020, total: 2008, resistant: 444 },
            ],
            by_marker_profile: [{ tet_markers_detected: "tet(A)", total: 1986, resistant: 1952 }],
            by_typing_method: [{ method: "broth dilution", total: 9130, resistant: 3588 }],
          },
        }),
      );
    }
    if (u.includes("/api/runs/latest/samples/SAMN12345678")) {
      return new Response(JSON.stringify(mockSampleDetail));
    }
    if (u.includes("/api/runs/latest/predictions")) {
      return new Response(
        JSON.stringify({
          artifacts_ready: true,
          run_id: "ecoli_tet_aro0000051_20261207",
          total_matching: 1,
          limit: 40,
          offset: 0,
          items: [mockPredictionRow],
        }),
      );
    }
    return new Response(JSON.stringify({}));
  });
}

describe("BioResist-AI Refined Scientific Research Dashboard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.sessionStorage.clear();
  });

  it("navigates all 7 sections and verifies scientific hierarchy without stale evaluation context", async () => {
    setupReadyMocks();
    render(<App />);

    expect(screen.getByText(/Investigate\. Interpret\. Audit\./i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Explore Research Platform/i }));

    await waitFor(() => {
      expect(screen.getByText(/Experimental results · ecoli_tet_aro0000051_20261207/i)).toBeInTheDocument();
    });

    // Overview specs + workflow
    expect(screen.getByText(/10,092/i)).toBeInTheDocument();
    expect(screen.getByText(/3,863/i)).toBeInTheDocument();
    expect(screen.getByText(/6,229/i)).toBeInTheDocument();
    expect(screen.getByText(/Research Audit Workflow/i)).toBeInTheDocument();
    expect(screen.getByText(/Primary Evaluation — Lineage-Disjoint Test/i)).toBeInTheDocument();

    // 1. Sample Analysis: 5-step hierarchy + conceptual 3D viewer disclaimer
    fireEvent.click(screen.getByRole("button", { name: /Sample Analysis/i }));
    expect(await screen.findByText(/Isolate-Level Resistance Evidence/i)).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: /SAMN12345678/i }));
    expect(await screen.findByText(/1\. Sample Identification/i)).toBeInTheDocument();
    expect(screen.getByText(/2\. Lab AST \(Reference Phenotype\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Conceptual E\. coli visualization — not an isolate-specific reconstruction\./i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /2\. Genomic Evidence/i }));
    expect(await screen.findByText(/Precomputed SHAP Feature Attribution \(Individual Sample\)/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /3\. Reliability/i }));
    expect(await screen.findByText(/5\. Reliability Assessment/i)).toBeInTheDocument();

    // 2. Model Performance: dataset switching must update ALL metrics, context banner, confusion matrices & calibration
    fireEvent.click(screen.getByRole("button", { name: /Model Performance/i }));
    expect(await screen.findByText(/PRIMARY HELD-OUT EVALUATION/i)).toBeInTheDocument();
    expect(screen.getByText(/98\.21%/i)).toBeInTheDocument();

    const evalSelect = screen.getByLabelText(/Evaluation partition/i);
    fireEvent.change(evalSelect, { target: { value: "unknown_lineage_audit" } });

    expect(await screen.findByText(/SECONDARY UNCLUSTERED AUDIT/i)).toBeInTheDocument();
    expect(screen.getByText(/97\.70%/i)).toBeInTheDocument();
    expect(screen.queryByText(/98\.21%/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Confusion Matrices/i }));
    expect(await screen.findByText(/Confusion counts on/i)).toBeInTheDocument();
    expect(screen.getAllByText(/n=5853/i).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: /^Calibration$/i }));
    expect(await screen.findByText(/Reliability Diagram \(Unknown-Lineage Audit, n=5853\)/i)).toBeInTheDocument();

    // 3. Genomic Evidence
    fireEvent.click(screen.getByRole("button", { name: /Genomic Evidence/i }));
    expect(await screen.findByText(/How to Read SHAP & Genomic Attribution/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Feature Sensitivity/i }));
    expect(await screen.findByText(/Controlled Feature Sensitivity/i)).toBeInTheDocument();

    // 4. Reliability Audit: dataset switch synchronizes validation cards & diagram
    fireEvent.click(screen.getByRole("button", { name: /Reliability Audit/i }));
    expect(await screen.findByText(/8\/107 \(7\.5%\)/i)).toBeInTheDocument();
    const relSelect = screen.getByLabelText(/Queue split/i);
    fireEvent.change(relSelect, { target: { value: "unknown_lineage_audit" } });
    expect(await screen.findByText(/33\/635 \(5\.2%\)/i)).toBeInTheDocument();
    expect(screen.queryByText(/8\/107 \(7\.5%\)/i)).not.toBeInTheDocument();

    // 5. Resistance Patterns: Small N badge + disabled Future button
    fireEvent.click(screen.getByRole("button", { name: /Resistance Patterns/i }));
    expect(await screen.findByText(/Dataset Scope Caveat:/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Collection Year/i }));
    expect((await screen.findAllByText(/^Small N$/i)).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: /Multi-species — Future/i })).toBeDisabled();

    // 6. About Research
    fireEvent.click(screen.getByRole("button", { name: /About Research/i }));
    expect(await screen.findByText(/Non-Clinical Intended Use Notice:/i)).toBeInTheDocument();
    expect(screen.getByText(/Research Problem & Motivation/i)).toBeInTheDocument();
  });

  it("shows Awaiting experiment output when artifacts are not ready", async () => {
    window.sessionStorage.setItem("bioresist_splash_seen", "1");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
      const u = String(url);
      if (u.includes("/api/health")) {
        return new Response(
          JSON.stringify({
            status: "ok",
            read_only: true,
            artifacts_ready: false,
            data_status: "Awaiting experiment output",
            active_run_id: null,
          }),
        );
      }
      return new Response(JSON.stringify({ artifacts_ready: false, data_status: "Awaiting experiment output" }));
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getAllByText(/Awaiting experiment output/i).length).toBeGreaterThan(0);
    });
    expect(screen.getAllByText(/Not for clinical diagnosis or treatment/i).length).toBeGreaterThan(0);
  });
});
