"""Step 27: numbers the paper cites in the text that are not in a figure or table.

Each is computed from the processed data so it is reproducible by the pipeline. Mäntsälä = 114.01.

Input:  data/processed/series_short.csv, prices_long.csv, production_panel.csv (via src/covariates.py)
Output: outputs/results/in_text_numbers.csv, outputs/results/in_text_numbers.md
"""
import pandas as pd
import donor_screen as ds
import covariates as cv
from config import PROCESSED, RESULTS, TREATED, TREATMENT_PERIOD

S, PRE = cv.S, cv.PRE                               # Type III panel to Jan 2022, pre-period Jul 2010 - Jul 2015
units = [c for c in S.columns if c != TREATED]
assert len(S.columns) == 128 and len(units) == 127

# Section 3.2: pre-period mean price and its rank among the 128 networks in the price panel
mean_pre = S.loc[PRE].mean()
m_mean = mean_pre[TREATED]
n_below = int((mean_pre[units] < m_mean).sum())    # other networks with a lower mean
rank = 1 + int((mean_pre[units] > m_mean).sum())    # 1 = highest (ties count as lower-or-equal)
assert n_below + rank - 1 == len(units), "ties in the mean price: rank wording would be ambiguous"
ORD = {1: "highest", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}

pr = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
p3 = pr[(pr.nid == TREATED) & (pr.btype == "III") & (pr.method == "new")].set_index("period").sort_index()
fee_1315 = p3.loc[2013.0:2015.5, "energy"].unique()
assert len(fee_1315) == 1

# Section 3.2: gas share of fuel input; heat-recovery share of supply (Mäntsälä's production rows)
m = cv.prod[cv.prod.price_nid == TREATED].drop_duplicates("year").set_index("year").sort_index()
hr = m.hr_share
peak_year = int(hr.loc[2016:2024].idxmax())

# Section 3.2 / Appendix D: gas-majority networks (2010-2015 average gas share > 50%)
gas = cv.cov["sh_gas"]
full = ds.screened(sorted(units))
clean = ds.clean_pool(sorted(units), 0.10)
n_gas = lambda pool: sum(1 for u in pool if pd.notna(gas.get(u)) and gas[u] > 0.5)
n_missing = lambda pool: sum(1 for u in pool if pd.isna(gas.get(u)))

rows = [
    ("3.2", "Mäntsälä mean Type III price, Jul 2010 – Jul 2015", f"{m_mean:.2f} €/MWh"),
    ("3.2", "Rank of Mäntsälä's 2010–2015 mean price",
     f"{ORD[rank] if rank == 1 else ORD[rank] + '-highest'} of 128 networks ({n_below} of the other 127 lower)"),
    ("3.2", "Mäntsälä Type III energy fee, Jan 2013 – Jul 2015", f"{fee_1315[0]:.2f} €/MWh"),
    ("3.2, 8", "Natural gas, share of Mäntsälä's fuel input, 2015", f"{m.sh_gas.loc[2015]:.1%}"),
    ("3.2", "Networks other than Mäntsälä with gas > 50% of fuel input, 2010–2015 average",
     f"{n_gas(units)} of 127 ({n_missing(units)} without fuel data); full pool {n_gas(full)} of {len(full)}; clean pool {n_gas(clean)} of {len(clean)}"),
    ("3.3, Fig. 1", "Heat-recovery share of Mäntsälä's heat supply, 2015 / 2016 / 2017",
     f"{hr.loc[2015]:.1%} / {hr.loc[2016]:.1%} / {hr.loc[2017]:.1%}"),
    ("3.3, Fig. 1", "Peak heat-recovery share", f"{hr.loc[peak_year]:.1%} in {peak_year}"),
    ("Table 4", "Average heat-recovery share, 2016–2021", f"{hr.loc[2016:2021].mean():.1%}"),
    ("8.2", "Mäntsälä Type III fixed fee, Jan and Jul 2015 (Jul 2014, Jan 2016)",
     f"{p3.loc[2015.0, 'fixed']:.2f} / {p3.loc[2015.5, 'fixed']:.2f} €/MWh ({p3.loc[2014.5, 'fixed']:.2f}, {p3.loc[TREATMENT_PERIOD, 'fixed']:.2f})"),
]
T = pd.DataFrame(rows, columns=["section", "quantity", "value"])
T.to_csv(RESULTS / "in_text_numbers.csv", index=False)
md = ["| Paper section | Quantity | Value |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in rows]
md += ["", "Computed by src/27_in_text_numbers.py from the processed Finnish Energy data. Mäntsälä's production values "
       "for 2010–2016 are company rows that include the small Saari network (114.02). Gas-majority counts use "
       "each network's own 2010–2015 production rows (src/covariates.py)."]
(RESULTS / "in_text_numbers.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(T.to_string(index=False))
