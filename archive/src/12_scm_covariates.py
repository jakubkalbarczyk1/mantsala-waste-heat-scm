"""Step 12: SCM with structural covariates (robustness for the clean-donor main specification).

Input:  data/processed/series_short.csv, production_panel.csv,
        outputs/archive/results/scm_clean_donors_excluded.csv (step 11)
Output: outputs/archive/results/scm_covariates_summary.csv, scm_covariates_weights.csv,
        scm_covariates_balance.csv, outputs/archive/figures/scm_covariates_paths.png

Donor pool: the 81 clean donors (hr_share <= 10% in every year 2019-2024, as in step 11).
Covariates: 2010-2015 averages of log supply, gas share of own fuel, purchased-heat share and
heat density. Networks that buy all their heat (no own fuel) get gas share 0.
Specs:
  S0  81 donors, all 11 pre-period prices (config.PRE_LAGS), equal V   (= step 11 main spec)
  S1  complete-covariate donors, same predictors                 (pool effect only)
  S2  complete-covariate donors, covariates + 11 lags, equal V
  S4  complete-covariate donors, covariates + pre-period mean price + lags 2011/2013/2015, equal V
All fits use scpi_pkg (simplex weights) through src/scm_scpi.py. Each covariate is divided by its
cross-unit standard deviation and the price lags by their pooled standard deviation, so covariates
and EUR/MWh lags are on comparable scales. The former S3 (optimised V) was dropped when the pipeline
moved from pysyncon to scpi_pkg: scpi_pkg has no nested V optimisation, and with equal V it is S2.
Usage: python src/12_scm_covariates.py [--placebos] [S0 S1 ...]
       python src/12_scm_covariates.py --sweep   (covariate-weight sweep with placebo p-values)
"""
import sys, time
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

COVS = ["log_supply", "sh_gas", "purch_share", "density_mwh_m"]
LAGS5 = [2011.0, 2012.0, 2013.0, 2014.0, 2015.0]   # January-only lag set of steps 08-11 before 2026-10-29
LAGS3 = [2011.0, 2013.0, 2015.0]

S = pd.read_csv(PROCESSED / "series_short.csv", dtype={"period": float}).set_index("period")
S.columns = S.columns.astype(str)
S = S.loc[S.index <= POST_END]
PRE = sorted(p for p in S.index if p < TREATMENT_PERIOD)
POST = sorted(p for p in S.index if p >= TREATMENT_PERIOD)
assert PRE == PRE_LAGS

ex = pd.read_csv(RESULTS / "scm_clean_donors_excluded.csv", dtype=str)
excl = set(ex.loc[ex.excluded_hr10 == "True", "price_nid"])
clean = sorted(c for c in S.columns if c != TREATED and c not in excl)

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
prod["log_supply"] = np.log(prod.supply_gwh.where(prod.supply_gwh > 0))
prod.loc[(prod.fuel_sum == 0) & (prod.supply_gwh > 0), "sh_gas"] = 0.0   # buys all heat: no own gas
cov = prod[prod.year.between(2010, 2015)].groupby("price_nid")[COVS].mean()
complete = sorted(c for c in clean if c in cov.index and cov.loc[c].notna().all())
assert cov.loc[TREATED].notna().all()



PREMEAN = S.loc[PRE].mean()   # pre-period mean price per unit (the "premean" predictor)


def fit(treated, ctrls, covs, specials, optimise, V=None):
    """scpi_pkg simplex SCM (src/scm_scpi.py). Predictors: `covs` + `specials` (single-period price lags,
    or the pre-period mean price). V: diagonal, equal across predictors unless given (order covs + specials).
    scpi_pkg has no nested data-driven V step, so `optimise` specs also use equal V."""
    k = len(covs) + len(specials)
    V = np.full(k, 1 / k) if V is None else np.asarray(V, dtype=float)
    v_cov, v_price, lags = list(V[:len(covs)]), [], []
    C = cov.reindex([treated] + list(ctrls))[list(covs)].copy()
    for sp, v in zip(specials, V[len(covs):]):
        if len(sp[1]) == 1:
            lags.append(sp[1][0]); v_price.append(v)
        else:
            C["premean"] = PREMEAN.reindex(C.index).values; v_cov.append(v)
    if not lags:   # premean-only spec: match the mean price, with a negligible weight on the last lag
        lags, v_price = [PRE[-1]], [1e-6]
    gaps, w = sc.fit(S, treated, ctrls, lags, post_periods=POST, covs=C if len(C.columns) else None,
                     v_price=v_price, v_cov=v_cov)
    pre_r = np.sqrt((gaps.loc[PRE] ** 2).mean())
    post_r = np.sqrt((gaps.loc[POST] ** 2).mean())
    names = list(covs) + [f"price_{sp[1][0] if len(sp[1]) == 1 else 'premean'}" for sp in specials]
    return dict(w=w, gaps=gaps, att=gaps.loc[POST].mean(), pre=pre_r, post=post_r,
                ratio=post_r / max(pre_r, 1e-9), V=pd.Series(V / V.sum(), index=names))


lag_sp = lambda lags: [("price", [y], "mean") for y in lags]
SPECS = {
    "S0 outcome-only, 81 donors": (clean, [], lag_sp(PRE_LAGS), False),
    "S1 outcome-only, complete-covariate donors": (complete, [], lag_sp(PRE_LAGS), False),
    "S2 covariates + 11 lags, equal V": (complete, COVS, lag_sp(PRE_LAGS), False),
    "S4 covariates + pre-mean + 3 lags, equal V": (complete, COVS, [("price", PRE, "mean")] + lag_sp(LAGS3), False),
}


def placebo_p(ctrls, covs, specials, optimise, r_treated, V=None):
    """Post-RMSPE placebo p with the 5x pre-fit filter (src/scm_scpi.py). Returns (p, n_placebos_kept)."""
    pl = []
    for c in ctrls:
        cc = [x for x in ctrls if x != c] + [TREATED]
        try:
            q = fit(c, cc, covs, specials, optimise, V=V)
            pl.append((q["pre"], q["post"]))
        except Exception:
            pass
    pl = np.array(pl)
    p, _, n_keep = sc.placebo_p(r_treated["post"], r_treated["pre"], pl[:, 0], pl[:, 1])
    return p, n_keep


def sweep(thetas=(0.0, 0.05, 0.1, 0.2, 0.3, 0.5)):
    """Share theta of V on the 4 covariates (equal within group), 1-theta on the 11 lags.
    theta=0 is S1. Placebo p-values from in-space placebos on the same pool."""
    rows = []
    sp = lag_sp(PRE_LAGS)
    for th in thetas:
        V = [th / len(COVS)] * len(COVS) + [(1 - th) / len(sp)] * len(sp)
        covs = COVS if th > 0 else []
        V = V if th > 0 else [1 / len(sp)] * len(sp)
        r = fit(TREATED, complete, covs, sp, False, V=V)
        pval, _ = placebo_p(complete, covs, sp, False, r, V=V)
        synth = cov.reindex(complete)[COVS].T @ r["w"].values
        top = r["w"].sort_values(ascending=False).head(3).round(3).to_dict()
        row = dict(cov_weight=th, n_donors=len(complete), att_eur_mwh=round(r["att"], 2),
                   pre_rmspe=round(r["pre"], 3), ratio=round(r["ratio"], 2), p_value=round(pval, 3),
                   **{f"synth_{c}": round(synth[c], 3) for c in COVS}, top_donors=top)
        rows.append(row)
        print(row, flush=True)
    pd.DataFrame(rows).to_csv(RESULTS / "scm_covariates_sweep.csv", index=False)


def main():
    if "--sweep" in sys.argv:
        return sweep()
    do_placebos = "--placebos" in sys.argv
    only = [a for a in sys.argv[1:] if a.startswith("S")]
    rows, weights, balance, paths = [], [], [], {}
    for label, (ctrls, covs, specials, opt) in SPECS.items():
        if only and label.split()[0] not in only:
            continue
        t0 = time.time()
        r = fit(TREATED, ctrls, covs, specials, opt)
        row = dict(spec=label, n_donors=len(ctrls), att_eur_mwh=round(r["att"], 2),
                   pre_rmspe=round(r["pre"], 4), post_rmspe=round(r["post"], 4),
                   ratio=round(r["ratio"], 2), fit_seconds=round(time.time() - t0, 1))
        if do_placebos:
            row["p_value"], row["n_placebos"] = placebo_p(ctrls, covs, specials, opt, r)
        rows.append(row)
        print({k: v for k, v in row.items()}, flush=True)
        if covs:
            print("   V:", r["V"].round(3).to_dict(), flush=True)
        w = r["w"][r["w"] > 0.005].sort_values(ascending=False)
        weights += [dict(spec=label, donor=k, weight=round(v, 4)) for k, v in w.items()]
        synth_cov = cov.reindex(ctrls)[COVS].fillna(0).T @ r["w"].values
        for c in COVS:
            balance.append(dict(spec=label, covariate=c, mantsala=cov.loc[TREATED, c],
                                synthetic=synth_cov[c], donor_mean=cov.reindex(ctrls)[c].mean()))
        paths[label] = S[TREATED] - r["gaps"]
    tag = "_".join(only) if only else ""
    pd.DataFrame(rows).to_csv(RESULTS / f"scm_covariates_summary{tag}.csv", index=False)
    pd.DataFrame(weights).to_csv(RESULTS / f"scm_covariates_weights{tag}.csv", index=False)
    pd.DataFrame(balance).round(4).to_csv(RESULTS / f"scm_covariates_balance{tag}.csv", index=False)
    if not only:
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(S.index, S[TREATED], "k-", lw=2, label="Mäntsälä")
        for label, y in paths.items():
            ax.plot(y.index, y.values, "--", lw=1.2, label=label)
        ax.axvline(TREATMENT_PERIOD, color="grey", ls=":", lw=1)
        ax.set_ylabel("DH price (EUR/MWh, incl. VAT)")
        ax.set_title("Synthetic Mäntsälä with and without covariates")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(FIGURES / "scm_covariates_paths.png", dpi=150)
    print("complete-covariate donors:", len(complete), "of", len(clean))


if __name__ == "__main__":
    main()
