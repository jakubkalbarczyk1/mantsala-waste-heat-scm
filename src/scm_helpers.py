"""Shared helpers for the paper pipeline. Reads nothing on import: every function loads what it needs.

- load_short_panel(): the Type III outcome panel cut at POST_END, with its pre / post periods (step 14).
- fit_lags():          scpi_pkg simplex fit on single-period price lags with an explicit V, no covariates
                       (step 14). The same scm_scpi.fit call as the former step 12 fit() without covariates.
- scm_weights():       independent SciPy solver (bounded least squares) for the replication check (step 23),
                       moved here from the former step 06.
"""
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear
import scm_scpi as sc
from config import PROCESSED, TREATMENT_PERIOD, POST_END, PRE_LAGS


def load_short_panel():
    """Return (S, PRE, POST): series_short.csv up to POST_END (columns as str), pre and post periods."""
    S = pd.read_csv(PROCESSED / "series_short.csv", dtype={"period": float}).set_index("period")
    S.columns = S.columns.astype(str)
    S = S.loc[S.index <= POST_END]
    PRE = sorted(p for p in S.index if p < TREATMENT_PERIOD)
    POST = sorted(p for p in S.index if p >= TREATMENT_PERIOD)
    assert PRE == PRE_LAGS
    return S, PRE, POST


def fit_lags(S, treated, ctrls, lags, pre, post, V=None):
    """scpi_pkg simplex SCM matching the prices in `lags`, V diagonal (equal unless given).
    Returns dict(w, gaps, att, pre, post, ratio) with RMSPEs over `pre` and `post`."""
    k = len(lags)
    V = np.full(k, 1 / k) if V is None else np.asarray(V, dtype=float)
    gaps, w = sc.fit(S, treated, ctrls, list(lags), post_periods=post, covs=None,
                     v_price=list(V), v_cov=[])
    pre_r = np.sqrt((gaps.loc[pre] ** 2).mean())
    post_r = np.sqrt((gaps.loc[post] ** 2).mean())
    return dict(w=w, gaps=gaps, att=gaps.loc[post].mean(), pre=pre_r, post=post_r,
                ratio=post_r / max(pre_r, 1e-9))


def scm_weights(y1, Y0):
    """Synthetic control weights: minimise ||y1 - Y0 w||^2 subject to w >= 0, sum(w) = 1.

    Solved as bounded least squares with a heavily weighted extra row enforcing sum(w) = 1,
    using lsq_linear(method='bvls'). One solver is used everywhere on purpose: scipy's nnls was
    rewritten in SciPy 1.12 and behaves differently across versions (it fails to converge on
    1.13), and when the pre-period fit is perfect the weights are NOT unique, so different
    solvers return different weights and different post-period estimates.
    """
    big = 1e4
    A = np.vstack([Y0, big * np.ones(Y0.shape[1])])
    b = np.append(y1, big)
    w = lsq_linear(A, b, bounds=(0, np.inf), method="bvls", tol=1e-12, max_iter=5000).x
    w = np.clip(w, 0, None)
    return w / w.sum()
