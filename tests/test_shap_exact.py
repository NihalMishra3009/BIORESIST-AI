"""Tests verifying exact mathematical additivity of LinearSHAP and TreeSHAP implementations."""

from __future__ import annotations

import numpy as np
from scipy.special import expit
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from bioresist.shap_exact import compute_linear_shap, compute_rf_tree_shap


def test_linear_shap_exact_additivity() -> None:
    rng = np.random.default_rng(42)
    X_train = rng.normal(size=(80, 6))
    y_train = (X_train[:, 0] + 0.5 * X_train[:, 1] > 0).astype(int)
    X_eval = rng.normal(size=(25, 6))

    pipe = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=500))])
    pipe.fit(X_train, y_train)

    base, shap_vals = compute_linear_shap(pipe, X_train, X_eval)
    probs_recon = expit(base + shap_vals.sum(axis=1))
    probs_true = pipe.predict_proba(X_eval)[:, 1]
    assert np.max(np.abs(probs_recon - probs_true)) < 1e-10


def test_rf_treeshap_exact_additivity() -> None:
    rng = np.random.default_rng(7)
    X_train = rng.integers(0, 2, size=(120, 8)).astype(float)
    y_train = ((X_train[:, 0] + X_train[:, 2] - 0.5 * X_train[:, 4]) > 0.5).astype(int)
    X_eval = rng.integers(0, 2, size=(20, 8)).astype(float)

    rf = RandomForestClassifier(n_estimators=15, max_depth=5, random_state=7)
    rf.fit(X_train, y_train)

    base, shap_vals = compute_rf_tree_shap(rf, X_eval)
    probs_recon = base + shap_vals.sum(axis=1)
    probs_true = rf.predict_proba(X_eval)[:, 1]
    assert np.max(np.abs(probs_recon - probs_true)) < 1e-10
