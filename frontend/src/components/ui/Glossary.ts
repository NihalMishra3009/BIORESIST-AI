export interface GlossaryEntry {
  term: string;
  short: string;
  detail: string;
}

export const SCIENTIFIC_GLOSSARY: Record<string, GlossaryEntry> = {
  "Balanced Accuracy": {
    term: "Balanced Accuracy",
    short: "The average of sensitivity and specificity.",
    detail:
      "Accounts for class imbalance between Resistant and Susceptible isolates by averaging true-positive rate (sensitivity) and true-negative rate (specificity).",
  },
  Sensitivity: {
    term: "Sensitivity (Recall)",
    short: "Proportion of truly resistant isolates correctly predicted as resistant.",
    detail: "Sensitivity = TP / (TP + FN). Complements Very Major Error (VME = 1 - Sensitivity).",
  },
  Specificity: {
    term: "Specificity",
    short: "Proportion of truly susceptible isolates correctly predicted as susceptible.",
    detail: "Specificity = TN / (TN + FP). Complements Major Error (ME = 1 - Specificity).",
  },
  MCC: {
    term: "Matthews Correlation Coefficient (MCC)",
    short: "Balanced correlation score between observed and predicted labels (-1 to +1).",
    detail:
      "Remains informative under class imbalance because it uses all four confusion-matrix cells (TP, TN, FP, FN).",
  },
  "PR-AUC": {
    term: "Precision-Recall AUC",
    short: "Area under the precision-recall curve across probability thresholds.",
    detail: "Evaluates ranking quality for identifying resistant isolates without relying on a single cutoff.",
  },
  "Brier Score": {
    term: "Brier Score",
    short: "Mean squared error between predicted probabilities and binary AST outcomes.",
    detail: "Lower is better (0.0 = perfect calibration and discrimination).",
  },
  ECE: {
    term: "Expected Calibration Error (ECE)",
    short: "Weighted average gap between predicted probability and observed resistance frequency.",
    detail: "Evaluates whether a predicted probability like 0.80 corresponds to ~80% observed resistance.",
  },
  Calibration: {
    term: "Probability Calibration",
    short: "Evaluates whether predicted probabilities correspond to observed outcome frequencies.",
    detail:
      "Fitted strictly on the cluster-disjoint validation partition (Platt sigmoid for Logistic Regression; isotonic regression for Random Forest).",
  },
  VME: {
    term: "Very Major Error (VME)",
    short: "A resistant sample incorrectly predicted as susceptible.",
    detail: "False-negative rate among laboratory-resistant isolates: FN / (TP + FN).",
  },
  ME: {
    term: "Major Error (ME)",
    short: "A susceptible sample incorrectly predicted as resistant.",
    detail: "False-positive rate among laboratory-susceptible isolates: FP / (TN + FP).",
  },
  SHAP: {
    term: "SHAP Attribution",
    short: "Explains how individual model features contributed to a prediction.",
    detail:
      "Exact Shapley values (LinearSHAP / TreeSHAP) quantify model feature attribution, NOT biological causation.",
  },
  OOD: {
    term: "Out-of-Distribution (OOD)",
    short: "Identifies samples that differ from the model's training distribution.",
    detail:
      "Measured by nearest-neighbor L1 distance in binary AMR gene space (>= 8 differing genes from Train) or rare tetracycline markers (< 3 Train occurrences).",
  },
  "Review Flag": {
    term: "Review Flag",
    short: "Indicates that a sample requires additional scrutiny.",
    detail:
      "Triggered independently by (1) Probability Uncertainty, (2) Genomic OOD, or (3) Data-Quality Concerns.",
  },
  "PDS Cluster": {
    term: "NCBI SNP Cluster (PDS_acc)",
    short: "Phylogenetic cluster of closely related E. coli / Shigella genomes.",
    detail:
      "Used in StratifiedGroupKFold so isolates from the same SNP cluster never split across training, calibration, and test sets.",
  },
};
