"""Exact model-specific Shapley attribution (LinearSHAP and vectorized Lundberg TreeSHAP)."""

from __future__ import annotations

import math
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

_SHAPLEY_WEIGHTS: dict[int, np.ndarray] = {}


def _get_shapley_weights(k: int) -> np.ndarray:
    if k not in _SHAPLEY_WEIGHTS:
        fact = math.factorial
        denom = fact(k)
        _SHAPLEY_WEIGHTS[k] = np.array(
            [fact(s) * fact(k - 1 - s) / denom for s in range(k)],
            dtype=np.float64,
        )
    return _SHAPLEY_WEIGHTS[k]


def compute_linear_shap(
    lr_pipeline: Pipeline,
    X_train: np.ndarray,
    X_eval: np.ndarray,
) -> tuple[float, np.ndarray]:
    """Compute exact interventional LinearSHAP in log-odds space for a StandardScaler+LogisticRegression pipeline."""
    scaler = lr_pipeline.named_steps["scaler"]
    clf = lr_pipeline.named_steps["clf"]

    X_train_s = scaler.transform(X_train)
    X_eval_s = scaler.transform(X_eval)

    mean_s = X_train_s.mean(axis=0)
    weights = clf.coef_[0]
    intercept = float(clf.intercept_[0])

    base_value = intercept + float(np.dot(weights, mean_s))
    shap_vals = (X_eval_s - mean_s) * weights
    return base_value, shap_vals


def _leaf_phi_for_pattern(
    pz_arr: np.ndarray,
    po_arr: np.ndarray,
    v: float,
    weights_k: np.ndarray,
) -> np.ndarray:
    """Compute exact Shapley contributions for one leaf given fixed (pz, po) vectors of length k."""
    k = len(pz_arr)
    poly = np.array([1.0], dtype=np.float64)
    for j in range(k):
        poly = np.convolve(poly, np.array([pz_arr[j], po_arr[j]], dtype=np.float64))

    out = np.zeros(k, dtype=np.float64)
    for i in range(k):
        pz_i = pz_arr[i]
        po_i = po_arr[i]
        if po_i == pz_i:
            continue
        rem = poly.copy()
        quo = np.empty(k, dtype=np.float64)
        if abs(po_i) >= abs(pz_i):
            for d in range(k - 1, -1, -1):
                q_d = rem[d + 1] / po_i
                quo[d] = q_d
                rem[d] -= q_d * pz_i
        else:
            for d in range(k):
                q_d = rem[d] / pz_i
                quo[d] = q_d
                rem[d + 1] -= q_d * po_i
        out[i] = float(np.dot(quo, weights_k)) * (po_i - pz_i) * v
    return out


def _collect_leaf_paths(tree) -> list[tuple[int, float, list[tuple[int, float, list[tuple[float, bool]]]]]]:
    """Extract all leaves as (leaf_node, leaf_value_p1, [(feat_idx, pz_total, [(thresh, went_left), ...])])."""
    cl = tree.children_left
    cr = tree.children_right
    feat = tree.feature
    thresh = tree.threshold
    vals = tree.value
    w_n = tree.weighted_n_node_samples

    leaves: list[tuple[int, float, list[tuple[int, float, list[tuple[float, bool]]]]]] = []

    def dfs(node: int, path: dict[int, tuple[float, list[tuple[float, bool]]]]) -> None:
        left = int(cl[node])
        right = int(cr[node])
        if left == -1 and right == -1:
            tot = vals[node, 0].sum()
            v = float(vals[node, 0, 1] / tot) if tot > 0 else 0.0
            if v != 0.0 and len(path) > 0:
                items = [(f_idx, pz_val, list(conds)) for f_idx, (pz_val, conds) in path.items()]
                leaves.append((node, v, items))
            return
        r_node = float(w_n[node])
        if r_node <= 0:
            return
        f_idx = int(feat[node])
        th = float(thresh[node])
        prev_pz, prev_conds = path.get(f_idx, (1.0, []))

        # Left branch (x <= th)
        p_left = dict(path)
        p_left[f_idx] = (prev_pz * (float(w_n[left]) / r_node), prev_conds + [(th, True)])
        dfs(left, p_left)

        # Right branch (x > th)
        p_right = dict(path)
        p_right[f_idx] = (prev_pz * (float(w_n[right]) / r_node), prev_conds + [(th, False)])
        dfs(right, p_right)

    dfs(0, {})
    return leaves


def compute_rf_tree_shap(
    rf_model: RandomForestClassifier,
    X_eval: np.ndarray,
) -> tuple[float, np.ndarray]:
    """Compute exact path-dependent TreeSHAP across all trees, deduplicating unique feature rows and leaf patterns."""
    # Deduplicate identical X_eval rows so repeated isolate profiles are computed once
    uniq_X, inv_idx = np.unique(X_eval, axis=0, return_inverse=True)
    n_uniq, n_features = uniq_X.shape
    shap_uniq = np.zeros((n_uniq, n_features), dtype=np.float64)
    base_sum = 0.0
    n_trees = len(rf_model.estimators_)

    for est in rf_model.estimators_:
        tree = est.tree_
        root_tot = tree.value[0, 0].sum()
        base_sum += float(tree.value[0, 0, 1] / root_tot) if root_tot > 0 else 0.0
        leaves = _collect_leaf_paths(tree)

        for _, v, items in leaves:
            k = len(items)
            weights_k = _get_shapley_weights(k)
            f_indices = np.array([it[0] for it in items], dtype=np.int64)
            pz_arr = np.array([it[1] for it in items], dtype=np.float64)

            # Evaluate boolean hot/cold indicator for all unique samples at once: shape (n_uniq, k)
            po_mat = np.ones((n_uniq, k), dtype=bool)
            for j, (f_idx, _, conds) in enumerate(items):
                col = uniq_X[:, f_idx]
                for th, went_left in conds:
                    if went_left:
                        po_mat[:, j] &= col <= th
                    else:
                        po_mat[:, j] &= col > th

            # Group unique samples by their k-bit po pattern
            uniq_pats, pat_inv = np.unique(po_mat, axis=0, return_inverse=True)
            pat_phis = np.empty((len(uniq_pats), k), dtype=np.float64)
            for p_idx in range(len(uniq_pats)):
                pat_phis[p_idx] = _leaf_phi_for_pattern(
                    pz_arr, uniq_pats[p_idx].astype(np.float64), v, weights_k
                )
            shap_uniq[:, f_indices] += pat_phis[pat_inv]

    return base_sum / n_trees, (shap_uniq / n_trees)[inv_idx]
