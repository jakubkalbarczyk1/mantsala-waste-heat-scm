"""Shared synthetic-control fitting with scpi_pkg (Cattaneo, Feng, Palomba & Titiunik).

Every SCM step in the pipeline fits weights through `fit()` below, so the estimator is defined once.

- Weights: scpi_pkg's `scest` with the simplex constraint (w >= 0, sum w = 1), i.e. the classic
  Abadie-Diamond-Hainmueller synthetic control, solved as a convex program (cvxpy) by scpi_pkg.
- Features: the treated and donor prices in `fit_periods` (default: every pre-period). With the
  default V (identity) this minimises the pre-period sum of squared gaps directly; there is no
  nested data-driven V step (scpi_pkg does not do one).
- Covariates (optional): each covariate is one extra feature row per unit, divided by its standard
  deviation across units; price rows are divided by the pooled standard deviation of the price rows.
  The diagonal V gives the covariates a total share `theta` (split equally) and the price rows
  share 1 - theta (split equally), passed to scest as `Vmat`.
- Gaps: computed for every period in the panel as treated - donors @ w, because scpi_pkg only
  returns fitted values for the periods it was given.

Prediction intervals (scpi_pkg's `scpi`) are in `intervals()`, used only by archive/20_scpi_intervals.py
(dropped from the pipeline 2026-12-12; kept so the archived script still runs).
"""
import warnings
import numpy as np
import pandas as pd
from scpi_pkg.scdata import scdata
from scpi_pkg.scest import scest

warnings.filterwarnings("ignore")


def _t(p):
    """Semiannual period (2010.5, 2011.0, ...) -> integer index scpi_pkg accepts (4021, 4022, ...)."""
    return np.int64(round(p * 2))


def _scdata(S_wide, treated, ctrls, fit_periods, post_periods, extra=None):
    cols = [treated] + list(ctrls)
    lg = S_wide.loc[list(fit_periods) + list(post_periods), cols].stack().reset_index()
    lg.columns = ["period", "unit", "price"]
    lg["unit"] = lg["unit"].astype(str)
    lg["period"] = lg["period"].map(_t).astype(np.int64)
    features = ["price"]
    if extra is not None:
        lg = lg.merge(extra, left_on="unit", right_index=True, how="left")
        features += list(extra.columns)
    return scdata(df=lg, id_var="unit", time_var="period", outcome_var="price",
                  period_pre=np.array([_t(p) for p in fit_periods], dtype=np.int64),
                  period_post=np.array([_t(p) for p in post_periods], dtype=np.int64),
                  unit_tr=str(treated), unit_co=[str(c) for c in ctrls], features=features,
                  constant=False, cointegrated_data=False, verbose=False)


def _weights(est, ctrls):
    w = est.w.iloc[:, 0] if isinstance(est.w, pd.DataFrame) else pd.Series(est.w)
    w.index = [i[1] if isinstance(i, tuple) else str(i).split(".", 1)[-1] for i in w.index]
    w = w.reindex([str(c) for c in ctrls]).fillna(0.0).clip(lower=0.0)
    w = w / w.sum()
    w.index = list(ctrls)
    return w.astype(float)


def fit(S_wide, treated, ctrls, fit_periods, post_periods=None, covs=None, theta=0.0, v_price=None, v_cov=None):
    """scpi_pkg simplex SCM on a wide panel (rows = periods, columns = units).

    fit_periods: pre-periods whose prices are matched (all pre-periods, or a lag subset).
    post_periods: post-periods passed to scpi_pkg (default: every period after the last fit period).
    covs: optional DataFrame (index = unit, columns = covariates) with values for treated + ctrls.
    theta: total V share of the covariates (0 <= theta < 1), split equally; the price rows share 1 - theta
           equally. v_price / v_cov override this with an explicit V diagonal (same order as fit_periods /
           covs.columns); the diagonal is normalised to sum to 1.
    Returns (gaps over every period of S_wide, donor weights as a Series indexed by ctrls).
    """
    ctrls = list(ctrls)
    fit_periods = sorted(fit_periods)
    if post_periods is None:
        post_periods = [p for p in S_wide.index if p > fit_periods[-1]]
    if not len(post_periods):
        post_periods = [S_wide.index[-1]]
    units = [treated] + ctrls
    has_cov = covs is not None and len(covs.columns) > 0
    # Centre and scale all prices by the same constants (pooled mean and std over the fit periods). Under
    # the simplex constraint this leaves the optimal weights unchanged, and it keeps cvxpy well-conditioned
    # (raw prices near 100 EUR/MWh made one placebo fit return "optimal_inaccurate").
    vals = S_wide.loc[fit_periods, units].values
    Sx = (S_wide[units] - float(np.nanmean(vals))) / float(np.nanstd(vals))
    if not has_cov and v_price is None:
        d = _scdata(Sx, treated, ctrls, fit_periods, post_periods)
        est = scest(d, w_constr={"name": "simplex"})
    else:
        # Covariates: each scaled by its own cross-unit std.
        C = pd.DataFrame(index=[str(u) for u in units])
        if has_cov:
            Cv = covs.loc[units].astype(float)
            Cv = Cv / Cv.std(ddof=0).replace(0, 1.0)
            for c in Cv.columns:
                C[c] = Cv[c].values
        k_p, k_c = len(fit_periods), len(C.columns)
        vp = np.full(k_p, (1 - theta) / k_p) if v_price is None else np.asarray(v_price, dtype=float)
        vc = (np.full(k_c, theta / k_c) if k_c else np.zeros(0)) if v_cov is None else np.asarray(v_cov, dtype=float)
        assert len(vp) == k_p and len(vc) == k_c, (len(vp), k_p, len(vc), k_c)
        d = _scdata_cov(Sx, treated, ctrls, fit_periods, post_periods, C)
        # scpi_pkg sorts feature rows alphabetically, so V is built from its own row index.
        price_v = dict(zip([_t(p) for p in fit_periods], vp))
        cov_v = dict(zip(C.columns, vc))
        v = np.array([price_v[ix[2]] if ix[1] == "price" else cov_v[ix[1]] for ix in d.B.index], dtype=float)
        assert len(v) == k_p + k_c, (len(v), k_p, k_c)
        v = v / v.sum()
        est = scest(d, w_constr={"name": "simplex"}, V="separate", Vmat=np.diag(v))
    w = _weights(est, ctrls)
    gaps = S_wide[treated] - S_wide[ctrls].values @ w.values
    return gaps, w


def _scdata_cov(Sx, treated, ctrls, fit_periods, post_periods, C):
    """scdata with price + one-row-per-unit covariates (covariate observed only in the first fit period)."""
    cols = [treated] + list(ctrls)
    lg = Sx.loc[list(fit_periods) + list(post_periods), cols].stack().reset_index()
    lg.columns = ["period", "unit", "price"]
    lg["unit"] = lg["unit"].astype(str)
    first = _t(fit_periods[0])
    lg["period"] = lg["period"].map(_t).astype(np.int64)
    lg = lg.merge(C, left_on="unit", right_index=True, how="left")
    for c in C.columns:
        lg.loc[lg["period"] != first, c] = np.nan
    return scdata(df=lg, id_var="unit", time_var="period", outcome_var="price",
                  period_pre=np.array([_t(p) for p in fit_periods], dtype=np.int64),
                  period_post=np.array([_t(p) for p in post_periods], dtype=np.int64),
                  unit_tr=str(treated), unit_co=[str(c) for c in ctrls],
                  features=["price"] + list(C.columns),
                  constant=False, cointegrated_data=False, verbose=False)


def intervals(S_wide, treated, ctrls, pre, post, sims=200, seed=8894, cores=1, u_missp=True,
              u_sigma="HC1", u_order=1, u_lags=0, e_method="gaussian", e_order=1, e_lags=0, u_alpha=0.05,
              e_alpha=0.05):
    """scpi_pkg prediction intervals for the synthetic control's post-period path.

    Returns a DataFrame indexed by post period with the synthetic price, its prediction interval
    (in-sample + out-of-sample uncertainty) and the implied interval for the gap (treated - synthetic).
    """
    from scpi_pkg.scpi import scpi
    np.random.seed(seed)
    d = _scdata(S_wide, treated, ctrls, sorted(pre), sorted(post))
    res = scpi(d, w_constr={"name": "simplex"}, sims=sims, cores=cores, u_missp=u_missp, u_sigma=u_sigma,
               u_order=u_order, u_lags=u_lags, e_method=e_method, e_order=e_order, e_lags=e_lags,
               u_alpha=u_alpha, e_alpha=e_alpha, verbose=False)
    yfit = np.asarray(res.Y_post_fit, dtype=float).ravel()
    ci = getattr(res, f"CI_all_{e_method}")      # gaussian / ls / qreg
    lo, hi = np.asarray(ci.iloc[:, 0], dtype=float), np.asarray(ci.iloc[:, 1], dtype=float)
    y = S_wide.loc[sorted(post), treated].values
    out = pd.DataFrame({"period": sorted(post), "treated": y, "synthetic": yfit,
                        "synth_lo": lo, "synth_hi": hi, "gap": y - yfit, "gap_lo": y - hi, "gap_hi": y - lo})
    return out.set_index("period"), _weights(res, ctrls)


# ---------------------------------------------------------------- placebo inference
# Test statistic (decision 2026-11-09): post-period RMSPE, ranked against in-space placebos whose
# pre-period RMSPE is at most 5x the treated unit's (Abadie, Diamond & Hainmueller 2010). The post/pre
# RMSPE ratio is not used: with scpi_pkg's exact weights some placebos fit the pre-period perfectly
# (pre-RMSPE ~ 0), so their ratio explodes and the ratio test can never reject.
FILTER_K = 5.0
PRE_TOL = 1e-3   # EUR/MWh; floor on the filter threshold so a perfect treated fit keeps near-perfect placebos


def placebo_keep(pre_t, pl_pre, k=FILTER_K):
    """Mask of placebos with pre-RMSPE <= k x the treated unit's (threshold floored at PRE_TOL)."""
    return np.asarray(pl_pre, dtype=float) <= max(k * float(pre_t), PRE_TOL)


def placebo_p(post_t, pre_t, pl_pre, pl_post, k=FILTER_K):
    """Returns (p, p_all, n_kept): p = (1 + #kept placebos with post-RMSPE >= treated's) / (1 + #kept);
    p_all uses every placebo. pl_pre / pl_post: placebo pre- and post-period RMSPE."""
    pl_pre, pl_post = np.asarray(pl_pre, dtype=float), np.asarray(pl_post, dtype=float)
    keep = placebo_keep(pre_t, pl_pre, k)
    p = (1 + (pl_post[keep] >= post_t).sum()) / (1 + keep.sum())
    p_all = (1 + (pl_post >= post_t).sum()) / (1 + len(pl_post))
    return float(p), float(p_all), int(keep.sum())
