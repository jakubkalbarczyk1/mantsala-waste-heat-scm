"""Step 16: full vs clean donor pools side by side, hr_share cutoff sensitivity, and the minimum
detectable effect (advisor feedback 2026-10-31, docs/ADVISOR_FEEDBACK.md).

Pools (screening rule 2026-12-11, src/donor_screen.py): every pool keeps only donors whose hr_share can be
checked in every year of the post-treatment window 2016-2022, year by year from their own production rows
or from the network or company total that reports them in that year after a merger. Full pool = all screened
donors (120 of 127); clean pools also drop donors whose screened hr_share exceeds a cutoff (5%, 10%, 15%) in
any year 2016-2022. Main spec: the 10% clean pool (75 donors), side by side with the full pool. The clean pool is motivated by contamination only: a donor that adopted heat
recovery itself is partly treated, so it is not a valid counterfactual for Mäntsälä.
Robustness rows on the pool definition: own rows in every year 2016-2022 (no successors), zero-hr successors
only, the main clean pool without Juankoski (the heaviest successor-screened donor), the 2016-2022 screen
with at least one covered year (77 clean / 123 full), the previous screen (max
hr_share 2019-2024, rule of 2026-12-02: 73 clean / 122 full), and the pre-2026-12-02 pools that kept
unscreenable donors (81 clean / 127 full).
Every pool: all 11 pre-period prices (config.PRE_LAGS), equal V, scpi_pkg simplex weights, in-space placebos.

Inference (2026-11-09): in-space placebos ranked on post-period RMSPE, keeping placebos whose
pre-RMSPE is at most 5x Mäntsälä's (src/scm_scpi.py placebo_p). The post/pre ratio is no longer used:
with scpi_pkg's exact weights some placebos fit the pre-period perfectly and their ratio explodes.

Minimum detectable effect (MDE): add a constant effect d to Mäntsälä's post-period prices. The
pre-period, and hence the donor weights, are unchanged, so Mäntsälä's gap shifts by d while the
placebo RMSPEs stay fixed. The MDE is the smallest |d| at which Mäntsälä's post-RMSPE reaches
p <= 0.10 (and <= 0.05), for a price cut (d < 0) and a price rise (d > 0), with the 5x filter and
with all placebos.

Input:  data/processed/series_short.csv, production_panel.csv
Output: outputs/results/donor_screen.csv / .md     (per-donor screen 2016-2022: years covered, source, max hr_share)
        outputs/results/scm_pool_cutoffs.csv   (one row per pool: donors, pre-RMSPE, ATT, post-RMSPE, p)
        outputs/results/scm_pool_mde.csv       (MDE per pool, sign, alpha, placebo set)
        outputs/results/scm_pool_cutoffs.md    (formatted side-by-side table)
        outputs/results/scm_pool_cutoffs_weights.csv (donor weights per pool)
"""
import warnings
import numpy as np
import pandas as pd
import scm_scpi as sc
import donor_screen as ds
from config import PROCESSED, RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

warnings.filterwarnings("ignore")
CUTOFFS = [0.05, 0.10, 0.15]
ALPHAS = [0.10, 0.05]

S = pd.read_csv(PROCESSED / "series_short.csv", dtype={"period": float}).set_index("period")
S.columns = S.columns.astype(str)
S = S.loc[S.index <= POST_END]
PRE = sorted(p for p in S.index if p < TREATMENT_PERIOD)
POST = sorted(p for p in S.index if p >= TREATMENT_PERIOD)
assert PRE == PRE_LAGS

long = S.stack().reset_index()
long.columns = ["period", "unit", "price"]
ALL_DONORS = sorted(c for c in S.columns if c != TREATED)
donors = ds.screened(ALL_DONORS)          # full pool under the screening rule (120)
assert len(ALL_DONORS) == 127 and len(donors) == 120

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
SPECIALS = [("price", [y], "mean") for y in PRE_LAGS]


def fit_panel(S_wide, treated, ctrls, pre):
    """scpi_pkg simplex SCM (src/scm_scpi.py) on any wide panel (rows = periods, columns = units), matching
    every pre-period price with equal weight. Returns (gaps over all periods, donor weights).
    Used by steps 15, 17, 18."""
    return sc.fit(S_wide, treated, ctrls, pre)


def fit(treated, ctrls):
    return fit_panel(S, treated, ctrls, PRE)[0]


def clean_pool(pool, cutoff=0.10, **kw):
    """Screened donors (src/donor_screen.py) whose hr_share is <= `cutoff` in every year 2016-2022 (full coverage required)."""
    return ds.clean_pool(pool, cutoff, **kw)


def legacy_clean_pool(pool, cutoff=0.10):
    """Pre-2026-12-02 rule: drop donors with own hr_share 2019-2024 > cutoff; donors without production data kept."""
    return [d for d in pool if not (d in ds.OWN_HR.index and ds.OWN_HR[d] > cutoff)]


def rmspe(g, periods):
    return float(np.sqrt((g.loc[periods] ** 2).mean()))


def p_value(post_t, pre_t, pl_pre, pl_post):
    """Placebo p-values on post-period RMSPE (src/scm_scpi.py): (p with the 5x pre-fit filter, p with all
    placebos, number of placebos kept by the filter)."""
    return sc.placebo_p(post_t, pre_t, pl_pre, pl_post)


def mde(gaps, pl_pre, pl_post, sign, alpha, use_filter=True, step=0.01, max_d=60.0):
    """Smallest |d| (EUR/MWh) such that shifting the post-period gap by sign*d gives p <= alpha.
    The weights, Mantsala's pre-RMSPE and the placebo RMSPEs do not depend on d."""
    pre_r = rmspe(gaps, PRE)
    for d in np.arange(0, max_d + step, step):
        g = gaps.copy()
        g.loc[POST] += sign * d
        p, p_all, _ = p_value(rmspe(g, POST), pre_r, pl_pre, pl_post)
        if (p if use_filter else p_all) <= alpha:
            return round(float(d), 2)
    return np.nan  # not attainable (e.g. too few placebos for this alpha)


def placebo_rmspe(pool, S_wide=None, pre=None, post=None):
    """Pre- and post-RMSPE of every in-space placebo (each donor treated, Mantsala moved to the donors)."""
    S_wide = S if S_wide is None else S_wide
    pre, post = (PRE if pre is None else pre), (POST if post is None else post)
    out = []
    for c in pool:
        g, _ = fit_panel(S_wide, c, [x for x in pool if x != c] + [TREATED], pre)
        out.append((rmspe(g, pre), rmspe(g, post)))
    return np.array(out)


def main():
    T = ds.table(ALL_DONORS)
    T.round(4).to_csv(RESULTS / "donor_screen.csv", index=False)
    yrs = [f"hr_{y}" for y in ds.YEARS]
    pc = lambda v: "–" if pd.isna(v) else f"{v:.1%}"
    tmd = ["| Donor | Name | Years covered | " + " | ".join(str(y) for y in ds.YEARS) + " | Max hr_share 2016–2022 | Status | Successor years | Source |",
           "|---|---|---:|" + "---:|" * len(yrs) + "---:|---|---|---|"]
    show = T[(T.own_years < len(ds.YEARS))]
    for t in show.itertuples():
        flag = " ⚠" if 0 < t.years_covered < len(ds.YEARS) else ""
        tmd.append(f"| {t.nid} | {t.name or '–'} | {t.years_covered}{flag} | "
                   + " | ".join(pc(getattr(t, y)) for y in yrs)
                   + f" | {pc(t.max_hr_share_2016_2022)} | {t.status} | {t.successor_years or '–'} | {t.source or '–'} |")
    tmd += ["", f"Donors in the 127-network price panel that do not have their own production rows in all 7 years "
            f"2016–2022 ({len(show)}); the other {len(T) - len(show)} donors do, and are listed with their yearly values "
            f"in donor_screen.csv. Each donor-year uses the donor's own row if it exists, otherwise the network that "
            f"reports it in that year. ⚠: covered in some but not all 7 years (dropped from every pool under the full-coverage rule). "
            f"Screened donors: {len(donors)}; clean (hr_share ≤ 10%): {len(clean_pool(donors))}; unscreenable: "
            f"{int((T.years_covered < len(ds.YEARS)).sum())} ({int((T.years_covered == 0).sum())} with no data, "
            f"{int(((T.years_covered > 0) & (T.years_covered < len(ds.YEARS))).sum())} partially covered). Rule and sources: src/donor_screen.py, docs/DATA_NOTES.md."]
    (RESULTS / "donor_screen.md").write_text("\n".join(tmd) + "\n", encoding="utf-8")

    pools = {"Full pool": donors}
    for c in CUTOFFS:
        pools[f"Exclude hr_share > {c:.0%}"] = clean_pool(donors, c)
    # robustness on the pool definition (clean = 10% cutoff)
    pools["Clean, own rows in every year 2016–2022 (no successors)"] = clean_pool(ALL_DONORS, 0.10, own_only=True)
    pools["Clean, zero-hr successors only"] = clean_pool(ALL_DONORS, 0.10, zero_successors_only=True)
    pools["Clean, without Juankoski (034.01)"] = [d for d in clean_pool(donors, 0.10) if d != "034.01"]
    pools["Clean, screen 2016–2022, at least one year covered"] = clean_pool(ALL_DONORS, 0.10, any_year=True)
    pools["Full, screen 2016–2022, at least one year covered"] = ds.screened(ALL_DONORS, any_year=True)
    pools["Clean, screen 2019–2024 (previous main spec)"] = clean_pool(ALL_DONORS, 0.10, old_screen=True)
    pools["Full, screen 2019–2024 (previous main spec)"] = ds.screened(ALL_DONORS, old_screen=True)
    pools["Clean, unscreened kept (pre-2026-12-02)"] = legacy_clean_pool(ALL_DONORS, 0.10)
    pools["Full, unscreened kept (pre-2026-12-02)"] = ALL_DONORS

    rows, mdes, wts = [], [], []
    for name, pool in pools.items():
        gaps, w = fit_panel(S, TREATED, pool, PRE)
        wts += [dict(pool=name, donor=d, weight=round(float(v), 4)) for d, v in w.sort_values(ascending=False).items() if v > 1e-4]
        pre_r, post_r = rmspe(gaps, PRE), rmspe(gaps, POST)
        pl = placebo_rmspe(pool)
        p, p_all, n_keep = p_value(post_r, pre_r, pl[:, 0], pl[:, 1])
        rows.append(dict(pool=name, n_donors=len(pool), pre_rmspe=round(pre_r, 3),
                         att_eur_mwh=round(float(gaps.loc[POST].mean()), 2), post_rmspe=round(post_r, 3),
                         p_value=round(p, 3), n_placebos_5x=n_keep, p_value_all=round(p_all, 3),
                         n_placebos_perfect_fit=int((pl[:, 0] < sc.PRE_TOL).sum())))
        print(rows[-1], flush=True)
        for placebos, use_filter in [("pre-RMSPE <= 5x", True), ("all", False)]:
            for alpha in ALPHAS:
                for sign, label in [(-1, "price cut"), (1, "price rise")]:
                    mdes.append(dict(pool=name, placebos=placebos, alpha=alpha, direction=label,
                                     mde_eur_mwh=mde(gaps, pl[:, 0], pl[:, 1], sign, alpha, use_filter)))
    res, M = pd.DataFrame(rows), pd.DataFrame(mdes)
    res.to_csv(RESULTS / "scm_pool_cutoffs.csv", index=False)
    M.to_csv(RESULTS / "scm_pool_mde.csv", index=False)
    pd.DataFrame(wts).to_csv(RESULTS / "scm_pool_cutoffs_weights.csv", index=False)   # donor weights per pool (> 0.0001)

    cut = M[(M.placebos == "pre-RMSPE <= 5x") & (M.direction == "price cut")].pivot(index="pool", columns="alpha", values="mde_eur_mwh")
    md = ["| Donor pool | Donors | Pre-RMSPE | ATT (€/MWh) | Post-RMSPE | p | Placebos kept | p (all placebos) | MDE cut, p≤0.10 | MDE cut, p≤0.05 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for t in res.itertuples():
        md.append(f"| {t.pool} | {t.n_donors} | {t.pre_rmspe:.2f} | {t.att_eur_mwh:+.2f} | {t.post_rmspe:.2f} | "
                  f"{t.p_value:.2f} | {t.n_placebos_5x} | {t.p_value_all:.2f} | {cut.loc[t.pool, 0.10]:.2f} | "
                  f"{cut.loc[t.pool, 0.05]:.2f} |")
    md += ["", "Predictors: all 11 semiannual prices Jul 2010 – Jul 2015, equal V, scpi_pkg simplex weights; post "
           "period Jan 2016 – Jan 2022. Every pool keeps only donors whose hr_share can be checked in every year "
           "2016–2022 (own rows or, year by year, the network or company total reporting them after a merger; "
           "donor_screen.md), except the \"at least one year covered\" rows (also keep donors covered in only some "
           "years), the \"screen 2019–2024\" rows (previous rule: max hr_share 2019–2024) and the two \"unscreened "
           "kept\" rows. "
           "hr_share pools drop donors whose heat recovery share exceeds the cutoff in any year 2016–2022. p: share of in-space placebos with post-period RMSPE at least Mäntsälä's, "
           "(1 + #≥)/(1 + n), among placebos whose pre-RMSPE is at most 5× Mäntsälä's; p (all placebos) uses "
           "every placebo. MDE: smallest constant post-period price cut that makes Mäntsälä's post-RMSPE "
           "significant at the given level with the 5× filter (price rises and the all-placebo version are in "
           "scm_pool_mde.csv). Mäntsälä's pre-2016 energy fee was about 95.5 €/MWh."]
    (RESULTS / "scm_pool_cutoffs.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
