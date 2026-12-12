"""Step 6: EXPLORATORY synthetic control for Mäntsälä. Diagnostic only — not a final specification.

Input:  data/processed/series_short.csv, series_long.csv, production_panel.csv
Output: outputs/archive/results/scm_explore.csv (one row per variant)

- Treatment Jan 2016; post window ends Jan 2022 (before the energy crisis).
- Weights w >= 0, sum(w) = 1, fitted on pre-period outcomes only (no covariates yet).
- Outcome transformations: levels, demeaned (intercept-shifted), indexed (pre-mean = 100),
  log-demeaned. Additive vs. proportional counterfactuals give different answers.
- Inference: in-space placebos, ranking post/pre RMSPE ratios (Abadie, Diamond & Hainmueller 2010).
"""
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear
from config import PROCESSED, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END

PERFECT_FIT = 1e-6   # pre-RMSPE below this = exact fit (weights not unique)


def scm_weights(y1, Y0):
    """Synthetic control weights: minimise ||y1 - Y0 w||^2 subject to w >= 0, sum(w) = 1.

    Solved as bounded least squares with a heavily weighted extra row enforcing sum(w) = 1,
    using lsq_linear(method='bvls'). One solver is used everywhere on purpose: scipy's nnls was
    rewritten in SciPy 1.12 and behaves differently across versions (it fails to converge on
    1.13), and when the pre-period fit is perfect the weights are NOT unique, so different
    solvers return different weights and different post-period estimates. See `perfect_fit`.
    """
    big = 1e4
    A = np.vstack([Y0, big * np.ones(Y0.shape[1])])
    b = np.append(y1, big)
    w = lsq_linear(A, b, bounds=(0, np.inf), method="bvls", tol=1e-12, max_iter=5000).x
    w = np.clip(w, 0, None)
    return w / w.sum()


def transform(Y, pre, how):
    if how == "levels":
        return Y
    if how == "demeaned":
        return Y - Y.loc[pre].mean()
    if how == "indexed":
        return Y / Y.loc[pre].mean() * 100
    if how == "log_demeaned":
        L = np.log(Y)
        return L - L.loc[pre].mean()
    raise ValueError(how)


def fit(Y, unit, pre, post, how):
    Z = transform(Y, pre, how)
    y1, Y0 = Z[unit], Z.drop(columns=unit)
    w = scm_weights(y1.loc[pre].values, Y0.loc[pre].values)
    gap = y1 - pd.Series(Y0.values @ w, index=Z.index)
    r_pre = np.sqrt((gap.loc[pre] ** 2).mean())
    r_post = np.sqrt((gap.loc[post] ** 2).mean())
    # A perfect pre-period fit makes post/pre undefined; floor it so such units rank as extreme.
    return dict(w=pd.Series(w, index=Y0.columns), gap=gap, r_pre=r_pre,
                ratio=r_post / max(r_pre, PERFECT_FIT))


def run(Y, how, label):
    Y = Y.loc[Y.index <= POST_END]
    pre, post = Y.index[Y.index < TREATMENT_PERIOD], Y.index[Y.index >= TREATMENT_PERIOD]
    res = fit(Y, TREATED, pre, post, how)
    fits = {u: fit(Y, u, pre, post, how) for u in Y.columns}
    ratios = {u: f["ratio"] for u, f in fits.items()}
    n_perfect = sum(f["r_pre"] < PERFECT_FIT for f in fits.values())
    rank = sorted(ratios.values(), reverse=True).index(ratios[TREATED]) + 1
    g = res["gap"].loc[post].mean()
    post_mean, pre_mean = Y[TREATED].loc[post].mean(), Y[TREATED].loc[pre].mean()
    eur = {"levels": g, "demeaned": g, "indexed": g / 100 * pre_mean,
           "log_demeaned": (1 - np.exp(-g)) * post_mean}[how]
    top = res["w"].sort_values(ascending=False)
    top = top[top > 0.01].head(4)
    return dict(variant=label, transform=how, n_pre=len(pre), n_donors=Y.shape[1] - 1,
                pre_rmspe=round(res["r_pre"], 3), avg_post_gap_eur=round(eur, 2),
                avg_post_gap_pct=round(eur / (post_mean - eur) * 100, 1),
                placebo_rank=rank, n_units=Y.shape[1], p_value=round(rank / Y.shape[1], 3),
                perfect_fit=res["r_pre"] < PERFECT_FIT, units_with_perfect_prefit=n_perfect,
                top_weights="; ".join(f"{k}:{v:.2f}" for k, v in top.items()))


def main():
    S = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
    L = pd.read_csv(PROCESSED / "series_long.csv", index_col=0)
    S.columns, L.columns = S.columns.astype(str), L.columns.astype(str)

    pl = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"price_nid": str})
    g15 = pl[pl.year == 2015]
    gas_ids = sorted(set(g15.loc[g15.sh_gas > 0.25, "price_nid"]) & set(S.columns) - {TREATED})

    rows = [run(S, h, f"2010+ {h}") for h in ["levels", "demeaned", "indexed", "log_demeaned"]]
    rows += [run(L, h, f"2002+ spliced {h}") for h in ["levels", "demeaned"]]
    rows += [run(S[[TREATED] + gas_ids], h, f"2010+ gas-heavy donors {h}")
             for h in ["levels", "demeaned"]]
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS / "scm_explore.csv", index=False)
    pd.set_option("display.width", 200)
    print(out.drop(columns=["transform", "n_units"]).to_string(index=False))
    print("-> outputs/archive/results/scm_explore.csv  (EXPLORATORY — see docstring)")


if __name__ == "__main__":
    main()
