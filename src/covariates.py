"""Covariates for the balance table and the gas-majority check (plain module, not a pipeline step).

Imported by step 15 (Table 2: KEPT, cov_values, prod) and step 18 (Appendix D: cov["sh_gas"]) and by step 27
(in-text numbers). Covariates are 2010-2015 averages from production_panel.csv (fixed-fee share from
prices_long.csv). Donors with no production row in 2010-2015 are missing. Donors whose 2010-2015 production
rows are totals for a multi-network company (e.g. 141.01 Lumijoki = all of Oulun Seudun Sähkö) are missing
for level variables (log supply, network km) but kept for ratio variables (fuel shares, CHP, purchased-heat
share, density, fee share); cov_values() applies that rule and the proxies documented in docs/DATA_NOTES.md.

Until 2026-12-12 this was step 19, which also ran the covariate screen (covariate_screen.csv,
covariate_balance_main.csv; docs/COVARIATES.md). The screen is in archive/src/19_covariate_screen.py and
reproduces at tag history-2026-12.
"""
import numpy as np
import pandas as pd
import donor_screen as ds
from config import PROCESSED, TREATED as T, TREATMENT_PERIOD, POST_END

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
