"""Step 19: covariate screen for the balance table (week 9, docs/COVARIATES.md).

For each candidate covariate (2010-2015 average): Mäntsälä's value, donor coverage in the 73-donor
clean pool (screened, src/donor_screen.py), the cost in donors and pre-period fit of using it, and its value for the main-spec
synthetic Mäntsälä (11 pre-period prices, equal V, scpi_pkg weights).
No ATT is computed here on purpose: the covariate set is chosen on price channel and measurement,
not on what it does to the estimate (#biasmitigation).

Rules
- Covariates are 2010-2015 averages from production_panel.csv (fixed-fee share from prices_long.csv).
- Donors with no production row in 2010-2015 are missing.
- Donors whose 2010-2015 production rows are totals for a multi-network company (e.g. 141.01
  Lumijoki = all of Oulun Seudun Sähkö) are missing for level variables (log supply, network km)
  but kept for ratio variables (fuel shares, CHP, purchased-heat share, density, fee share).
- Fit cost: pre-RMSPE of the lags-only fit on the donors that have the covariate, and of the fit with
  the covariate added at 10% of total V (lags share the other 90% equally); the covariate is scaled by
  its std across units and the lags by their pooled std.
- Weights: scpi_pkg simplex SCM through src/scm_scpi.py. The covariate set and company-total rule
  defined here are imported by steps 15 and 18.

Output: outputs/results/covariate_screen.csv, outputs/results/covariate_balance_main.csv
"""
import numpy as np
import pandas as pd
import scm_scpi as sc
import donor_screen as ds
from config import PROCESSED, RESULTS, TREATED as T, TREATMENT_PERIOD, POST_END

S = pd.read_csv(PROCESSED / "series_short.csv", dtype={"period": float}).set_index("period")
S.columns = S.columns.astype(str)
S = S.loc[S.index <= POST_END]
PRE = [p for p in S.index if p < TREATMENT_PERIOD]

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
# main-spec clean pool: screened donors (src/donor_screen.py) with hr_share <= 10% in every year 2016-2022 (covered in all 7 years)
donors = ds.clean_pool([d for d in sorted(S.columns) if d != T], 0.10)
assert len(donors) == 75

prod["log_supply"] = np.log(prod.supply_gwh.where(prod.supply_gwh > 0))
prod["sh_oil_coal"] = prod.sh_oil + prod.sh_coal
pre = prod[prod.year.between(2010, 2015)]

pr = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
p3 = pr[(pr.btype == "III") & (pr.period >= PRE[0]) & (pr.period < TREATMENT_PERIOD)].copy()
p3["fixed_fee_share"] = p3.fixed / (p3.energy + p3.fixed)

CANDS = ["sh_gas", "sh_oil_coal", "sh_peat", "sh_bio", "log_supply", "chp", "purch_share",
         "network_km", "density_mwh_m", "heat_per_cust_mwh", "network_age", "loss_rate",
         "dwelling_cust_share"]
LEVELS = {"log_supply", "network_km"}
cov = {c: pre.dropna(subset=[c]).groupby("price_nid")[c].mean() for c in CANDS}
cov["fixed_fee_share"] = p3.groupby("nid").fixed_fee_share.mean()
cov["seasonal_tariff"] = p3.assign(s=p3.seasonal.astype(str) == "True").groupby("nid").s.max().astype(float)
cov["pre_mean_price"] = S.loc[PRE].mean()

# Proxies for the two weighted main-spec donors without usable 2010-2015 production rows (2026-12-02,
# docs/DATA_NOTES.md). Hammaslahti (152.13): owned by Vapo since 2009 but left out of Vapo's production
# reporting until 2016 (company total = sum of listed networks), so 2016-2018 own rows stand in for
# 2010-2015. Lumijoki (141.01): 2010-2019 production is an Oulun Seudun Sähkö company total, so its own
# 2020-2024 supply stands in for log supply (ratio variables keep the company-total rule).
# Suomu (085.03) has no production rows of its own; it is reported only in the Kemijärven Energia ja Vesi
# company total (085), so the company-total rule applies: ratio variables from 085, level variables missing.
COMPANY_ROWS = {"085.03": "085"}
for _d, _co in COMPANY_ROWS.items():
    for _c in CANDS:
        if _c not in LEVELS and _co in cov[_c].index and _d not in cov[_c].index:
            cov[_c].loc[_d] = cov[_c][_co]

PROXY_ROWS = {"152.13": (prod[(prod.nid == "152.13") & prod.year.between(2016, 2018)], CANDS),
              "141.01": (prod[(prod.nid == "141.01") & prod.year.between(2020, 2024)], ["log_supply"])}
PROXIED = {}
for _d, (_rows, _cols) in PROXY_ROWS.items():
    assert len(_rows), _d
    for _c in _cols:
        if _d not in cov[_c].index or pd.isna(cov[_c].get(_d)) or _c in LEVELS:
            _v = _rows[_c].dropna().mean()
            if pd.notna(_v):
                cov[_c].loc[_d] = _v
                PROXIED.setdefault(_d, []).append(_c)

nets_per_co = pd.Series([c.split(".")[0] for c in S.columns]).value_counts()
agg = set()
for d in donors:
    r = pre[pre.price_nid == d]
    if len(r) and (r.nid != d).any() and nets_per_co.get(d.split(".")[0], 1) > 1 \
            and not r.nid.str.contains(r"\.").all():
        agg.add(d)


# Kept set (docs/COVARIATES.md, decisions 2026-11-08); used by step 15
# 2026-12-02 (Jakub): fuel shares (gas, oil + coal, peat, wood) and purchased-heat share dropped from the
# balance table and the covariates-as-predictors fit. Fuel shares are still computed (cov) and used by the
# gas-majority robustness check in step 18.
KEPT = ["log_supply", "chp", "density_mwh_m", "fixed_fee_share", "pre_mean_price"]


def cov_values(c):
    """2010-2015 value of covariate c per unit, with the company-total rule applied to level variables."""
    v = cov[c].copy()
    if c in LEVELS:
        v = v.drop([d for d in agg if d in v.index and c not in PROXIED.get(d, [])])
    return v


def solve(ctrl, extra=None, lam=0.0):
    """scpi_pkg simplex SCM (src/scm_scpi.py) on the 11 pre-period prices, optionally with one covariate at
    share `lam` of V. Returns (weights array, pre-RMSPE, gaps)."""
    covs = None if extra is None else extra.reindex([T] + ctrl).astype(float).to_frame("cov")
    gap, w = sc.fit(S, T, ctrl, PRE, covs=covs, theta=lam if covs is not None else 0.0)
    return w.values, float(np.sqrt((gap.loc[PRE] ** 2).mean())), gap


def main():
    w81, r81, gap81 = solve(donors)
    W = pd.Series(w81, donors)
    rows, bal = [], []
    for c, v in cov.items():
        v = v.copy()
        if c in LEVELS:
            v = v.drop([d for d in agg if d in v.index])
        have = [d for d in donors if d in v.index and pd.notna(v[d])]
        dv = v.reindex(have)
        ok = pd.notna(v.get(T)) and dv.std() > 0
        wc = W.reindex(have).fillna(0)
        rows.append(dict(
            covariate=c, mantsala=v.get(T), donor_mean=dv.mean(), donor_min=dv.min(), donor_max=dv.max(),
            mantsala_pctile=(dv < v.get(T)).mean() * 100, n_donors=len(have),
            pre_rmspe_main=r81, pre_rmspe_donors_with_data=solve(have)[1],
            pre_rmspe_with_cov_10pct_V=solve(have, v, 0.10)[1] if ok else np.nan))
        bal.append(dict(covariate=c, mantsala=v.get(T),
                        synthetic=float((wc * dv).sum() / wc.sum()) if wc.sum() > 0 else np.nan,
                        donor_mean=dv.mean(), synth_weight_with_data=wc.sum()))
    pd.DataFrame(rows).round(3).to_csv(RESULTS / "covariate_screen.csv", index=False)
    pd.DataFrame(bal).round(3).to_csv(RESULTS / "covariate_balance_main.csv", index=False)

    gas = [d for d in donors if cov["sh_gas"].get(d, 0) > 0.5]
    Sd = S - S.loc[PRE].mean()
    gap_d, _ = sc.fit(Sd, T, gas, PRE)   # demeaned prices, equal V
    synth = S[T] - gap81
    print(f"main spec (scpi_pkg): pre-RMSPE {r81:.3f}")
    print(f"company-aggregate donors: {sorted(agg)}, main-spec weight {W.reindex(list(agg)).fillna(0).sum():.3f}")
    print(f"gas-majority donors (n={len(gas)}): levels pre-RMSPE {solve(gas)[1]:.2f}; "
          f"demeaned pre-RMSPE {np.sqrt((gap_d.loc[PRE] ** 2).mean()):.2f}")
    print("Mäntsälä vs synthetic, Type III €/MWh:")
    print(pd.DataFrame({"mantsala": S[T], "synthetic": synth}).loc[2014.5:2018.0].round(2).to_string())
    print(pd.read_csv(RESULTS / "covariate_screen.csv").to_string(index=False))
    print(pd.read_csv(RESULTS / "covariate_balance_main.csv").to_string(index=False))


if __name__ == "__main__":
    main()
