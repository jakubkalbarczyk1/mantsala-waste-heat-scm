"""Step 7: Sanity checks against values verified by hand in the source files.
Run after steps 1-6. Fails loudly if a parsing change breaks a known fact."""
import pandas as pd
from config import PROCESSED, TREATED

d = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
pl = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"price_nid": str})
S = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
L = pd.read_csv(PROCESSED / "series_long.csv", index_col=0)


def price(period, btype="III", method="new", col="price"):
    r = d[(d.nid == TREATED) & (d.period == period) & (d.btype == btype) & (d.method == method)]
    assert len(r) == 1, f"expected 1 row for {period} {btype} {method}, got {len(r)}"
    return r[col].iloc[0]


checks = [
    ("56 semiannual periods, Jan 1999 - Jul 2026", d.period.nunique() == 56),
    ("Mäntsälä energy fee Jul 2015 = 95.53", abs(price(2015.5, col="energy") - 95.53) < 0.01),
    ("Mäntsälä energy fee Jan 2016 = 89.33 (1st cut)", abs(price(2016.0, col="energy") - 89.33) < 0.01),
    ("Mäntsälä energy fee Jul 2017 = 88.00 (2nd cut)", abs(price(2017.5, col="energy") - 88.00) < 0.01),
    ("Mäntsälä Jan 2015 source error flagged", bool(price(2015.0, col="total_mismatch"))),
    ("Mäntsälä type III price Jan 2015 = 103.16 (corrected)", abs(price(2015.0) - 103.16) < 0.01),
    ("Short panel: 33 periods x 128 networks", S.shape == (33, 128)),
    ("Mäntsälä in short and long panels", TREATED in S.columns and TREATED in L.columns),
    ("Long panel starts 2002", L.index.min() == 2002.0),
]
hr = pl[pl.price_nid == TREATED].set_index("year").hr_share
for yr, val in {2015: 0.068, 2016: 0.296, 2017: 0.465, 2019: 0.574, 2022: 0.557}.items():
    checks.append((f"Mäntsälä heat recovery share {yr} = {val:.1%}", abs(hr.get(yr, -1) - val) < 0.002))

failed = 0
for name, ok in checks:
    print(("PASS  " if ok else "FAIL  ") + name)
    failed += not ok
print(f"\n{len(checks) - failed}/{len(checks)} checks passed")
raise SystemExit(1 if failed else 0)
