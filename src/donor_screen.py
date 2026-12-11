"""Contamination screen for SCM donors: which donors can be checked for heat recovery, and which pass.

Rule (decision 2026-12-11, replaces the 2019-2024 screen of 2026-12-02): a donor is contaminated if its heat
recovery share (hr_share) exceeds the cutoff (10% main spec) in any year of the post-treatment window
2016-2022 (prices Jan 2016 - Jan 2022; production data are annual, so 2016-2022 inclusive). The window used to
be 2019-2024, inherited from step 11 (2026-10-23) when only the later production years existed as clean
Excel files; it was never derived from the design. See docs/DATA_NOTES.md, "Donor screening".

The screen is done per year: for each donor and each year 2016-2022 the donor's own production row is used if
it exists, otherwise the row of the network that reports it in that year (SUCCESSORS, with the years each
mapping applies). A donor is screenable only if it has an own-or-successor row in EVERY one of the 7 years
(full coverage; decision 2026-12-11, picked after seeing the "full coverage only" robustness row: one simple
rule with no partially checked donors). Donors that are not screenable are dropped from every pool, full
and clean alike, so full vs clean differs only by the cutoff. The earlier "at least one covered year" rule
(any_year=True) is kept for the robustness rows in steps 16 and 18.

Why successors exist: the price statistics list every tariff area every six months, but companies choose
their own reporting unit in the annual production statistics. After a merger the old price list usually
survives while production is reported inside a bigger unit, so the price series continues and the
production rows move. For a donor-year reported inside a bigger network, the bigger network's hr_share is
used. That is exact when it is 0 and an approximation otherwise (a small network's heat recovery can be
diluted in a large total); the robustness rows in step 16 drop these donors to show what that does.

The previous rule (max hr_share 2019-2024, own rows else successor, 2026-12-02) is kept verbatim in
old_screened_hr() for the "screen 2019-2024 (previous main spec)" robustness rows in steps 16 and 18.

Sources: production statistics files in data/raw/production (network names 2016-2022; company totals checked
against the sum of their listed networks). Appendix table written by `table()` via step 16:
outputs/results/donor_screen.csv / .md
"""
import pandas as pd
from config import PROCESSED

SCREEN_YEARS = (2016, 2022)
OLD_SCREEN_YEARS = (2019, 2024)

# donor price nid -> ([(first year, last year, production price_nids reporting it)], why)
# A successor is used only in years inside its range AND without an own row for the donor.
_ALL = (2010, 2024)
SUCCESSORS = {
    "034.01": ([(2017, 2024, ["034.12"])],
               "Juankoski merged into Kuopio (2017): own rows to 2016, then reported in Savon Voima, Kuopio "
               "(034.12 supply 38 -> 57 GWh in 2017, Juankoski's ~18 GWh)"),
    "152.14": ([(2020, 2024, ["152.24"])],
               "Reijola reported in Nevel, Joensuu (Hammaslahti, Reijola) from 2020. No row in 2016-2019: not "
               "named, and Vapo's 2016-2019 company total equals the sum of its listed networks"),
    "152.13": ([(2020, 2024, ["152.24"])],
               "Hammaslahti: own rows 2016-2019 (Vapo / Nevel), then reported in Nevel, Joensuu (Hammaslahti, "
               "Reijola) from 2020"),
    "141.02": ([(2016, 2019, ["141"])],
               "Muhos: own rows from 2020; 2016-2019 inside the Oulun Seudun Sähkö company total (2020 total "
               "150.3 GWh = sum of Lumijoki, Muhos, Tyrnävä, Liminka, Kempele)"),
    "141.03": ([(2016, 2019, ["141"])],
               "Tyrnävä: own rows from 2020; 2016-2019 inside the Oulun Seudun Sähkö company total"),
    "141.04": ([(2016, 2019, ["141"])],
               "Liminka: own rows from 2020; 2016-2019 inside the Oulun Seudun Sähkö company total"),
    "141.05": ([(2016, 2019, ["141"])],
               "Kempele: own rows from 2020; 2016-2019 inside the Oulun Seudun Sähkö company total"),
    "161.12": ([(_ALL[0], _ALL[1], ["161.08"])],
               "Tervakoski is in Janakkala; reported in Elenia Lämpö / Loimua, Janakkala (own rows stop 2014)"),
    "038.02": ([(_ALL[0], _ALL[1], ["038"])], "Kouvola taajama reported in KSS Lämpö, Kouvola"),
    "085.03": ([(_ALL[0], _ALL[1], ["085"])], "Suomu reported in Kemijärven Energia ja Vesi company total"),
    "071.02": ([(_ALL[0], _ALL[1], ["071"])], "Peräseinäjoki reported in Seinäjoen Energia company total"),
    "019.03": ([(_ALL[0], _ALL[1], ["019.01"])], "Reposaari is a district of Pori; reported in Pori Energia, Pori"),
    "161.14": ([(_ALL[0], _ALL[1], ["161.03"])],
               "Lammi merged into Hämeenlinna (2009); reported in Elenia Lämpö / Loimua, Hämeenlinna"),
    "033.02": ([(_ALL[0], _ALL[1], ["033"])], "Kälviä merged into Kokkola (2009); reported in Kokkolan Energia company total"),
    "070.02": ([(_ALL[0], _ALL[1], ["070", "070.01"])],
               "Muurola is in Rovaniemi; reported in Napapiirin Energia ja Vesi / Neve, Rovaniemi"),
}
# Checked and NOT mappable (no row under any network in 2016-2022, or only from 2020):
#   147.07 Pertunmaa: own rows from 2020; Suur-Savon Sähkö's 2016-2019 company total equals the sum of its
#          listed networks, Pertunmaa not among them -> covered 2020-2022 only (flagged).
#   121 Liperi, 120 Savitaipale, 161.05 Laukaa, 161.13 Uurainen: not named in any 2016-2022 file.
#   062 Lapua: own rows 2016-2018 only (stops reporting after 2018).

_prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
_hr = _prod.dropna(subset=["hr_share"])
OWN = _hr.groupby(["price_nid", "year"]).hr_share.max()          # own hr_share by (price_nid, year)
_OWN_IDS = set(OWN.index.get_level_values(0))
YEARS = list(range(SCREEN_YEARS[0], SCREEN_YEARS[1] + 1))


def _own(d, y):
    return float(OWN[(d, y)]) if (d, y) in OWN.index else None


def year_sources(d, years=YEARS, own_only=False):
    """{year: (hr_share, source)} for donor d; source is 'own' or the successor price_nid(s).
    Years without an own or successor row are absent."""
    out = {}
    for y in years:
        v = _own(d, y)
        if v is not None:
            out[y] = (v, "own")
            continue
        if own_only or d not in SUCCESSORS:
            continue
        for y0, y1, ids in SUCCESSORS[d][0]:
            if y0 <= y <= y1:
                vals = [_own(i, y) for i in ids]
                vals = [x for x in vals if x is not None]
                if vals:
                    out[y] = (max(vals), "/".join(ids))
    return out


def coverage(units, own_only=False):
    """Number of screen years (2016-2022) each unit is covered in, own or successor rows."""
    return pd.Series({d: len(year_sources(d, own_only=own_only)) for d in units}, dtype=int)


def screened_hr(units, own_only=False, zero_successors_only=False, old_screen=False, any_year=False):
    """Max hr_share over the screen years for each unit that can be screened (Series; unscreenable units absent).
    Main rule: covered in every year 2016-2022. any_year: covered in at least one year (rule before the later
    2026-12-11 decision). own_only: ignore successors (with the main rule: own rows in every year).
    zero_successors_only: drop a donor if any of its successor-screened years has hr_share > 0 (keep only
    donors whose screen is exact). old_screen: the 2026-12-02 rule (2019-2024)."""
    if old_screen:
        return old_screened_hr(units, own_only, zero_successors_only)
    out = {}
    for d in units:
        ys = year_sources(d, own_only=own_only)
        if not ys or (not any_year and len(ys) < len(YEARS)):
            continue
        if zero_successors_only and any(src != "own" and v > 0 for v, src in ys.values()):
            continue
        out[d] = max(v for v, _ in ys.values())
    return pd.Series(out, dtype=float)


def screened(pool, **kw):
    """Donors in `pool` whose hr_share can be checked (full pool under the screening rule)."""
    hr = screened_hr(pool, **kw)
    return [d for d in pool if d in hr.index]


def clean_pool(pool, cutoff=0.10, **kw):
    """Screened donors in `pool` with hr_share <= cutoff in every covered screen year."""
    hr = screened_hr(pool, **kw)
    return [d for d in pool if d in hr.index and hr[d] <= cutoff]


def table(units, cutoff=0.10):
    """One row per unit: years covered 2016-2022, hr_share per year (own or successor), max, status."""
    rows = []
    for d in units:
        ys = year_sources(d)
        own_rows = _prod[_prod.price_nid == d]
        r = dict(nid=d, name=(own_rows.name.iloc[-1] if len(own_rows) else ""),
                 years_covered=len(ys), own_years=sum(s == "own" for _, s in ys.values()),
                 successor_years=", ".join(f"{y}: {s}" for y, (_, s) in ys.items() if s != "own"))
        for y in YEARS:
            r[f"hr_{y}"] = ys[y][0] if y in ys else float("nan")
        if ys:
            mx = max(v for v, _ in ys.values())
            r["max_hr_share_2016_2022"] = mx
            r["peak_year"] = max(ys, key=lambda y: ys[y][0])
            r["status"] = ("clean" if mx <= cutoff else f"fails {cutoff:.0%} cutoff") if len(ys) == len(YEARS) \
                else f"unscreenable: covered {len(ys)} of {len(YEARS)} years, dropped"
        else:
            r.update(max_hr_share_2016_2022=float("nan"), peak_year=None, status="unscreenable: no data, dropped")
        r["source"] = SUCCESSORS[d][1] if d in SUCCESSORS else ""
        rows.append(r)
    return pd.DataFrame(rows)


# ---------------- previous rule (2026-12-02): max hr_share 2019-2024, own rows else successor ----------------
OLD_SUCCESSORS = {
    "034.01": ["034.12"], "152.14": ["152.24"], "161.12": ["161.08"], "038.02": ["038"], "085.03": ["085"],
    "071.02": ["071"], "019.03": ["019.01"], "161.14": ["161.03"], "033.02": ["033"], "070.02": ["070", "070.01"],
}
OWN_HR = (_prod[_prod.year.between(*OLD_SCREEN_YEARS)].dropna(subset=["hr_share"])
          .groupby("price_nid").hr_share.max())      # own max hr_share 2019-2024 (old rule; step 16/17 legacy pools)


def old_screened_hr(units, own_only=False, zero_successors_only=False):
    """The 2026-12-02 screen, unchanged: max hr_share 2019-2024 from own rows, else from OLD_SUCCESSORS."""
    out = {}
    for d in units:
        if d in OWN_HR.index:
            out[d] = float(OWN_HR[d])
        elif not own_only and d in OLD_SUCCESSORS:
            ids = [i for i in OLD_SUCCESSORS[d] if i in OWN_HR.index]
            v = float(OWN_HR[ids].max()) if ids else float("nan")
            if pd.notna(v) and (not zero_successors_only or v == 0):
                out[d] = v
    return pd.Series(out, dtype=float)
