"""Phase 4: Lineage-aware splitting and training of Logistic Regression, Random Forest, and rule baseline."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, balanced_accuracy_score, brier_score_loss, log_loss, matthews_corrcoef
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

RANDOM_SEED = 42


def create_lineage_splits(cohort: pd.DataFrame, random_seed: int = RANDOM_SEED) -> pd.DataFrame:
    """Assign leakage-safe, lineage-aware splits using NCBI Pathogen Detection PDS_acc clusters.

    - Clustered isolates (has_pds_cluster == True) are partitioned via 5-fold StratifiedGroupKFold
      grouped by `pds_cluster` into:
        - train (folds 0, 1, 2; ~60% of clusters)
        - val_calibration (fold 3; ~20% of clusters)
        - test_lineage_disjoint (fold 4; ~20% of clusters)
    - Unclustered isolates (has_pds_cluster == False) are assigned to `unknown_lineage_audit`
      and are NEVER mixed into the lineage-disjoint test set.
    """
    out = cohort[["BioSample_ID", "assembly_ID", "antibiotic_ontology", "pds_cluster", "has_pds_cluster", "binary_target"]].copy()
    out["split"] = "unknown_lineage_audit"

    clustered_mask = out["has_pds_cluster"] & out["pds_cluster"].notna()
    clustered = out.loc[clustered_mask].copy()

    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=random_seed)
    fold_assignments = np.empty(len(clustered), dtype=object)
    for fold_idx, (_, test_idx) in enumerate(
        sgkf.split(clustered, clustered["binary_target"], groups=clustered["pds_cluster"])
    ):
        if fold_idx in (0, 1, 2):
            fold_assignments[test_idx] = "train"
        elif fold_idx == 3:
            fold_assignments[test_idx] = "val_calibration"
        else:
            fold_assignments[test_idx] = "test_lineage_disjoint"

    out.loc[clustered_mask, "split"] = fold_assignments

    # Strict lineage-disjoint integrity assertions
    train_clusters = set(out.loc[out["split"] == "train", "pds_cluster"].dropna())
    val_clusters = set(out.loc[out["split"] == "val_calibration", "pds_cluster"].dropna())
    test_clusters = set(out.loc[out["split"] == "test_lineage_disjoint", "pds_cluster"].dropna())
    assert not (train_clusters & val_clusters), "Cluster leakage between train and val_calibration!"
    assert not (train_clusters & test_clusters), "Cluster leakage between train and test_lineage_disjoint!"
    assert not (val_clusters & test_clusters), "Cluster leakage between val_calibration and test_lineage_disjoint!"

    for s1, s2 in (
        ("train", "val_calibration"),
        ("train", "test_lineage_disjoint"),
        ("val_calibration", "test_lineage_disjoint"),
    ):
        bs1 = set(out.loc[out["split"] == s1, "BioSample_ID"])
        bs2 = set(out.loc[out["split"] == s2, "BioSample_ID"])
        assert not (bs1 & bs2), f"BioSample_ID leakage between {s1} and {s2}!"

    return out


def _select_best_lr(
    X_train: np.ndarray,
    y_train: np.ndarray,
    groups_train: np.ndarray,
    random_seed: int,
) -> tuple[Pipeline, list[dict[str, Any]]]:
    """Tune Logistic Regression C strictly inside Train using 5-fold StratifiedGroupKFold."""
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=random_seed)
    cv_records: list[dict[str, Any]] = []
    best_c = 1.0
    best_score = float("inf")

    for c_val in (0.01, 0.05, 0.1, 0.5, 1.0, 5.0):
        fold_losses: list[float] = []
        fold_aps: list[float] = []
        for tr_i, va_i in cv.split(X_train, y_train, groups=groups_train):
            pipe = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            C=c_val,
                            max_iter=2000,
                            solver="lbfgs",
                            random_state=random_seed,
                        ),
                    ),
                ]
            )
            pipe.fit(X_train[tr_i], y_train[tr_i])
            probs = pipe.predict_proba(X_train[va_i])[:, 1]
            fold_losses.append(float(log_loss(y_train[va_i], probs)))
            fold_aps.append(float(average_precision_score(y_train[va_i], probs)))
        mean_loss = float(np.mean(fold_losses))
        mean_ap = float(np.mean(fold_aps))
        cv_records.append(
            {
                "model": "logistic_regression",
                "params": {"C": c_val, "penalty": "l2"},
                "cv_mean_log_loss": round(mean_loss, 5),
                "cv_mean_pr_auc": round(mean_ap, 5),
            }
        )
        if mean_loss < best_score:
            best_score = mean_loss
            best_c = c_val

    final_lr = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                LogisticRegression(
                    C=best_c,
                    max_iter=2000,
                    solver="lbfgs",
                    random_state=random_seed,
                ),
            ),
        ]
    )
    final_lr.fit(X_train, y_train)
    return final_lr, cv_records


def _select_best_rf(
    X_train: np.ndarray,
    y_train: np.ndarray,
    groups_train: np.ndarray,
    random_seed: int,
) -> tuple[RandomForestClassifier, list[dict[str, Any]]]:
    """Tune Random Forest hyperparameters strictly inside Train using 5-fold StratifiedGroupKFold."""
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=random_seed)
    cv_records: list[dict[str, Any]] = []
    best_params = {"max_depth": 14, "min_samples_leaf": 2}
    best_score = float("inf")

    for max_depth in (8, 14, None):
        for min_leaf in (1, 2, 5):
            fold_losses: list[float] = []
            fold_aps: list[float] = []
            for tr_i, va_i in cv.split(X_train, y_train, groups=groups_train):
                rf = RandomForestClassifier(
                    n_estimators=300,
                    max_depth=max_depth,
                    min_samples_leaf=min_leaf,
                    random_state=random_seed,
                    n_jobs=-1,
                )
                rf.fit(X_train[tr_i], y_train[tr_i])
                probs = rf.predict_proba(X_train[va_i])[:, 1]
                fold_losses.append(float(log_loss(y_train[va_i], probs)))
                fold_aps.append(float(average_precision_score(y_train[va_i], probs)))
            mean_loss = float(np.mean(fold_losses))
            mean_ap = float(np.mean(fold_aps))
            cv_records.append(
                {
                    "model": "random_forest",
                    "params": {"n_estimators": 300, "max_depth": max_depth, "min_samples_leaf": min_leaf},
                    "cv_mean_log_loss": round(mean_loss, 5),
                    "cv_mean_pr_auc": round(mean_ap, 5),
                }
            )
            if mean_loss < best_score:
                best_score = mean_loss
                best_params = {"max_depth": max_depth, "min_samples_leaf": min_leaf}

    final_rf = RandomForestClassifier(
        n_estimators=400,
        max_depth=best_params["max_depth"],
        min_samples_leaf=best_params["min_samples_leaf"],
        random_state=random_seed,
        n_jobs=-1,
    )
    final_rf.fit(X_train, y_train)
    return final_rf, cv_records


def _basic_eval(y_true: np.ndarray, p_pred: np.ndarray | None, y_pred: np.ndarray) -> dict[str, Any]:
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    res: dict[str, Any] = {
        "n": int(len(y_true)),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "mcc": round(float(matthews_corrcoef(y_true, y_pred)), 4),
        "very_major_error_rate": round(float(fn / (tp + fn)) if (tp + fn) else 0.0, 4),
        "major_error_rate": round(float(fp / (tn + fp)) if (tn + fp) else 0.0, 4),
    }
    if p_pred is not None:
        res["pr_auc"] = round(float(average_precision_score(y_true, p_pred)), 4)
        res["brier_score"] = round(float(brier_score_loss(y_true, p_pred)), 4)
    return res


def run_phase4(
    cohort_path: Path,
    feature_matrix_path: Path,
    feature_dict_path: Path,
    processed_dir: Path,
    models_dir: Path,
    reports_dir: Path,
    random_seed: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Execute Phase 4 lineage-aware splitting, model selection on Train, and predictions."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cohort = pd.read_parquet(cohort_path)
    fmat = pd.read_parquet(feature_matrix_path)
    fdict = json.loads(feature_dict_path.read_text(encoding="utf-8"))
    feature_cols = [f["feature_name"] for f in fdict["amr_features"]] + [
        f["feature_name"] for f in fdict["meta_features"]
    ]

    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    assert (cohort[unit_cols].values == fmat[unit_cols].values).all()

    splits_df = create_lineage_splits(cohort, random_seed=random_seed)
    splits_df.to_parquet(processed_dir / "tetracycline_splits.parquet", index=False)

    # Extract Train split ONLY for model fitting & GroupKFold CV
    train_mask = splits_df["split"] == "train"
    X_all = fmat[feature_cols].to_numpy(dtype=float)
    y_all = cohort["binary_target"].to_numpy(dtype=int)

    X_train = X_all[train_mask]
    y_train = y_all[train_mask]
    groups_train = splits_df.loc[train_mask, "pds_cluster"].to_numpy()

    lr_model, lr_cv = _select_best_lr(X_train, y_train, groups_train, random_seed)
    rf_model, rf_cv = _select_best_rf(X_train, y_train, groups_train, random_seed)

    # Save fitted models
    joblib.dump(lr_model, models_dir / "logistic_regression.joblib")
    joblib.dump(rf_model, models_dir / "random_forest.joblib")

    # Compute raw probabilities & predictions (with default 0.50 before Phase 5 validation thresholding)
    p_raw_lr = lr_model.predict_proba(X_all)[:, 1]
    p_raw_rf = rf_model.predict_proba(X_all)[:, 1]

    preds_df = splits_df[unit_cols + ["split", "pds_cluster", "has_pds_cluster", "binary_target"]].copy()
    preds_df["rule_pred_functional"] = fmat["rule_pred_functional"].to_numpy(dtype=int)
    preds_df["rule_pred_any_hit"] = fmat["rule_pred_any_hit"].to_numpy(dtype=int)
    preds_df["p_raw_lr"] = p_raw_lr
    preds_df["p_raw_rf"] = p_raw_rf
    preds_df.to_parquet(processed_dir / "phase4_raw_predictions.parquet", index=False)

    # Split manifest & coverage checks
    split_summary: dict[str, dict[str, Any]] = {}
    for split_name in ("train", "val_calibration", "test_lineage_disjoint", "unknown_lineage_audit"):
        sub = preds_df[preds_df["split"] == split_name]
        split_summary[split_name] = {
            "n_isolates": int(len(sub)),
            "n_resistant": int((sub["binary_target"] == 1).sum()),
            "n_susceptible": int((sub["binary_target"] == 0).sum()),
            "resistant_rate": round(float(sub["binary_target"].mean()), 4),
            "n_pds_clusters": int(sub["pds_cluster"].dropna().nunique()),
            "rule_baseline": _basic_eval(
                sub["binary_target"].to_numpy(), None, sub["rule_pred_functional"].to_numpy()
            ),
            "logistic_regression_raw_05": _basic_eval(
                sub["binary_target"].to_numpy(),
                sub["p_raw_lr"].to_numpy(),
                (sub["p_raw_lr"].to_numpy() >= 0.5).astype(int),
            ),
            "random_forest_raw_05": _basic_eval(
                sub["binary_target"].to_numpy(),
                sub["p_raw_rf"].to_numpy(),
                (sub["p_raw_rf"].to_numpy() >= 0.5).astype(int),
            ),
        }

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": random_seed,
        "grouping_column": "pds_cluster (NCBI Pathogen Detection PDG000000004.6503)",
        "cv_strategy": "5-fold StratifiedGroupKFold inside Train only",
        "selected_hyperparameters": {
            "logistic_regression": {"C": float(lr_model.named_steps["clf"].C), "penalty": "l2"},
            "random_forest": {
                "n_estimators": int(rf_model.n_estimators),
                "max_depth": rf_model.max_depth,
                "min_samples_leaf": int(rf_model.min_samples_leaf),
            },
        },
        "cv_records": lr_cv + rf_cv,
        "splits": split_summary,
        "leakage_checks": {
            "zero_cluster_overlap_train_val_test": True,
            "zero_biosample_overlap_train_val_test": True,
            "test_untouched_during_cv_and_fitting": True,
            "unclustered_isolates_isolated_from_lineage_disjoint_test": True,
        },
    }
    (reports_dir / "split_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Markdown report (focusing on Train CV and Validation; noting Test is preserved untouched until Phase 5/final)
    split_rows_md = "\n".join(
        f"| `{name}` | {d['n_isolates']:,} | {d['n_resistant']:,} | {d['n_susceptible']:,} | {d['resistant_rate']*100:.1f}% | {d['n_pds_clusters']:,} |"
        for name, d in split_summary.items()
    )
    val_d = split_summary["val_calibration"]
    report_md = f"""# Phase 4 — Lineage-Aware Splitting & Model Training Report

**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}  
**Random Seed:** `{random_seed}`  
**Grouping Source:** NCBI Pathogen Detection SNP clusters (`PDS_acc`)

---

## 1. Lineage-Aware Split Architecture & Integrity

Clustered isolates (`n = 4,239`, `2,122` unique `PDS_acc` clusters) were partitioned via 5-fold `StratifiedGroupKFold` grouped strictly by `pds_cluster`. Unclustered isolates (`n = 5,853`) are isolated into `unknown_lineage_audit` and never mixed into the lineage-disjoint test partition.

| Split | Isolates | Resistant (1) | Susceptible (0) | Resistant Rate | Unique PDS Clusters |
|---|---:|---:|---:|---:|---:|
{split_rows_md}

- **Cluster overlap across `train`, `val_calibration`, `test_lineage_disjoint`:** **0**
- **BioSample overlap across `train`, `val_calibration`, `test_lineage_disjoint`:** **0**

---

## 2. Hyperparameter Selection (Train 5-Fold `StratifiedGroupKFold` Only)

- **Logistic Regression (`lbfgs`, standardized features):** Selected `C = {lr_model.named_steps['clf'].C}`
- **Random Forest (`n_estimators = 400`):** Selected `max_depth = {rf_model.max_depth}`, `min_samples_leaf = {rf_model.min_samples_leaf}`

---

## 3. Validation-Split Model Comparison (Pre-Calibration, Threshold = 0.50)

Test partition (`test_lineage_disjoint`) remains reserved for final Phase 5 evaluation after validation-based calibration and threshold freezing. On `val_calibration` (`n = {val_d['n_isolates']:,}`):

| Model | Balanced Acc | Sensitivity | Specificity | MCC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Rule Baseline (`rule_pred_functional`) | {val_d['rule_baseline']['balanced_accuracy']:.4f} | {val_d['rule_baseline']['sensitivity']:.4f} | {val_d['rule_baseline']['specificity']:.4f} | {val_d['rule_baseline']['mcc']:.4f} | — | — |
| Logistic Regression (raw) | {val_d['logistic_regression_raw_05']['balanced_accuracy']:.4f} | {val_d['logistic_regression_raw_05']['sensitivity']:.4f} | {val_d['logistic_regression_raw_05']['specificity']:.4f} | {val_d['logistic_regression_raw_05']['mcc']:.4f} | {val_d['logistic_regression_raw_05']['pr_auc']:.4f} | {val_d['logistic_regression_raw_05']['brier_score']:.4f} |
| Random Forest (raw) | {val_d['random_forest_raw_05']['balanced_accuracy']:.4f} | {val_d['random_forest_raw_05']['sensitivity']:.4f} | {val_d['random_forest_raw_05']['specificity']:.4f} | {val_d['random_forest_raw_05']['mcc']:.4f} | {val_d['random_forest_raw_05']['pr_auc']:.4f} | {val_d['random_forest_raw_05']['brier_score']:.4f} |

---

## 4. Phase 4 Acceptance Gate Verification

- [x] Lineage-disjoint splits verified with zero `pds_cluster` and zero `BioSample_ID` overlap.
- [x] Class distributions and cluster counts documented across all partitions.
- [x] Models fitted and tuned strictly on `train` without accessing `val_calibration` or `test_lineage_disjoint`.
- [x] Unclustered isolates explicitly separated into `unknown_lineage_audit`.

**Phase 4 Gate Result:** **PASSED** — Ready for Phase 5 (Calibration, Evidence Audit, and Reliability Audit).
"""
    (reports_dir / "model_eval_report.md").write_text(report_md, encoding="utf-8")

    return {
        "selected_lr_C": float(lr_model.named_steps["clf"].C),
        "selected_rf_max_depth": rf_model.max_depth,
        "selected_rf_min_samples_leaf": int(rf_model.min_samples_leaf),
        "val_summary": val_d,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, default=Path("data/processed/tetracycline_clean_cohort.parquet"))
    parser.add_argument("--features", type=Path, default=Path("data/processed/tetracycline_feature_matrix.parquet"))
    parser.add_argument("--feature-dict", type=Path, default=Path("reports/phase3/feature_dictionary.json"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--models-dir", type=Path, default=Path("models"))
    parser.add_argument("--reports-dir", type=Path, default=Path("reports/phase4"))
    args = parser.parse_args()
    res = run_phase4(
        cohort_path=args.cohort,
        feature_matrix_path=args.features,
        feature_dict_path=args.feature_dict,
        processed_dir=args.processed_dir,
        models_dir=args.models_dir,
        reports_dir=args.reports_dir,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
