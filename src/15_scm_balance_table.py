"""Step 15: covariate balance table for the synthetic Mäntsälä behind the headline estimate.

Rebuilt 2026-11-08 (docs/COVARIATES.md). The table describes the MAIN-SPEC synthetic: scpi_pkg weights
from step 16's fit (73 screened clean donors, all 11 pre-period prices, equal V), applied to each kept
covariate over the donors that have it. Columns: Mäntsälä, synthetic (weights renormalised over the
donors with data), unweighted donor-pool mean, and the share of synthetic weight with data.
Covariate set and measurement rules come from step 19 (cov_values, KEPT): 2010-2015 averages;
donors without production rows are missing; company-total rows are missing for level variables
(log supply) and kept for ratio variables. No ownership row (dropped, see COVARIATES.md).

Robustness row, "covariates as predictors": a separate synthetic fitted on the 11 lags + the
pre-period mean price + the kept covariates, fitted by scpi_pkg (simplex weights, equal V on every
predictor, each covariate scaled by its cross-unit std) on predictor values built here, so the
company-total rule applies. Pool: clean donors with every kept covariate. In-space placebos.
(Before the switch to scpi_pkg this fit used pysyncon's Nelder-Mead V optimisation; scpi_pkg has none.)

Input:  data/processed/series_short.csv, production_panel.csv, prices_long.csv
Output: outputs/results/scm_balance_table.csv      (main-spec balance, one row per kept covariate)
        outputs/results/scm_balance_table.md       (formatted table)
        outputs/results/scm_balance_weights.csv    (main-spec donor weights > 0.001)
        outputs/results/scm_balance_summary.csv    (covariates-as-predictors robustness fit)
        outputs/results/scm_balance_predictors.csv (that fit: V, Mäntsälä, synthetic, donor mean)
Usage: python src/15_scm_balance_table.py [--no-placebos]
"""
import importlib
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
import scm_scpi as sc
from config import RESULTS, TREATED

warnings.filterwarnings("ignore")
s16 = importlib.import_module("16_scm_pool_cutoffs_mde")
s19 = importlib.import_module("19_covariate_screen")
S, PRE, POST = s16.S, s16.PRE, s16.POST
POOL = s16.clean_pool(s16.donors, 0.10)
assert len(POOL) == 73

LABELS = {"log_supply": ("Log heat supply", "log GWh"), "chp": ("CHP production", "share of years"),
          "density_mwh_m": ("Heat density", "MWh/m"),
          "fixed_fee_share": ("Fixed-fee share of Type III price", "share"),
          "pre_mean_price": ("Pre-period mean price", "€/MWh")}
assert list(LABELS) == s19.KEPT
COVS = [c for c in s19.KEPT if c != "pre_mean_price"]       # pre-period mean price is a price predictor
VALS = {c: s19.cov_values(c) for c in s19.KEPT}


# ---------------- covariates-as-predictors robustness fit ----------------
def predictor_matrix(units):
    """Rows = 11 lags, pre-period mean price, kept covariates; columns = units (unscaled)."""
    X = S.loc[PRE, units].copy()
    X.index = [f"price_{p}" for p in PRE]
    X.loc["price_premean"] = S.loc[PRE, units].mean()
    for c in COVS:
        X.loc[c] = VALS[c].reindex(units).astype(float).values
    return X


COV_POOL = [d for d in POOL if predictor_matrix([d]).notna().all().all()]
assert predictor_matrix([TREATED]).notna().all().all()


def ratio(pre_r, post_r):
    return post_r / max(pre_r, 1e-9)


def fit_cov(treated, ctrls):
    """scpi_pkg simplex SCM on the 11 lags + pre-period mean price + kept covariates, equal V on every
    predictor (scpi_pkg has no nested V optimisation)."""
    X = predictor_matrix(ctrls + [treated])
    extra = X.drop(index=[f"price_{p}" for p in PRE]).T          # units x (premean + covariates)
    k = len(X)
    gaps, w = sc.fit(S, treated, ctrls, PRE, post_periods=POST, covs=extra,
                     v_price=np.full(len(PRE), 1 / k), v_cov=np.full(len(extra.columns), 1 / k))
    pre_r = float(np.sqrt((gaps.loc[PRE] ** 2).mean()))
    post_r = float(np.sqrt((gaps.loc[POST] ** 2).mean()))
    summ = pd.DataFrame({"V": np.full(k, 1 / k), "treated": X[treated], "synthetic": X[ctrls].values @ w.values,
                         "sample mean": X[ctrls].mean(axis=1)}, index=X.index)
    return dict(w=w, summ=summ, att=float(gaps.loc[POST].mean()),
                pre=pre_r, post=post_r, ratio=ratio(pre_r, post_r))


def placebo(c):
    r = fit_cov(c, [x for x in COV_POOL if x != c] + [TREATED])
    return r["pre"], r["post"]


def main():
    t0 = time.time()
    # ---------------- main-spec balance table ----------------
    gaps_m, W = s16.fit_panel(S, TREATED, POOL, PRE)
    m = dict(pre_rmspe=s16.rmspe(gaps_m, PRE), att=float(gaps_m.loc[POST].mean()))
    rows = []
    for c in s19.KEPT:
        v = VALS[c]
        have = [d for d in POOL if d in v.index and pd.notna(v[d])]
        wc = W.reindex(have).fillna(0)
        label, unit = LABELS[c]
        rows.append(dict(covariate=label, unit=unit, mantsala=v.get(TREATED),
                         synthetic=float((wc * v.reindex(have)).sum() / wc.sum()) if wc.sum() > 0 else np.nan,
                         donor_mean=float(v.reindex(have).mean()), n_donors_with_data=len(have),
                         synth_weight_with_data=float(wc.sum())))
    table = pd.DataFrame(rows)
    table.round(4).to_csv(RESULTS / "scm_balance_table.csv", index=False)
    W[W > 0.001].sort_values(ascending=False).round(4).rename("weight").rename_axis("donor") \
        .to_csv(RESULTS / "scm_balance_weights.csv")
    print(table.round(3).to_string(index=False), flush=True)

    # ---------------- robustness: covariates as predictors ----------------
    print(f"Covariates-as-predictors pool: {len(COV_POOL)} of {len(POOL)} clean donors", flush=True)
    r = fit_cov(TREATED, COV_POOL)
    print(f"Fit: pre-RMSPE {r['pre']:.3f}, ATT {r['att']:+.2f} ({time.time() - t0:.0f}s)", flush=True)
    r["summ"].round(4).to_csv(RESULTS / "scm_balance_predictors.csv")
    summary = dict(check="Covariates as predictors (kept set)", n_donors=len(COV_POOL),
                   n_predictors=len(r["summ"]), att_eur_mwh=round(r["att"], 2), pre_rmspe=round(r["pre"], 3),
                   post_rmspe=round(r["post"], 3), ratio=round(r["ratio"], 2))
    if "--no-placebos" not in sys.argv:
        with ProcessPoolExecutor() as ex:
            pl = np.array(list(ex.map(placebo, COV_POOL)))
        pv, pv_all, n_keep = s16.p_value(r["post"], r["pre"], pl[:, 0], pl[:, 1])
        summary.update(p_value=round(pv, 3), p_value_all=round(pv_all, 3),
                       n_placebos=len(pl), n_placebos_5x=n_keep)
    pd.DataFrame([summary]).to_csv(RESULTS / "scm_balance_summary.csv", index=False)
    print(summary, flush=True)

    # ---------------- markdown ----------------
    fmt = lambda v: "" if pd.isna(v) else f"{v:,.2f}"
    md = ["| Covariate (2010–2015 average) | Unit | Mäntsälä | Synthetic Mäntsälä | Donor-pool average | "
          "Share of synthetic weight with data |", "|---|---|---:|---:|---:|---:|"]
    md += [f"| {t.covariate} | {t.unit} | {fmt(t.mantsala)} | {fmt(t.synthetic)} | {fmt(t.donor_mean)} | "
           f"{t.synth_weight_with_data:.0%} |" for t in table.itertuples()]
    p_txt = (f"post-RMSPE placebo p = {summary['p_value']:.2f} ({summary['n_placebos_5x']} placebos with pre-RMSPE "
             f"≤ 5× Mäntsälä's), {summary['p_value_all']:.2f} with all {summary['n_placebos']}") \
        if "p_value" in summary else "placebos not run"
    md += ["",
           f"Synthetic Mäntsälä of the main specification: {len(POOL)} clean donors, all 11 semiannual prices "
           f"Jul 2010 – Jul 2015, equal V, scpi_pkg weights (pre-RMSPE {m['pre_rmspe']:.2f} €/MWh, ATT "
           f"{m['att']:+.2f} €/MWh). Synthetic values use the main-spec weights renormalised over the donors that "
           "have the covariate; the last column is the share of synthetic weight those donors carry. Donor-pool "
           "average is unweighted. Donors with no 2010–2015 production row are missing; for donors whose "
           "2010–2015 rows are multi-network company totals, level variables (log supply) are missing and ratio "
           "variables are kept (docs/COVARIATES.md). CHP is the share of 2010–2015 years with CHP production. "
           "Mäntsälä's production values are company rows and include the small Saari network (114.02). "
           "Proxies: Hammaslahti (152.13) is not in the 2010–2015 production statistics (Vapo did not report it "
           "until 2016), so its 2016–2018 values are used; Lumijoki (141.01) is inside an Oulun Seudun Sähkö "
           "company total until 2019, so its own 2020–2024 supply is used for log supply. Suomu (085.03) has no rows of its own and is "
           "reported in the Kemijärven Energia ja Vesi company total (085): ratio variables from 085, log supply "
           "missing (docs/DATA_NOTES.md).",
           "",
           f"Robustness, covariates as predictors: a separate synthetic on the 11 lags, the pre-period mean price "
           f"and the {len(COVS)} kept covariates, equal V, scpi_pkg weights, "
           f"{len(COV_POOL)} clean donors with complete data: pre-RMSPE {r['pre']:.2f} €/MWh, ATT {r['att']:+.2f} "
           f"€/MWh, {p_txt}."]
    (RESULTS / "scm_balance_table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"elapsed {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
