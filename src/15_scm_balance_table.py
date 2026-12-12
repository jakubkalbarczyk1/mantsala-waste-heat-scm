"""Step 15: covariate balance table for the synthetic Mäntsälä behind the headline estimate.

Rebuilt 2026-11-08 (docs/COVARIATES.md). The table describes the MAIN-SPEC synthetic: scpi_pkg weights
from step 16's fit (75 screened clean donors, all 11 pre-period prices, equal V), applied to each kept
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
        outputs/results/scm_balance_proxies.csv    (donors on proxy rule 2 or 3, missing, Lumijoki check)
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
assert len(POOL) == 75

LABELS = {"log_supply": ("Log heat supply", "log GWh"), "chp": ("CHP production", "share of years"),
          "density_mwh_m": ("Heat density", "MWh/m"),
          "fixed_fee_share": ("Fixed-fee share of Type III price", "share"),
          "pre_mean_price": ("Pre-period mean price", "€/MWh")}
assert list(LABELS) == s19.KEPT
COVS = [c for c in s19.KEPT if c != "pre_mean_price"]       # pre-period mean price is a price predictor
VALS = {c: s19.cov_values(c) for c in s19.KEPT}


# ---------------- one proxy rule for the balance table (2026-12-12, docs/DATA_NOTES.md) ----------------
# BALANCE TABLE ONLY: the covariates-as-predictors fit below keeps step 19's values (VALS), so its pool
# and results are unchanged. For each donor and each production covariate (log supply, CHP, density):
#   1. own 2010-2015 rows (a company row counts as own only if the company had one priced network in
#      2010-2015 in the price file);
#   2. otherwise own rows from the nearest years after 2015 (up to six years, the length of 2010-2015);
#   3. otherwise the company total allocated by the donor's share of the company's installed heat capacity
#      in the 2010 plant list (Table 4, Vuositaulukot10.xls). Log supply = mean log company supply + log
#      share; ratio variables (CHP, density) take the company value, since one common share leaves a
#      ratio unchanged. Capacity is not output: rule-3 values are rough (Lumijoki check, DATA_NOTES).
#   Otherwise missing. Price-based covariates (fixed-fee share, pre-period mean price) are always own.
PROD_COVS = ["log_supply", "chp", "density_mwh_m"]
NAMES = {"141.01": "Lumijoki", "085.03": "Suomu", "162.01": "Inari", "152.13": "Hammaslahti"}
# Rule-3 plant attribution, by plant name in the 2010 plant list. Kouvola (038.01 / 038.02) is not
# attributable (its plants cannot be split between keskusta and taajama), so those stay missing.
RULE3_PLANTS = {"162.01": ["Inari"], "085.03": ["Suomu"],
                "085.01": ["Turvelaitos", "Seinälä", "Ammattikoulu", "KeVo"],
                "071.01": ["Kapernaumi", "Kasperi", "Epoks"],
                "071.02": ["Peräseinäjoki Koulutie", "Peräseinäjoki Metallitie"],
                "019.03": ["Reposaari"],
                "154.01": ["Kabelgränds Värmecentral", "Björknäs biovärmecentral", "Björknäs kraftvärmeverk"]}
VALIDATE = {"141.01": ["Lumijoki, Hopearanta"]}       # Lumijoki: rule 3 computed only to check rule 2


def plant_list(co):
    from config import RAW_PRODUCTION
    t4 = pd.read_excel(RAW_PRODUCTION / "Vuositaulukot10.xls", sheet_name="Taul4", header=None)
    start = t4.index[t4[1].astype(str).str.strip() == co][0]
    out = []
    for i in range(start + 1, len(t4)):
        if pd.isna(t4.at[i, 2]) or pd.notna(t4.at[i, 1]):
            break
        out.append((str(t4.at[i, 2]).strip(), float(t4.at[i, 8])))
    return out


def proxy_values(units):
    prod = s19.prod.drop_duplicates(["nid", "year", "price_nid"])
    pr = pd.read_csv(s19.PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
    pr = pr[pr.period.between(2010, 2015.5)]
    n_priced = pr.nid.drop_duplicates().str.split(".").str[0].value_counts()
    vals, rows = {c: {} for c in PROD_COVS}, []
    for d, check in [(u, False) for u in units] + [(u, True) for u in VALIDATE]:
        co = d.split(".")[0]
        r = prod[prod.price_nid == d]
        own = r[(r.nid == d) | ((r.nid == co) & (n_priced.get(co, 0) == 1))]
        own_pre, own_post = own[own.year.between(2010, 2015)], own[own.year > 2015]
        if check:
            rule = "validation"
        elif len(own_pre):
            rule = "1"
        elif len(own_post):
            rule = "2"
        elif d in RULE3_PLANTS:
            rule = "3"
        else:
            rule = "missing"
        info = dict(donor=d, rule=rule)
        if rule == "1":
            for c in PROD_COVS:
                vals[c][d] = own_pre[c].mean()
            info.update(years=f"{own_pre.year.min():.0f}–{own_pre.year.max():.0f} ({own_pre.year.nunique()})")
        elif rule == "2":
            yrs = sorted(own_post.year.unique())[:6]
            sub = own_post[own_post.year.isin(yrs)]
            for c in PROD_COVS:
                vals[c][d] = sub[c].mean()
            info.update(years=f"{min(yrs):.0f}–{max(yrs):.0f} ({len(yrs)})",
                        supply_gwh=round(float(sub.supply_gwh.mean()), 2))
        if rule in ("3", "validation"):
            comp = prod[(prod.nid == co) & prod.year.between(2010, 2015)].drop_duplicates(["nid", "year"])
            plants = plant_list(co)
            names = (RULE3_PLANTS | VALIDATE)[d]
            mw = sum(m for n, m in plants if n in names)
            tot = sum(m for _, m in plants)
            assert mw > 0 and all(any(n == p for p, _ in plants) for n in names), (d, names)
            share = mw / tot
            info.update(years=f"{comp.year.min():.0f}–{comp.year.max():.0f} ({comp.year.nunique()})",
                        company=co, plant_mw=mw, company_mw=tot, capacity_share=round(share, 4),
                        company_supply_gwh=round(float(comp.supply_gwh.mean()), 2),
                        supply_gwh=round(float(np.exp(comp.log_supply.mean() + np.log(share))), 2))
            if rule == "3":
                vals["log_supply"][d] = comp.log_supply.mean() + np.log(share)
                vals["chp"][d] = comp.chp.mean()
                vals["density_mwh_m"][d] = comp.density_mwh_m.mean()
            else:
                own20 = prod[(prod.nid == d) & prod.year.between(2020, 2024)].drop_duplicates(["nid", "year"])
                info.update(own_2020_2024_supply_gwh=round(float(own20.supply_gwh.mean()), 2))
        rows.append(info)
    return {c: pd.Series(v, dtype=float).dropna() for c, v in vals.items()}, pd.DataFrame(rows)


PV, PROXY_TABLE = proxy_values(POOL)
VALS_TABLE = {c: (PV[c] if c in PROD_COVS else VALS[c]) for c in s19.KEPT}
for c in PROD_COVS:                                    # Mäntsälä keeps its step-19 value (company rows incl. Saari)
    VALS_TABLE[c].loc[TREATED] = VALS[c][TREATED]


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
        v = VALS_TABLE[c]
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
    w_all = W.reindex(POOL).fillna(0)
    pt = PROXY_TABLE.assign(weight=PROXY_TABLE.donor.map(w_all).round(4))
    pt = pt[pt.rule != "1"].sort_values(["rule", "weight"], ascending=[True, False])
    pt.to_csv(RESULTS / "scm_balance_proxies.csv", index=False)
    v = pt[pt.rule == "validation"].iloc[0]
    print(pt.to_string(index=False), flush=True)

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
           "average is unweighted. Fixed-fee share and pre-period mean price come from each donor's own prices. "
           "For log supply, CHP and density one proxy rule applies (docs/DATA_NOTES.md): (1) the donor's own "
           "2010–2015 production rows (a company row counts as own only if the company had one priced network in "
           "2010–2015); (2) otherwise its own rows from the nearest years after 2015 (up to six years); (3) otherwise "
           "the company total allocated by the donor's share of the company's installed heat capacity in the 2010 "
           "plant list (log supply; CHP and density take the company value). Capacity shares are rough: capacity "
           "is not output, and the one check available (Lumijoki, below) is off by a factor of about three. "
           "Weighted donors not on rule 1: "
           + "; ".join(f"{NAMES.get(t.donor, t.donor)} ({t.donor}, w {t.weight:.3f}): rule {t.rule}, "
                       + (f"own {t.years}" if t.rule == "2" else
                          f"{t.capacity_share:.1%} of company {t.company}'s capacity ({t.plant_mw:g} of {t.company_mw:g} MW)")
                       for t in pt[(pt.weight > 0) & pt.rule.isin(["2", "3"])].itertuples())
           + f". Rule 2 or 3 is used for {int(pt.rule.isin(['2', '3']).sum())} of the {len(POOL)} donors in all; "
           f"{int((pt.rule == 'missing').sum())} stay missing (Kouvola 038.01 / 038.02: plants not attributable "
           "between its networks). CHP is the share of 2010–2015 years with CHP production. Mäntsälä's production "
           "values are company rows and include the small Saari network (114.02). "
           f"Check of rule 3 on Lumijoki: {v.supply_gwh:.1f} GWh from the Oulun Seudun Sähkö total "
           f"({v.capacity_share:.1%} of capacity) vs {v.own_2020_2024_supply_gwh:.1f} GWh own 2020–2024 supply.",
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
