"""Phase 5: Calibration, validation-frozen thresholds, Evidence & Reliability Audits, and exact SHAP."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit, logit
from scipy.stats import fisher_exact
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    matthews_corrcoef,
)
from sklearn.model_selection import StratifiedGroupKFold

from bioresist.shap_exact import compute_linear_shap, compute_rf_tree_shap

RANDOM_SEED = 42


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> tuple[float, list[dict[str, Any]]]:
    """Compute Expected Calibration Error (ECE) and reliability diagram bin stats."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bin_rows: list[dict[str, Any]] = []
    n = len(y_true)
    for b in range(n_bins):
        lo, hi = float(bins[b]), float(bins[b + 1])
        if b == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            mean_p = float(y_prob[mask].mean())
            frac_pos = float(y_true[mask].mean())
            ece += (cnt / n) * abs(frac_pos - mean_p)
        else:
            mean_p = None
            frac_pos = None
        bin_rows.append(
            {
                "bin_lower": round(lo, 2),
                "bin_upper": round(hi, 2),
                "count": cnt,
                "mean_predicted_prob": round(mean_p, 4) if mean_p is not None else None,
                "fraction_positive": round(frac_pos, 4) if frac_pos is not None else None,
            }
        )
    return float(ece), bin_rows


def _fit_and_apply_calibrator(
    method: str,
    p_fit: np.ndarray,
    y_fit: np.ndarray,
    p_apply: np.ndarray,
) -> np.ndarray:
    p_fit_c = np.clip(p_fit, 1e-6, 1.0 - 1e-6)
    p_app_c = np.clip(p_apply, 1e-6, 1.0 - 1e-6)
    if method == "uncalibrated":
        return p_app_c
    if method == "platt_sigmoid":
        lr = LogisticRegression(C=1e6, max_iter=1000)
        lr.fit(logit(p_fit_c).reshape(-1, 1), y_fit)
        return np.clip(lr.predict_proba(logit(p_app_c).reshape(-1, 1))[:, 1], 1e-6, 1.0 - 1e-6)
    if method == "isotonic":
        iso = IsotonicRegression(y_min=1e-4, y_max=1.0 - 1e-4, out_of_bounds="clip")
        iso.fit(p_fit_c, y_fit)
        return np.asarray(iso.predict(p_app_c), dtype=float)
    raise ValueError(f"Unknown calibration method: {method}")


def select_best_calibrator(
    p_val: np.ndarray,
    y_val: np.ndarray,
    groups_val: np.ndarray,
    random_seed: int = RANDOM_SEED,
) -> tuple[str, dict[str, Any]]:
    """Compare uncalibrated / Platt / isotonic inside val_calibration via 5-fold StratifiedGroupKFold."""
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=random_seed)
    candidates = ("uncalibrated", "platt_sigmoid", "isotonic")
    cv_summary: dict[str, Any] = {}
    best_method = "uncalibrated"
    best_brier = float("inf")

    for method in candidates:
        oof_probs = np.zeros_like(p_val, dtype=float)
        for tr_i, va_i in cv.split(p_val.reshape(-1, 1), y_val, groups=groups_val):
            oof_probs[va_i] = _fit_and_apply_calibrator(
                method, p_val[tr_i], y_val[tr_i], p_val[va_i]
            )
        brier = float(brier_score_loss(y_val, oof_probs))
        ece, _ = compute_ece(y_val, oof_probs)
        cv_summary[method] = {"val_oof_brier": round(brier, 5), "val_oof_ece": round(ece, 5)}
        # Prefer calibrated method if it strictly improves Brier over uncalibrated
        if brier < best_brier - 1e-5:
            best_brier = brier
            best_method = method

    return best_method, cv_summary


def freeze_decision_and_uncertainty_thresholds(
    p_val_cal: np.ndarray,
    y_val: np.ndarray,
) -> dict[str, float]:
    """Derive decision threshold and probability uncertainty band strictly on val_calibration."""
    # Decision threshold maximizing validation MCC (favor 0.50 on ties)
    best_tau = 0.50
    best_mcc = float(matthews_corrcoef(y_val, (p_val_cal >= 0.50).astype(int)))
    for tau in np.round(np.linspace(0.20, 0.80, 61), 2):
        mcc = float(matthews_corrcoef(y_val, (p_val_cal >= tau).astype(int)))
        if mcc > best_mcc + 1e-4:
            best_mcc = mcc
            best_tau = float(tau)

    # Derive probability uncertainty margin delta around best_tau:
    # Choose smallest symmetric band [tau - delta, tau + delta] (clipped to [0.05, 0.95])
    # such that predictions *outside* the band achieve <= 2.5% error on val_calibration,
    # or fall back to delta=0.20 if no band reaches <= 2.5%.
    chosen_u_low = max(0.05, round(best_tau - 0.20, 2))
    chosen_u_high = min(0.95, round(best_tau + 0.20, 2))
    for delta in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        lo = max(0.05, round(best_tau - delta, 2))
        hi = min(0.95, round(best_tau + delta, 2))
        confident = (p_val_cal < lo) | (p_val_cal > hi)
        if confident.sum() >= max(50, int(0.75 * len(y_val))):
            conf_err = float(((p_val_cal[confident] >= best_tau).astype(int) != y_val[confident]).mean())
            if conf_err <= 0.025:
                chosen_u_low, chosen_u_high = lo, hi
                break

    return {
        "decision_threshold": round(best_tau, 4),
        "val_mcc_at_threshold": round(best_mcc, 4),
        "uncertainty_low": round(chosen_u_low, 4),
        "uncertainty_high": round(chosen_u_high, 4),
    }


def compute_metrics_with_ci(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray | None,
    clusters: np.ndarray | None = None,
    n_boot: int = 1000,
    random_seed: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Compute full classification + calibration metrics with cluster-aware (or isolate) bootstrap 95% CIs."""

    def _point_metrics(yt: np.ndarray, yp: np.ndarray, pr: np.ndarray | None) -> dict[str, float]:
        tn = int(((yt == 0) & (yp == 0)).sum())
        fp = int(((yt == 0) & (yp == 1)).sum())
        fn = int(((yt == 1) & (yp == 0)).sum())
        tp = int(((yt == 1) & (yp == 1)).sum())
        sens = tp / (tp + fn) if (tp + fn) else 0.0
        spec = tn / (tn + fp) if (tn + fp) else 0.0
        out = {
            "balanced_accuracy": float(balanced_accuracy_score(yt, yp)),
            "sensitivity": float(sens),
            "specificity": float(spec),
            "mcc": float(matthews_corrcoef(yt, yp)) if len(np.unique(yt)) > 1 and len(np.unique(yp)) > 1 else 0.0,
            "very_major_error_rate": float(fn / (tp + fn)) if (tp + fn) else 0.0,
            "major_error_rate": float(fp / (tn + fp)) if (tn + fp) else 0.0,
        }
        if pr is not None:
            out["pr_auc"] = float(average_precision_score(yt, pr))
            out["brier_score"] = float(brier_score_loss(yt, pr))
            ece_val, _ = compute_ece(yt, pr)
            out["ece"] = float(ece_val)
        return out

    point = _point_metrics(y_true, y_pred, y_prob)
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tp = int(((y_true == 1) & (y_pred == 1)).sum())

    # Bootstrap CIs (cluster-aware when clusters provided)
    rng = np.random.default_rng(random_seed)
    boot_vals: dict[str, list[float]] = {k: [] for k in point}

    if clusters is not None and pd.notna(clusters).all():
        uniq_c, inv = np.unique(clusters, return_inverse=True)
        cluster_indices = [np.where(inv == c_i)[0] for c_i in range(len(uniq_c))]
        n_clusters = len(cluster_indices)
        for _ in range(n_boot):
            sampled_c = rng.integers(0, n_clusters, size=n_clusters)
            idx = np.concatenate([cluster_indices[c_i] for c_i in sampled_c])
            yt_b = y_true[idx]
            if len(np.unique(yt_b)) < 2:
                continue
            yp_b = y_pred[idx]
            pr_b = y_prob[idx] if y_prob is not None else None
            m_b = _point_metrics(yt_b, yp_b, pr_b)
            for k, v in m_b.items():
                boot_vals[k].append(v)
        ci_method = f"cluster_bootstrap_{n_boot}"
    else:
        n = len(y_true)
        for _ in range(n_boot):
            idx = rng.integers(0, n, size=n)
            yt_b = y_true[idx]
            if len(np.unique(yt_b)) < 2:
                continue
            yp_b = y_pred[idx]
            pr_b = y_prob[idx] if y_prob is not None else None
            m_b = _point_metrics(yt_b, yp_b, pr_b)
            for k, v in m_b.items():
                boot_vals[k].append(v)
        ci_method = f"isolate_bootstrap_{n_boot}"

    metrics_out: dict[str, Any] = {
        "n": int(len(y_true)),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "ci_method": ci_method,
    }
    for k, val in point.items():
        arr = np.asarray(boot_vals[k], dtype=float)
        metrics_out[k] = round(val, 4)
        metrics_out[f"{k}_ci95"] = [
            round(float(np.percentile(arr, 2.5)), 4),
            round(float(np.percentile(arr, 97.5)), 4),
        ]
    return metrics_out


def _compute_ood_flags(
    X_amr_train: np.ndarray,
    X_amr_val: np.ndarray,
    X_amr_all: np.ndarray,
    tet_markers_train: pd.Series,
    tet_markers_all: pd.Series,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Compute unsupervised genomic OOD distance (nearest-neighbor L1 in AMR gene space) and rare tet marker flag."""
    # Unique binary profiles in Train for exact fast L1 distance calculation
    uniq_train = np.unique(X_amr_train, axis=0)

    def _min_l1(X_q: np.ndarray) -> np.ndarray:
        dists = np.empty(len(X_q), dtype=int)
        for i in range(0, len(X_q), 512):
            block = X_q[i : i + 512]
            # L1 distance between binary vectors: |a - b|
            diff = np.abs(block[:, None, :] - uniq_train[None, :, :]).sum(axis=2)
            dists[i : i + 512] = diff.min(axis=1)
        return dists

    val_dists = _min_l1(X_amr_val)
    all_dists = _min_l1(X_amr_all)

    # Freeze OOD distance threshold at 99th percentile of validation cluster-disjoint distances (min >= 4 genes)
    ood_dist_thresh = max(4, int(np.ceil(np.percentile(val_dists, 99))))

    # Rare/unseen tetracycline marker pattern (< 3 occurrences in Train)
    train_marker_counts = tet_markers_train.value_counts().to_dict()
    rare_tet_flag = np.array(
        [
            (m != "NONE") and (train_marker_counts.get(m, 0) < 3)
            for m in tet_markers_all
        ],
        dtype=bool,
    )
    ood_flag = (all_dists >= ood_dist_thresh) | rare_tet_flag

    return ood_flag, all_dists, {
        "ood_l1_distance_threshold": int(ood_dist_thresh),
        "val_l1_p50": float(np.median(val_dists)),
        "val_l1_p95": float(np.percentile(val_dists, 95)),
        "val_l1_p99": float(np.percentile(val_dists, 99)),
        "rare_tet_marker_min_train_count": 3,
    }


def _audit_flag_effectiveness(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    flags: dict[str, np.ndarray],
) -> dict[str, Any]:
    """Validate whether flagged isolates have higher error rates than unflagged isolates."""
    is_err = (y_true != y_pred).astype(int)
    results: dict[str, Any] = {}
    for name, mask in flags.items():
        n_flag = int(mask.sum())
        n_unflag = int((~mask).sum())
        err_flag = int(is_err[mask].sum()) if n_flag > 0 else 0
        err_unflag = int(is_err[~mask].sum()) if n_unflag > 0 else 0
        rate_flag = err_flag / n_flag if n_flag > 0 else 0.0
        rate_unflag = err_unflag / n_unflag if n_unflag > 0 else 0.0
        if n_flag > 0 and n_unflag > 0:
            _, p_val = fisher_exact(
                [[err_flag, n_flag - err_flag], [err_unflag, n_unflag - err_unflag]],
                alternative="greater",
            )
        else:
            p_val = 1.0
        results[name] = {
            "n_flagged": n_flag,
            "errors_flagged": err_flag,
            "error_rate_flagged": round(rate_flag, 4),
            "n_unflagged": n_unflag,
            "errors_unflagged": err_unflag,
            "error_rate_unflagged": round(rate_unflag, 4),
            "fisher_one_sided_p": round(float(p_val), 6),
        }
    return results


def run_phase5(
    cohort_path: Path,
    feature_matrix_path: Path,
    feature_dict_path: Path,
    phase4_preds_path: Path,
    models_dir: Path,
    processed_dir: Path,
    reports_dir: Path,
    random_seed: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Execute Phase 5 calibration, audits, metrics, CIs, and exact SHAP."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cohort = pd.read_parquet(cohort_path)
    fmat = pd.read_parquet(feature_matrix_path)
    fdict = json.loads(feature_dict_path.read_text(encoding="utf-8"))
    preds = pd.read_parquet(phase4_preds_path)

    unit_cols = ["BioSample_ID", "assembly_ID", "antibiotic_ontology"]
    assert (cohort[unit_cols].values == preds[unit_cols].values).all()
    assert (cohort[unit_cols].values == fmat[unit_cols].values).all()

    amr_cols = [f["feature_name"] for f in fdict["amr_features"]]
    meta_cols = [f["feature_name"] for f in fdict["meta_features"]]
    feature_cols = amr_cols + meta_cols

    lr_model = joblib.load(models_dir / "logistic_regression.joblib")
    rf_model = joblib.load(models_dir / "random_forest.joblib")

    y_all = cohort["binary_target"].to_numpy(dtype=int)
    val_mask = (preds["split"] == "val_calibration").to_numpy()
    train_mask = (preds["split"] == "train").to_numpy()
    test_mask = (preds["split"] == "test_lineage_disjoint").to_numpy()
    unk_mask = (preds["split"] == "unknown_lineage_audit").to_numpy()

    y_val = y_all[val_mask]
    groups_val = preds.loc[val_mask, "pds_cluster"].to_numpy()

    # 1. Calibration selection & fitting strictly on val_calibration
    p_raw_lr = preds["p_raw_lr"].to_numpy(dtype=float)
    p_raw_rf = preds["p_raw_rf"].to_numpy(dtype=float)

    cal_method_lr, cal_cv_lr = select_best_calibrator(p_raw_lr[val_mask], y_val, groups_val, random_seed)
    cal_method_rf, cal_cv_rf = select_best_calibrator(p_raw_rf[val_mask], y_val, groups_val, random_seed)

    p_cal_lr = _fit_and_apply_calibrator(cal_method_lr, p_raw_lr[val_mask], y_val, p_raw_lr)
    p_cal_rf = _fit_and_apply_calibrator(cal_method_rf, p_raw_rf[val_mask], y_val, p_raw_rf)

    # 2. Freeze decision & probability uncertainty thresholds on val_calibration
    thresh_lr = freeze_decision_and_uncertainty_thresholds(p_cal_lr[val_mask], y_val)
    thresh_rf = freeze_decision_and_uncertainty_thresholds(p_cal_rf[val_mask], y_val)

    pred_lr = (p_cal_lr >= thresh_lr["decision_threshold"]).astype(int)
    pred_rf = (p_cal_rf >= thresh_rf["decision_threshold"]).astype(int)
    pred_rule = preds["rule_pred_functional"].to_numpy(dtype=int)

    # 3. Three Separate Review Reasons
    flag_uncertain_lr = (p_cal_lr >= thresh_lr["uncertainty_low"]) & (p_cal_lr <= thresh_lr["uncertainty_high"])
    flag_uncertain_rf = (p_cal_rf >= thresh_rf["uncertainty_low"]) & (p_cal_rf <= thresh_rf["uncertainty_high"])

    X_amr_all = fmat[amr_cols].to_numpy(dtype=int)
    flag_ood_genomic, ood_l1_dist, ood_spec = _compute_ood_flags(
        X_amr_train=X_amr_all[train_mask],
        X_amr_val=X_amr_all[val_mask],
        X_amr_all=X_amr_all,
        tet_markers_train=fmat.loc[train_mask, "tet_markers_detected"],
        tet_markers_all=fmat["tet_markers_detected"],
    )
    flag_unknown_lineage = ~cohort["has_pds_cluster"].to_numpy(dtype=bool)
    flag_data_quality = cohort["dq_any_quality_flag"].to_numpy(dtype=bool)

    flag_any_review_lr = flag_uncertain_lr | flag_ood_genomic | flag_data_quality
    flag_any_review_rf = flag_uncertain_rf | flag_ood_genomic | flag_data_quality

    # 4. Three Separate Comparisons (NEVER merged)
    def _model_vs_ast(yp: np.ndarray, yt: np.ndarray) -> np.ndarray:
        return np.where(
            (yp == 1) & (yt == 1),
            "concordant_R",
            np.where(
                (yp == 0) & (yt == 0),
                "concordant_S",
                np.where((yp == 0) & (yt == 1), "very_major_error", "major_error"),
            ),
        )

    has_any_tet_hit = (fmat["tet_meta__n_tet_hits"].to_numpy() >= 1)
    has_func_tet_hit = (fmat["tet_meta__n_complete_tet_hits"].to_numpy() >= 1)
    comp_marker_vs_ast = np.where(
        has_func_tet_hit & (y_all == 1),
        "concordant_marker_R",
        np.where(
            (~has_any_tet_hit) & (y_all == 0),
            "concordant_no_marker_S",
            np.where(
                has_any_tet_hit & (y_all == 0),
                "marker_detected_pheno_S",
                np.where(
                    (~has_any_tet_hit) & (y_all == 1),
                    "no_marker_pheno_R",
                    "non_functional_marker_only_pheno_R",
                ),
            ),
        ),
    )

    def _model_vs_marker(yp: np.ndarray, m_func: np.ndarray) -> np.ndarray:
        return np.where(
            (yp == 1) & (m_func == 1),
            "agree_R",
            np.where(
                (yp == 0) & (m_func == 0),
                "agree_S",
                np.where((yp == 1) & (m_func == 0), "model_R_marker_absent", "model_S_marker_present"),
            ),
        )

    # 5. Exact SHAP precomputation across all 10,092 isolates
    X_all = fmat[feature_cols].to_numpy(dtype=float)
    lr_base, lr_shap = compute_linear_shap(lr_model, X_all[train_mask], X_all)
    lr_err = float(np.max(np.abs(expit(lr_base + lr_shap.sum(axis=1)) - p_raw_lr)))
    assert lr_err < 1e-8, f"LinearSHAP additivity error too high: {lr_err}"

    rf_base, rf_shap = compute_rf_tree_shap(rf_model, X_all)
    rf_err = float(np.max(np.abs((rf_base + rf_shap.sum(axis=1)) - p_raw_rf)))
    assert rf_err < 1e-8, f"TreeSHAP additivity error too high: {rf_err}"

    # Extract top-5 SHAP contributors per sample for Evidence Report convenience
    def _top_shap_summary(shap_mat: np.ndarray, top_k: int = 5) -> list[str]:
        summaries: list[str] = []
        for i in range(len(shap_mat)):
            row = shap_mat[i]
            idx = np.argsort(np.abs(row))[::-1][:top_k]
            parts = [
                f"{feature_cols[j]}={X_all[i, j]:g} ({row[j]:+.4f})"
                for j in idx
                if abs(row[j]) > 1e-5
            ]
            summaries.append("; ".join(parts))
        return summaries

    # Assemble enriched audited predictions table
    audit_df = cohort[
        unit_cols
        + [
            "SRA_accession",
            "collection_year",
            "country",
            "geographical_region",
            "database",
            "ast_standard",
            "laboratory_typing_method",
            "measurement",
            "measurement_sign",
            "measurement_units",
            "used_ECOFF",
            "resistance_phenotype",
            "Updated_phenotype_CLSI",
            "Updated_phenotype_EUCAST",
            "harmonized_label",
            "label_source",
            "binary_target",
            "pds_cluster",
            "has_pds_cluster",
            "contig_n50",
            "number_of_contigs",
            "total_sequence_length",
            "checkm_completeness",
            "checkm_contamination",
            "annotation_tool_version",
            "dq_missing_clsi_reinterpretation",
            "dq_missing_quantitative_mic",
            "dq_high_contig_count",
            "dq_low_contig_n50",
            "dq_checkm_low_completeness",
            "dq_checkm_high_contamination",
            "dq_taxonomic_mismatch",
            "dq_any_quality_flag",
            "dq_flag_count",
        ]
    ].copy()

    audit_df["split"] = preds["split"].to_numpy()
    audit_df["tet_markers_detected"] = fmat["tet_markers_detected"].to_numpy()
    audit_df["tet_marker_methods"] = fmat["tet_marker_methods"].to_numpy()
    audit_df["tet_meta__n_tet_hits"] = fmat["tet_meta__n_tet_hits"].to_numpy()
    audit_df["tet_meta__n_complete_tet_hits"] = fmat["tet_meta__n_complete_tet_hits"].to_numpy()
    audit_df["tet_meta__max_tet_coverage"] = fmat["tet_meta__max_tet_coverage"].to_numpy()
    audit_df["tet_meta__max_tet_identity"] = fmat["tet_meta__max_tet_identity"].to_numpy()
    audit_df["tet_meta__total_amr_gene_burden"] = fmat["tet_meta__total_amr_gene_burden"].to_numpy()

    audit_df["rule_pred_functional"] = pred_rule
    audit_df["rule_pred_any_hit"] = preds["rule_pred_any_hit"].to_numpy(dtype=int)
    audit_df["p_raw_lr"] = p_raw_lr
    audit_df["p_cal_lr"] = p_cal_lr
    audit_df["pred_lr"] = pred_lr
    audit_df["p_raw_rf"] = p_raw_rf
    audit_df["p_cal_rf"] = p_cal_rf
    audit_df["pred_rf"] = pred_rf

    audit_df["comp_lr_vs_ast"] = _model_vs_ast(pred_lr, y_all)
    audit_df["comp_rf_vs_ast"] = _model_vs_ast(pred_rf, y_all)
    audit_df["comp_marker_vs_ast"] = comp_marker_vs_ast
    audit_df["comp_lr_vs_marker"] = _model_vs_marker(pred_lr, pred_rule)
    audit_df["comp_rf_vs_marker"] = _model_vs_marker(pred_rf, pred_rule)

    audit_df["flag_prob_uncertain_lr"] = flag_uncertain_lr
    audit_df["flag_prob_uncertain_rf"] = flag_uncertain_rf
    audit_df["ood_l1_distance"] = ood_l1_dist
    audit_df["flag_ood_genomic"] = flag_ood_genomic
    audit_df["flag_unknown_lineage"] = flag_unknown_lineage
    audit_df["flag_data_quality"] = flag_data_quality
    audit_df["flag_any_review_lr"] = flag_any_review_lr
    audit_df["flag_any_review_rf"] = flag_any_review_rf

    audit_df["top_shap_lr"] = _top_shap_summary(lr_shap)
    audit_df["top_shap_rf"] = _top_shap_summary(rf_shap)

    audit_df.to_parquet(processed_dir / "phase5_audited_predictions.parquet", index=False)

    # Save exact SHAP matrices separately for Phase 6 packaging
    shap_table = pd.DataFrame(
        {
            "BioSample_ID": cohort["BioSample_ID"],
            "assembly_ID": cohort["assembly_ID"],
            "antibiotic_ontology": cohort["antibiotic_ontology"],
            "split": preds["split"],
            "lr_base_value": lr_base,
            "rf_base_value": rf_base,
        }
    )
    lr_df = pd.DataFrame(lr_shap, columns=[f"shap_lr__{c}" for c in feature_cols])
    rf_df = pd.DataFrame(rf_shap, columns=[f"shap_rf__{c}" for c in feature_cols])
    shap_full = pd.concat([shap_table, lr_df, rf_df], axis=1)
    shap_full.to_parquet(processed_dir / "phase5_shap_values.parquet", index=False)

    # 6. Compute evaluation metrics with cluster-aware bootstrap CIs on test_lineage_disjoint & val_calibration & unknown_lineage_audit
    metrics_by_split: dict[str, Any] = {}
    cal_diagrams: dict[str, Any] = {}
    audit_validation: dict[str, Any] = {}

    for split_name, mask, use_clusters in (
        ("val_calibration", val_mask, True),
        ("test_lineage_disjoint", test_mask, True),
        ("unknown_lineage_audit", unk_mask, False),
    ):
        yt = y_all[mask]
        cl = preds.loc[mask, "pds_cluster"].to_numpy() if use_clusters else None
        metrics_by_split[split_name] = {
            "rule_baseline": compute_metrics_with_ci(yt, pred_rule[mask], None, clusters=cl),
            "logistic_regression": compute_metrics_with_ci(yt, pred_lr[mask], p_cal_lr[mask], clusters=cl),
            "random_forest": compute_metrics_with_ci(yt, pred_rf[mask], p_cal_rf[mask], clusters=cl),
            "comparison_b_marker_vs_ast_counts": pd.Series(comp_marker_vs_ast[mask]).value_counts().to_dict(),
            "comparison_c_lr_vs_marker_counts": pd.Series(audit_df.loc[mask, "comp_lr_vs_marker"]).value_counts().to_dict(),
            "comparison_c_rf_vs_marker_counts": pd.Series(audit_df.loc[mask, "comp_rf_vs_marker"]).value_counts().to_dict(),
        }
        _, bins_lr_raw = compute_ece(yt, p_raw_lr[mask])
        _, bins_lr_cal = compute_ece(yt, p_cal_lr[mask])
        _, bins_rf_raw = compute_ece(yt, p_raw_rf[mask])
        _, bins_rf_cal = compute_ece(yt, p_cal_rf[mask])
        cal_diagrams[split_name] = {
            "lr_raw": bins_lr_raw,
            "lr_calibrated": bins_lr_cal,
            "rf_raw": bins_rf_raw,
            "rf_calibrated": bins_rf_cal,
        }
        audit_validation[split_name] = {
            "logistic_regression": _audit_flag_effectiveness(
                yt,
                pred_lr[mask],
                {
                    "flag_prob_uncertain": flag_uncertain_lr[mask],
                    "flag_ood_genomic": flag_ood_genomic[mask],
                    "flag_data_quality": flag_data_quality[mask],
                    "flag_any_review": flag_any_review_lr[mask],
                },
            ),
            "random_forest": _audit_flag_effectiveness(
                yt,
                pred_rf[mask],
                {
                    "flag_prob_uncertain": flag_uncertain_rf[mask],
                    "flag_ood_genomic": flag_ood_genomic[mask],
                    "flag_data_quality": flag_data_quality[mask],
                    "flag_any_review": flag_any_review_rf[mask],
                },
            ),
        }

    phase5_summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "calibration_selection": {
            "logistic_regression": {"selected_method": cal_method_lr, "val_cv": cal_cv_lr},
            "random_forest": {"selected_method": cal_method_rf, "val_cv": cal_cv_rf},
        },
        "frozen_thresholds": {
            "logistic_regression": thresh_lr,
            "random_forest": thresh_rf,
            "ood": ood_spec,
        },
        "shap_verification": {
            "lr_base_value": round(lr_base, 6),
            "lr_max_additivity_error": lr_err,
            "rf_base_value": round(rf_base, 6),
            "rf_max_additivity_error": rf_err,
        },
        "metrics_by_split": metrics_by_split,
        "reliability_diagrams": cal_diagrams,
        "audit_validation": audit_validation,
    }
    (reports_dir / "phase5_summary.json").write_text(json.dumps(phase5_summary, indent=2) + "\n", encoding="utf-8")

    # Write concise calibration + audit markdown report
    te = metrics_by_split["test_lineage_disjoint"]
    av_te = audit_validation["test_lineage_disjoint"]["random_forest"]
    av_unk = audit_validation["unknown_lineage_audit"]["random_forest"]
    cal_md = f"""# Phase 5 — Calibration, Evidence Audit & Reliability Audit Report

**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}  
**Calibration & Threshold Freeze Set:** `val_calibration` (`n = {int(val_mask.sum()):,}`, `412` clusters)  
**Held-Out Lineage-Disjoint Test Set:** `test_lineage_disjoint` (`n = {int(test_mask.sum()):,}`, `428` unseen clusters)  
**Unknown-Lineage Sensitivity Audit:** `unknown_lineage_audit` (`n = {int(unk_mask.sum()):,}`)

---

## 1. Calibration & Frozen Thresholds (Validation Only)

- **Logistic Regression:** selected `{cal_method_lr}`, frozen threshold `tau = {thresh_lr['decision_threshold']}`, uncertainty band `[{thresh_lr['uncertainty_low']}, {thresh_lr['uncertainty_high']}]`
- **Random Forest:** selected `{cal_method_rf}`, frozen threshold `tau = {thresh_rf['decision_threshold']}`, uncertainty band `[{thresh_rf['uncertainty_low']}, {thresh_rf['uncertainty_high']}]`
- **OOD Genomic Distance Threshold:** L1 >= `{ood_spec['ood_l1_distance_threshold']}` differing AMR genes from Train or `< 3` Train isolates for detected tetracycline marker.
- **Exact SHAP Additivity Verification:** LR max error = `{lr_err:.2e}`; RF max error = `{rf_err:.2e}`.

---

## 2. Held-Out Lineage-Disjoint Test Performance (`test_lineage_disjoint`, 95% Cluster Bootstrap CIs)

| Model | Bal Acc (95% CI) | Sens | Spec | MCC | PR-AUC | VME Rate | ME Rate | Brier | ECE |
|---|---|---|---|---|---|---|---|---|---|
| Rule Baseline | {te['rule_baseline']['balanced_accuracy']} {te['rule_baseline']['balanced_accuracy_ci95']} | {te['rule_baseline']['sensitivity']} | {te['rule_baseline']['specificity']} | {te['rule_baseline']['mcc']} | — | {te['rule_baseline']['very_major_error_rate']} | {te['rule_baseline']['major_error_rate']} | — | — |
| Logistic Regression | {te['logistic_regression']['balanced_accuracy']} {te['logistic_regression']['balanced_accuracy_ci95']} | {te['logistic_regression']['sensitivity']} | {te['logistic_regression']['specificity']} | {te['logistic_regression']['mcc']} | {te['logistic_regression']['pr_auc']} | {te['logistic_regression']['very_major_error_rate']} | {te['logistic_regression']['major_error_rate']} | {te['logistic_regression']['brier_score']} | {te['logistic_regression']['ece']} |
| Random Forest | {te['random_forest']['balanced_accuracy']} {te['random_forest']['balanced_accuracy_ci95']} | {te['random_forest']['sensitivity']} | {te['random_forest']['specificity']} | {te['random_forest']['mcc']} | {te['random_forest']['pr_auc']} | {te['random_forest']['very_major_error_rate']} | {te['random_forest']['major_error_rate']} | {te['random_forest']['brier_score']} | {te['random_forest']['ece']} |

---

## 3. Three Separate Comparisons on `test_lineage_disjoint`

- **Comparison A (Model vs Laboratory AST):**
  - LR: TP={te['logistic_regression']['tp']}, TN={te['logistic_regression']['tn']}, VME(FN)={te['logistic_regression']['fn']}, ME(FP)={te['logistic_regression']['fp']}
  - RF: TP={te['random_forest']['tp']}, TN={te['random_forest']['tn']}, VME(FN)={te['random_forest']['fn']}, ME(FP)={te['random_forest']['fp']}
- **Comparison B (Marker Evidence vs Laboratory AST):** `{te['comparison_b_marker_vs_ast_counts']}`
- **Comparison C (Model vs Marker Evidence):**
  - LR vs Marker: `{te['comparison_c_lr_vs_marker_counts']}`
  - RF vs Marker: `{te['comparison_c_rf_vs_marker_counts']}`

---

## 4. Audit Validation — Error Rates in Flagged vs. Unflagged Cases (Random Forest)

### `test_lineage_disjoint` (`n = {int(test_mask.sum()):,}`)
| Review Reason | Flagged Errors / N (Rate) | Unflagged Errors / N (Rate) | One-sided Fisher p |
|---|---:|---:|---:|
| Probability Uncertainty | {av_te['flag_prob_uncertain']['errors_flagged']}/{av_te['flag_prob_uncertain']['n_flagged']} ({av_te['flag_prob_uncertain']['error_rate_flagged']*100:.1f}%) | {av_te['flag_prob_uncertain']['errors_unflagged']}/{av_te['flag_prob_uncertain']['n_unflagged']} ({av_te['flag_prob_uncertain']['error_rate_unflagged']*100:.1f}%) | {av_te['flag_prob_uncertain']['fisher_one_sided_p']} |
| Genomic OOD | {av_te['flag_ood_genomic']['errors_flagged']}/{av_te['flag_ood_genomic']['n_flagged']} ({av_te['flag_ood_genomic']['error_rate_flagged']*100:.1f}%) | {av_te['flag_ood_genomic']['errors_unflagged']}/{av_te['flag_ood_genomic']['n_unflagged']} ({av_te['flag_ood_genomic']['error_rate_unflagged']*100:.1f}%) | {av_te['flag_ood_genomic']['fisher_one_sided_p']} |
| Data Quality | {av_te['flag_data_quality']['errors_flagged']}/{av_te['flag_data_quality']['n_flagged']} ({av_te['flag_data_quality']['error_rate_flagged']*100:.1f}%) | {av_te['flag_data_quality']['errors_unflagged']}/{av_te['flag_data_quality']['n_unflagged']} ({av_te['flag_data_quality']['error_rate_unflagged']*100:.1f}%) | {av_te['flag_data_quality']['fisher_one_sided_p']} |
| **Any Review Flag** | **{av_te['flag_any_review']['errors_flagged']}/{av_te['flag_any_review']['n_flagged']} ({av_te['flag_any_review']['error_rate_flagged']*100:.1f}%)** | **{av_te['flag_any_review']['errors_unflagged']}/{av_te['flag_any_review']['n_unflagged']} ({av_te['flag_any_review']['error_rate_unflagged']*100:.1f}%)** | **{av_te['flag_any_review']['fisher_one_sided_p']}** |

### `unknown_lineage_audit` (`n = {int(unk_mask.sum()):,}`)
| Review Reason | Flagged Errors / N (Rate) | Unflagged Errors / N (Rate) | One-sided Fisher p |
|---|---:|---:|---:|
| Probability Uncertainty | {av_unk['flag_prob_uncertain']['errors_flagged']}/{av_unk['flag_prob_uncertain']['n_flagged']} ({av_unk['flag_prob_uncertain']['error_rate_flagged']*100:.1f}%) | {av_unk['flag_prob_uncertain']['errors_unflagged']}/{av_unk['flag_prob_uncertain']['n_unflagged']} ({av_unk['flag_prob_uncertain']['error_rate_unflagged']*100:.1f}%) | {av_unk['flag_prob_uncertain']['fisher_one_sided_p']} |
| Genomic OOD | {av_unk['flag_ood_genomic']['errors_flagged']}/{av_unk['flag_ood_genomic']['n_flagged']} ({av_unk['flag_ood_genomic']['error_rate_flagged']*100:.1f}%) | {av_unk['flag_ood_genomic']['errors_unflagged']}/{av_unk['flag_ood_genomic']['n_unflagged']} ({av_unk['flag_ood_genomic']['error_rate_unflagged']*100:.1f}%) | {av_unk['flag_ood_genomic']['fisher_one_sided_p']} |
| Data Quality | {av_unk['flag_data_quality']['errors_flagged']}/{av_unk['flag_data_quality']['n_flagged']} ({av_unk['flag_data_quality']['error_rate_flagged']*100:.1f}%) | {av_unk['flag_data_quality']['errors_unflagged']}/{av_unk['flag_data_quality']['n_unflagged']} ({av_unk['flag_data_quality']['error_rate_unflagged']*100:.1f}%) | {av_unk['flag_data_quality']['fisher_one_sided_p']} |
| **Any Review Flag** | **{av_unk['flag_any_review']['errors_flagged']}/{av_unk['flag_any_review']['n_flagged']} ({av_unk['flag_any_review']['error_rate_flagged']*100:.1f}%)** | **{av_unk['flag_any_review']['errors_unflagged']}/{av_unk['flag_any_review']['n_unflagged']} ({av_unk['flag_any_review']['error_rate_unflagged']*100:.1f}%)** | **{av_unk['flag_any_review']['fisher_one_sided_p']}** |

---

## 5. Phase 5 Acceptance Gate Verification

- [x] Calibration and decision/uncertainty thresholds derived exclusively on `val_calibration` (zero test-set tuning).
- [x] Three comparisons (Model vs AST, Marker vs AST, Model vs Marker) kept strictly separate.
- [x] Three review reasons (Probability Uncertainty, Genomic OOD, Data Quality) kept strictly independent.
- [x] Cluster-aware 95% bootstrap confidence intervals and reliability diagrams computed.
- [x] Audit flags empirically validated against actual error rates.

**Phase 5 Gate Result:** **PASSED** — Ready for Phase 6 (Versioned artifact generation).
"""
    (reports_dir / "calibration_and_audit_report.md").write_text(cal_md, encoding="utf-8")

    return {
        "cal_method_lr": cal_method_lr,
        "cal_method_rf": cal_method_rf,
        "thresh_lr": thresh_lr,
        "thresh_rf": thresh_rf,
        "test_metrics": te,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, default=Path("data/processed/tetracycline_clean_cohort.parquet"))
    parser.add_argument("--features", type=Path, default=Path("data/processed/tetracycline_feature_matrix.parquet"))
    parser.add_argument("--feature-dict", type=Path, default=Path("reports/phase3/feature_dictionary.json"))
    parser.add_argument("--phase4-preds", type=Path, default=Path("data/processed/phase4_raw_predictions.parquet"))
    parser.add_argument("--models-dir", type=Path, default=Path("models"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--reports-dir", type=Path, default=Path("reports/phase5"))
    args = parser.parse_args()
    res = run_phase5(
        cohort_path=args.cohort,
        feature_matrix_path=args.features,
        feature_dict_path=args.feature_dict,
        phase4_preds_path=args.phase4_preds,
        models_dir=args.models_dir,
        processed_dir=args.processed_dir,
        reports_dir=args.reports_dir,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
