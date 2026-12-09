"""Contamination screen for SCM donors: which donors can be checked for heat recovery, and which pass.

Rule (decision 2026-12-02): a donor enters any donor pool only if its heat recovery share (hr_share) in
2019-2024 can be checked, either from its own rows in the production statistics or, when it no longer
reports on its own, from the network that reports it after a merger (SUCCESSORS below). A donor that cannot
be checked is dropped from every pool, full and clean alike, so full vs clean differs only by the cutoff.
The clean pool then drops donors whose screened hr_share exceeds the cutoff (10% in the main spec).

Why successors exist: the price statistics list every tariff area every six months, but companies choose
their own reporting unit in the annual production statistics. After a merger the old price list usually
survives while production is reported inside a bigger unit, so the price series continues and the
production rows move. For a donor reported inside a bigger network, the bigger network's hr_share is used.
That is exact when it is 0 and an approximation otherwise (a small network's heat recovery can be diluted
in a large total); the robustness rows in step 16 drop these donors to show what that assumption does.

Sources: production statistics files in data/raw/production (network names in 2019-2024), and for
Hammaslahti/Reijola the 152.24 row "Nevel Oy, Joensuu (Hammaslahti, Reijola)". Appendix table written by
`write_table()` (step 16): outputs/results/donor_screen.csv / .md
"""
import pandas as pd
from config import PROCESSED

SCREEN_YEARS = (2019, 2024)

# donor price nid -> (production price_nids that report it in 2019-2024, why)
SUCCESSORS = {
    "034.01": (["034.12"], "Juankoski merged into Kuopio (2017); reported in Savon Voima, Kuopio from 2017 "
                           "(supply 38 -> 57 GWh, Juankoski's ~18 GWh)"),
    "152.14": (["152.24"], "Reijola reported in Nevel, Joensuu (Hammaslahti, Reijola) from 2020"),
    "161.12": (["161.08"], "Tervakoski is in Janakkala; reported in Loimua, Janakkala"),
    "038.02": (["038"], "Kouvola taajama reported in KSS Lämpö, Kouvola"),
    "085.03": (["085"], "Suomu reported in Kemijärven Energia ja Vesi company total"),
    "071.02": (["071"], "Peräseinäjoki reported in Seinäjoen Energia company total"),
    "019.03": (["019.01"], "Reposaari is a district of Pori; reported in Pori Energia, Pori"),
    "161.14": (["161.03"], "Lammi merged into Hämeenlinna (2009); reported in Loimua, Hämeenlinna"),
    "033.02": (["033"], "Kälviä merged into Kokkola (2009); reported in Kokkolan Energia company total"),
    "070.02": (["070", "070.01"], "Muurola is in Rovaniemi; reported in Napapiirin Energia ja Vesi / Neve, Rovaniemi"),
}
# Zero-hr successors (exact) vs positive-hr successors (approximation) are told apart from the data.

_prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
OWN_HR = (_prod[_prod.year.between(*SCREEN_YEARS)].dropna(subset=["hr_share"])
          .groupby("price_nid").hr_share.max())


def _successor_hr(d):
    ids = [i for i in SUCCESSORS[d][0] if i in OWN_HR.index]
    return float(OWN_HR[ids].max()) if ids else float("nan")


def screened_hr(units, own_only=False, zero_successors_only=False):
    """Max hr_share 2019-2024 for each unit that can be screened (Series; unscreenable units absent).
    own_only: ignore successors. zero_successors_only: use a successor only if its hr_share is 0."""
    out = {}
    for d in units:
        if d in OWN_HR.index:
            out[d] = float(OWN_HR[d])
        elif not own_only and d in SUCCESSORS:
            v = _successor_hr(d)
            if pd.notna(v) and (not zero_successors_only or v == 0):
                out[d] = v
    return pd.Series(out, dtype=float)


def screened(pool, **kw):
    """Donors in `pool` whose hr_share can be checked (full pool under the screening rule)."""
    hr = screened_hr(pool, **kw)
    return [d for d in pool if d in hr.index]


def clean_pool(pool, cutoff=0.10, **kw):
    """Screened donors in `pool` with hr_share <= cutoff in every year 2019-2024."""
    hr = screened_hr(pool, **kw)
    return [d for d in pool if d in hr.index and hr[d] <= cutoff]


def table(units):
    """One row per unit without its own 2019-2024 rows: how (or whether) it is screened."""
    rows = []
    for d in units:
        if d in OWN_HR.index:
            continue
        own = _prod[_prod.price_nid == d]
        last = int(own.year.max()) if len(own) else None
        if d in SUCCESSORS:
            ids, why = SUCCESSORS[d]
            v = _successor_hr(d)
            status = ("passes (successor hr = 0)" if v == 0 else "passes (successor hr > 0, approximation)"
                      if v <= 0.10 else "screened, fails 10% cutoff")
        else:
            ids, why, v, status = [], "no production rows for 2019-2024 under any network", float("nan"), "unscreenable: dropped"
        rows.append(dict(nid=d, last_own_production_year=last, reported_in=" / ".join(ids),
                         max_hr_share_2019_2024=v, status=status, source=why))
    return pd.DataFrame(rows)
