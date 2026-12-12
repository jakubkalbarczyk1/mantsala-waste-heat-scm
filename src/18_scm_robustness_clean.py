"""Step 18: robustness checks rerun on the clean pool (hr_share > 10% excluded), full pool alongside.

Every check uses the main spec (every pre-period price as a predictor, equal V, in-space placebos ranked
on post-period RMSPE with the 5x pre-fit filter),
fitted with scpi_pkg through step 16's fit_panel(); clean_pool() and p_value() also come from step 16,
so all numbers are computed the same way. Placebo fits run in parallel (speed only). Each check is run on the full pool and on the same pool after the clean-pool screen
(drop donors whose hr_share exceeds 10% in any year 2016-2022). Every pool, full and clean, first keeps only
donors whose hr_share can be checked in every year 2016-2022 (src/donor_screen.py, full-coverage rule of 2026-12-11).
Old step 09/10 outputs are left untouched.

Checks
  Main spec          Type III, Jul 2010 - Jan 2022, treatment Jan 2016.
  At least one year Main spec on the 2016-2022 screen that keeps donors covered in at least one year (not
                     all 7): 77 clean / 123 full, labelled "screen 2016–2022, at least one year covered".
  Screen 2019-2024   Main spec on the previous screen (max hr_share 2019-2024, rule of 2026-12-02; 73 clean /
                     122 full), labelled "screen 2019–2024 (previous main spec)".
  In-time placebo    Treatment Jan 2014, post period Jan 2014 - Jul 2015 (ends before the real
                     treatment); predictors = the 7 prices before 2014 (as step 09).
  Treatment 2017     Treatment Jan 2017, predictors = the 13 prices before 2017 (as step 09).
  Leave-one-out      Drop each donor with weight > 1e-6 in the main fit, one at a time (all of them).
                     ATT, pre-RMSPE and placebo p for every drop (scm_robustness_clean_loo.csv). Until
                     2026-12-12 placebos ran only for the drops giving the min and max ATT.
  Type I / Type II   Balanced Type I / II price panels (as step 10), same screen on their donors.
  Long series        series_long, Jan 2002 - Jan 2022, all 28 pre-period prices (as step 10).
  Size-restricted    Donors with 20-100 GWh supply in 2019 (as step 10).
  Demeaned, gas      Demeaned SCM (each unit's 2010-2015 mean price subtracted) on the donors whose
                     2010-2015 gas share of fuel is > 50% (step 19's covariate; donors without
                     production data are not gas-majority). Compares Mäntsälä with gas networks on
                     price changes rather than levels (docs/COVARIATES.md).
  Covariates as      Read from step 15 (scm_balance_summary.csv), clean pool only; run step 15 first.
  predictors

Input:  data/processed/series_short.csv, series_long.csv, prices_long.csv, production_panel.csv
Output: outputs/results/scm_robustness_clean.csv      (one row per check x pool)
        outputs/results/scm_robustness_clean_loo.csv  (every leave-one-out drop)
        outputs/results/scm_robustness_clean.md       (formatted table)
        outputs/results/scm_robustness_clean_weights.csv (donor weights for every fit, incl. each leave-one-out drop)
"""
import importlib
import donor_screen as ds
import covariates
import warnings
import numpy as np
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
from config import PROCESSED, RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

warnings.filterwarnings("ignore")
s16 = importlib.import_module("16_scm_pool_cutoffs_mde")
fit_panel, rmspe, p_value, clean_pool, prod = s16.fit_panel, s16.rmspe, s16.p_value, s16.clean_pool, s16.prod
OLD = "Screen 2019–2024 (previous main spec)"
ANY = "Screen 2016–2022, at least one year covered"
KW = {OLD: dict(old_screen=True), ANY: dict(any_year=True)}
TERVAKOSKI = "161.12"
MIN_DONORS = 20   # below this, flag the check as having too few donors for a meaningful placebo p


def panel(S_wide, post_end):
    S = S_wide.loc[S_wide.index <= post_end].copy()
    S.columns = S.columns.astype(str)
    assert not S.isna().any().any(), "panel must be balanced"
    return S


def _placebo(args):
    S, c, others, pre, post = args
    g, _ = fit_panel(S, c, others, pre)
    return rmspe(g, pre), rmspe(g, post)


def run(S, pool, treat, post_end=POST_END, placebos=True):
    """Fit on panel S (already cut at post_end) and run in-space placebos (as in step 16)."""
    pre = [p for p in S.index if p < treat]
    post = [p for p in S.index if treat <= p <= post_end]
    gaps, w = fit_panel(S, TREATED, pool, pre)
    pre_r, post_r = rmspe(gaps, pre), rmspe(gaps, post)
    out = dict(n_donors=len(pool), n_pre_periods=len(pre), pre_rmspe=pre_r,
               att=float(gaps.loc[post].mean()), post_rmspe=post_r, ratio=post_r / max(pre_r, 1e-9))
    if placebos:
        jobs = [(S, c, [x for x in pool if x != c] + [TREATED], pre, post) for c in pool]
        with ProcessPoolExecutor() as ex:
            pl = np.array(list(ex.map(_placebo, jobs, chunksize=4)))
        p, p_all, n_keep = p_value(post_r, pre_r, pl[:, 0], pl[:, 1])
        out.update(p_value=p, p_value_all=p_all, n_placebos=len(pl), n_placebos_5x=n_keep)
    return out, w


def main():
    S_short = panel(pd.read_csv(PROCESSED / "series_short.csv", index_col=0), POST_END)
    assert [p for p in S_short.index if p < TREATMENT_PERIOD] == PRE_LAGS
    donors = ds.screened(sorted(c for c in S_short.columns if c != TREATED))
    prices = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
    S_long = panel(pd.read_csv(PROCESSED / "series_long.csv", index_col=0), POST_END)
    p19 = prod[(prod.year == 2019) & prod.supply_gwh.between(20, 100)]
    size_nids = set(p19.price_nid)

    # (check, panel, full-pool donors, treatment date, post end)
    old_full = ds.screened(sorted(c for c in S_short.columns if c != TREATED), old_screen=True)
    checks = [("Main spec", S_short, donors, TREATMENT_PERIOD, POST_END),
              (ANY, S_short, ds.screened(sorted(c for c in S_short.columns if c != TREATED), any_year=True),
               TREATMENT_PERIOD, POST_END),
              (OLD, S_short, old_full, TREATMENT_PERIOD, POST_END),
              ("In-time placebo 2014", panel(S_short, TREATMENT_PERIOD - 0.5), donors, 2014.0, TREATMENT_PERIOD - 0.5),
              ("Treatment 2017", S_short, donors, 2017.0, POST_END)]
    for bt in ["I", "II"]:
        P = prices[(prices.method == "new") & (prices.btype == bt)].pivot_table(index="period", columns="nid", values="price")
        P = panel(P.loc[P.index <= POST_END].dropna(axis=1), POST_END)
        assert TREATED in P.columns and [p for p in P.index if p < TREATMENT_PERIOD] == PRE_LAGS
        checks.append((f"Type {bt} price", P, ds.screened(sorted(c for c in P.columns if c != TREATED)),
                       TREATMENT_PERIOD, POST_END))
    checks.append(("Long series 2002–2022", S_long, ds.screened(sorted(c for c in S_long.columns if c != TREATED)),
                   TREATMENT_PERIOD, POST_END))
    checks.append(("Size-restricted (20–100 GWh)", S_short, [d for d in donors if d in size_nids], TREATMENT_PERIOD, POST_END))
    gas_share = covariates.cov["sh_gas"]
    gas = [d for d in donors if gas_share.get(d, 0) > 0.5]
    S_dm = S_short - S_short.loc[PRE_LAGS].mean()
    checks.append(("Demeaned, gas-majority donors", S_dm, gas, TREATMENT_PERIOD, POST_END))

    rows, loo_rows, wts = [], [], []

    def keep_w(check, pool_name, w, dropped=""):
        wts.extend(dict(check=check, pool=pool_name, dropped=dropped, donor=d, weight=round(float(v), 4))
                   for d, v in w.sort_values(ascending=False).items() if v > 1e-4)
    for name, S, full, treat, post_end in checks:
        clean = clean_pool(full, 0.10, **KW.get(name, {}))
        for pool_name, pool in [("Full", full), ("Clean (hr ≤ 10%)", clean)]:
            r, w = run(S, pool, treat, post_end)
            r.update(check=name, pool=pool_name, note="too few donors" if len(pool) < MIN_DONORS else "")
            rows.append(r)
            keep_w(name, pool_name, w)
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
            if name != "Main spec":
                continue
            # ---------- leave-one-out on this pool's main fit ----------
            drops = w[w > 1e-6].index.tolist()
            loo = []
            for d in drops:
                # placebos for every drop (2026-12-12; before, only for the min / max drops)
                rl, wl = run(S, [x for x in pool if x != d], treat, post_end)
                keep_w("Leave-one-out", pool_name, wl, dropped=d)
                loo.append(dict(pool=pool_name, dropped=d, weight=w[d], att=rl["att"], pre_rmspe=rl["pre_rmspe"],
                                ratio=rl["ratio"], p_value=rl["p_value"], p_value_all=rl["p_value_all"],
                                n_placebos_5x=rl["n_placebos_5x"],
                                tervakoski_weight=float(wl.get(TERVAKOSKI, 0.0))))
            L = pd.DataFrame(loo)
            L.insert(len(L.columns) - 1, "att_change", L.att - r["att"])   # keep tervakoski_weight last
            lo, hi = L.loc[L.att.idxmin()], L.loc[L.att.idxmax()]
            most = L.loc[L.att_change.abs().idxmax()]
            p_lo, p_hi = lo, hi                                              # placebos already run per drop
            loo_rows.append(L)
            rows.append(dict(check="Leave-one-out", pool=pool_name, n_donors=len(pool) - 1, n_drops=len(drops),
                             n_pre_periods=r["n_pre_periods"], pre_rmspe=float(L.pre_rmspe.median()),
                             pre_rmspe_min=float(L.pre_rmspe.min()), pre_rmspe_max=float(L.pre_rmspe.max()),
                             att=float(L.att.median()), att_min=lo.att, att_max=hi.att,
                             dropped_at_min=lo.dropped, dropped_at_max=hi.dropped,
                             p_value_at_min=p_lo["p_value"], p_value_at_max=p_hi["p_value"],
                             p_value_all_at_min=p_lo["p_value_all"], p_value_all_at_max=p_hi["p_value_all"],
                             n_placebos=len(pool) - 1, most_influential=most.dropped,
                             most_influential_change=most.att_change, note=""))
            print(rows[-1], flush=True)

    bal = RESULTS / "scm_balance_summary.csv"
    if bal.exists():
        b = pd.read_csv(bal).iloc[0]
        rows.append(dict(check="Covariates as predictors (step 15)", pool="Clean (hr ≤ 10%)", n_donors=int(b.n_donors),
                         n_pre_periods=len(PRE_LAGS), pre_rmspe=b.pre_rmspe, att=b.att_eur_mwh, post_rmspe=b.post_rmspe,
                         ratio=b.ratio, p_value=b.get("p_value", np.nan), p_value_all=b.get("p_value_all", np.nan),
                         n_placebos=b.get("n_placebos", np.nan), n_placebos_5x=b.get("n_placebos_5x", np.nan),
                         note="clean pool with complete covariates; equal V"))
    R = pd.DataFrame(rows)
    order = ["Main spec", ANY, OLD, "In-time placebo 2014", "Treatment 2017", "Leave-one-out", "Type I price", "Type II price",
             "Long series 2002–2022", "Size-restricted (20–100 GWh)", "Demeaned, gas-majority donors",
             "Covariates as predictors (step 15)"]
    R["_o"] = R.check.map(order.index)
    R = R.sort_values(["_o", "pool"], kind="stable").drop(columns="_o")
    cols = ["check", "pool", "n_donors", "n_drops", "n_pre_periods", "pre_rmspe", "att", "post_rmspe", "ratio",
            "p_value", "p_value_all", "n_placebos", "n_placebos_5x", "att_min", "att_max", "dropped_at_min",
            "dropped_at_max", "p_value_at_min", "p_value_at_max", "p_value_all_at_min", "p_value_all_at_max",
            "pre_rmspe_min", "pre_rmspe_max", "most_influential", "most_influential_change", "note"]
    R = R[cols]
    R.round(4).to_csv(RESULTS / "scm_robustness_clean.csv", index=False)
    pd.concat(loo_rows).round(4).to_csv(RESULTS / "scm_robustness_clean_loo.csv", index=False)
    pd.DataFrame(wts).to_csv(RESULTS / "scm_robustness_clean_weights.csv", index=False)   # donor weights per fit (> 0.0001)

    md = ["| Check | Pool | Donors | Pre-RMSPE | ATT (€/MWh) | p | p (all placebos) |", "|---|---|---:|---:|---:|---:|---:|"]
    for t in R.itertuples():
        if t.check == "Leave-one-out":
            md.append(f"| Leave-one-out ({int(t.n_drops)} drops) | {t.pool} | {t.n_donors} | "
                      f"{t.pre_rmspe_min:.2f}–{t.pre_rmspe_max:.2f} | {t.att_min:+.2f} to {t.att_max:+.2f} | "
                      f"{t.p_value_at_min:.2f} / {t.p_value_at_max:.2f} | {t.p_value_all_at_min:.2f} / {t.p_value_all_at_max:.2f} |")
        else:
            flag = " ⚠ too few donors" if t.note == "too few donors" else ""
            md.append(f"| {t.check}{flag} | {t.pool} | {t.n_donors} | {t.pre_rmspe:.2f} | {t.att:+.2f} | "
                      f"{t.p_value:.2f} | {t.p_value_all:.2f} |")
    loo = R[R.check == "Leave-one-out"]
    md += ["", "Main spec: Type III price, all pre-period prices as predictors, equal V, treatment Jan 2016, post period "
           "Jan 2016 – Jan 2022. Every pool keeps only donors whose hr_share can be checked in every year "
           "2016–2022 (own rows or, year by year, the network or company total reporting them after a merger; "
           "donor_screen.md). Clean "
           "pool: donors with hr_share > 10% in any year 2016–2022 dropped, applied to each check's own donors. "
           "Screen 2019–2024 (previous main spec): the main spec with the previous screen (max hr_share 2019–2024, "
           "own rows else the merged-into network), as reported before 2026-12-11. Screen 2016–2022, at least one year covered: "
           "the 2016–2022 screen keeping donors covered in only some of the 7 years (rule before the full-coverage decision). p: share of in-space placebos with post-period "
           "RMSPE at least Mäntsälä's, (1 + #≥)/(1 + n), among placebos with pre-RMSPE ≤ 5× Mäntsälä's; p (all "
           "placebos): every placebo. "
           "In-time placebo 2014: post period Jan 2014 – Jul 2015. Demeaned, gas-majority: donors with > 50% gas in "
           "their 2010–2015 fuel mix, every unit's 2010–2015 mean price subtracted before fitting. ⚠ too few donors: "
           f"fewer than {MIN_DONORS} donors, so the smallest attainable p is 1/(donors + 1) and the placebo p says little. "
           "Covariates as predictors: from step 15 (clean donors with complete kept covariates, equal V).",
           "",
           "Leave-one-out: every donor with positive weight in the main fit dropped in turn; the ATT range is min to max, "
           "p is shown for the min-ATT / max-ATT drop. "
           + " ".join(f"{t.pool}: min when dropping {t.dropped_at_min}, max when dropping {t.dropped_at_max}; "
                      f"largest move {t.most_influential} ({t.most_influential_change:+.2f})." for t in loo.itertuples())]
    (RESULTS / "scm_robustness_clean.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
