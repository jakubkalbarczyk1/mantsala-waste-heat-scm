"""Step 25: paper Table 1, descriptive statistics for Mäntsälä and the 75 clean donors.

2010-2015 averages per network (pre-treatment), using step 19's measurement rules (same values as the
balance table): donors without production rows are missing; for donors whose 2010-2015 rows are
multi-network company totals, level variables (supply, network length, customers) are missing and ratio
variables are kept. Prices: Type III, Jul 2010 - Jul 2015. Heat-recovery share is also shown for the
post period (2016-2021), where it measures treatment.

Input:  via src/19_covariate_screen.py (series_short.csv, production_panel.csv, prices_long.csv)
Output: outputs/results/descriptives_table.csv, outputs/results/descriptives_table.md
"""
import importlib
import numpy as np
import pandas as pd
from config import RESULTS

s19 = importlib.import_module("19_covariate_screen")
T, donors, pre, prod, p3, S, PRE = s19.T, s19.donors, s19.pre, s19.prod, s19.p3, s19.S, s19.PRE


def level(col):
    """2010-2015 mean of a level variable, company-total rows dropped (step 19 rule)."""
    v = pre.dropna(subset=[col]).groupby("price_nid")[col].mean()
    return v.drop([d for d in s19.agg if d in v.index])


post = prod[prod.year.between(2016, 2021)]
VARS = [  # (label, unit, values per unit, format)
    ("Type III price", "€/MWh", S.loc[PRE].mean(), "{:.1f}"),
    ("Energy fee", "€/MWh", p3.groupby("nid").energy.mean(), "{:.1f}"),
    ("Fixed-fee share of price", "%", s19.cov_values("fixed_fee_share") * 100, "{:.0f}"),
    ("Heat supply", "GWh/yr", level("supply_gwh"), "{:.0f}"),
    ("Network length", "km", level("network_km"), "{:.0f}"),
    ("Customers", "count", level("customers"), "{:,.0f}"),
    ("Heat density", "MWh/m", s19.cov_values("density_mwh_m"), "{:.2f}"),
    ("Natural-gas share of fuel", "%", s19.cov_values("sh_gas") * 100, "{:.0f}"),
    ("CHP production", "% of years", s19.cov_values("chp") * 100, "{:.0f}"),
    ("Heat-recovery share, 2010–2015", "%", pre.dropna(subset=["hr_share"]).groupby("price_nid").hr_share.mean() * 100, "{:.1f}"),
    ("Heat-recovery share, 2016–2021", "%", post.dropna(subset=["hr_share"]).groupby("price_nid").hr_share.mean() * 100, "{:.1f}"),
]

rows = []
for lab, unit, v, fmt in VARS:
    d = v.reindex(donors).dropna()
    mv = v.get(T, np.nan)
    rows.append(dict(variable=lab, unit=unit, mantsala=mv, donor_mean=d.mean(), donor_median=d.median(),
                     donor_min=d.min(), donor_max=d.max(), n_donors=len(d),
                     mantsala_pctile=(d < mv).mean() * 100 if pd.notna(mv) else np.nan, fmt=fmt))
tab = pd.DataFrame(rows)
tab.drop(columns="fmt").round(4).to_csv(RESULTS / "descriptives_table.csv", index=False)

f = lambda x, fmt: "–" if pd.isna(x) else fmt.format(x)
md = ["| Variable (2010–2015 average unless noted) | Unit | Mäntsälä | Donor mean | Donor median | Donor range | Donors with data |",
      "|---|---|---:|---:|---:|---:|---:|"]
for r in rows:
    fm = r["fmt"]
    md.append(f"| {r['variable']} | {r['unit']} | {f(r['mantsala'], fm)} | {f(r['donor_mean'], fm)} | "
              f"{f(r['donor_median'], fm)} | {f(r['donor_min'], fm)} – {f(r['donor_max'], fm)} | {r['n_donors']} |")
md += ["", f"Donors: the {len(donors)} screened clean donors of the main specification (src/donor_screen.py). "
       "Prices: Type III (80-apartment block, 600 MWh/yr), VAT included, Jul 2010 – Jul 2015. "
       "Production variables: Finnish Energy annual statistics; donors without 2010–2015 production rows are "
       "missing, and for donors reported only inside multi-network company totals, level variables (supply, "
       "network length, customers) are missing while ratio variables are kept. Hammaslahti (152.13) uses "
       "2016–2018 values and Suomu (085.03) the Kemijärven Energia ja Vesi company ratios, as in the balance "
       "table. Mäntsälä's production values are company rows that include the small Saari network (114.02). "
       "The heat-recovery category also includes flue-gas condensers at biomass plants."]
(RESULTS / "descriptives_table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md[:len(rows) + 2]))
