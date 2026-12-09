"""Step 3: Parse Finnish Energy annual district heating statistics into a network x year panel.

Input:  data/raw/production/Vuositaulukot*.xls(x)  (2010-2024; Tables 1, 3, 5, 6)
Output: data/processed/production_panel.csv

- Table 1: supply, purchased heat, delivery, network losses, CHP electricity, network length,
  number of CHP plants.  Table 3: fuel inputs (grouped) and heat recovery / heat pump output (`hr`).
  Table 5: customers, connected load.  Table 6: year DH sales / CHP began.
- Two Table 1 layouts: 2010-2015 (network length = 1.11) and 2016+ (a heat-recovery column is
  inserted as 1.2, so codes shift by one; network length = 1.12). Detected per file.
- 2010 and 2014 tables are in Finnish; fuel names are mapped with Finnish keywords.
- 2011-2013 tables are no longer on energia.fi; the original English Excel files were retrieved
  from the Internet Archive copy of the old site (energia.fi/sites/default/files/dokumentit/
  tilastot-ja-julkaisut/, archived Aug 2016).
- CAVEAT: "heat recovery and heat pump production" also includes flue-gas condensers at biomass
  plants, so `hr_share` is NOT a clean measure of external waste heat for donor networks.
"""
import re
import pandas as pd
from config import RAW_PRODUCTION, PROCESSED

ID_RE = re.compile(r"^\d{3}(\.\d{2})?$")
FILES = {
    2010: "Vuositaulukot10.xls",                          # Finnish
    2011: "vuositaulukot11_eng.xls",                      # via Internet Archive (old energia.fi)
    2012: "vuositaulukot12_eng.xls",                      # via Internet Archive
    2013: "vuositaulukot13_eng.xls",                      # via Internet Archive
    2014: "vuositaulukot14_netti.xls",                    # Finnish
    2015: "Vuositaulukot15_netti_eng.xls",
    2016: "Vuositaulukot16_netti_eng.xls",
    2017: "Vuositaulukot17_netti_ENG.xlsx",
    2018: "Vuositaulukot_18_eng_korjattu_20201013.xlsx",
    2019: "Vuositaulukot_19_ENG_updated_20220708.xlsx",
    2020: "Vuositaulukot_20_ENG_Paivitetty_20220531.xlsx",
    2021: "Vuositaulukot_21_ENG_updated_30012023.xlsx",
    2022: "Vuositaulukot_22_ENG.xlsx",
    2023: "Vuositaulukot_23_ENG_updated20241212.xlsx",
    2024: "DH_Vuositaulukot_24_ENG_updated_20260612.xlsx",
}
FINNISH = {2010, 2014}
FUELS = ["gas", "oil", "coal", "peat", "bio", "waste", "elec", "other"]

# Table 1 column codes by layout
T1_OLD = dict(supply_gwh="1.3", purchased_gwh="1.2", delivery_gwh="1.4", losses_gwh="1.6",
              chp_elec_gwh="1.8", network_km="1.11", chp_plants="1.12")
T1_NEW = dict(supply_gwh="1.4", purchased_gwh="1.3", delivery_gwh="1.5", losses_gwh="1.7",
              chp_elec_gwh="1.9", network_km="1.12", chp_plants="1.13")
T5 = dict(customers="5.4", cust_dwelling="5.1", conn_load_mw="5.8", heat_deliv_gwh="5.16")
T6 = dict(dh_start_year="6.1", chp_start_year="6.2")


def norm_id(v):
    s = str(v).strip()
    return s[:3] if re.match(r"^\d{3}\.00$", s) else s     # 2024 writes company rows as '191.00'


def read_table(path, sheet, t):
    """Return (rows keyed by column code, {code: header name})."""
    df = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    cr = next(i for i in range(25)
              if any(re.match(rf"^{t}[.,]1$", str(v).strip()) for v in df.iloc[i]))
    body = df.iloc[cr + 1:]
    idc = max(range(df.shape[1]),
              key=lambda j: body.iloc[:, j].astype(str).str.strip().str.match(ID_RE).sum())
    cols, names = {}, {}
    for j in range(df.shape[1]):
        code = str(df.iat[cr, j]).strip().replace(",", ".")
        if re.match(rf"^{t}\.\d+$", code):
            cols[j] = code
            nm = next((str(df.iat[r, j]).strip() for r in (cr - 1, cr - 2)
                       if r >= 0 and str(df.iat[r, j]).strip() not in ("nan", "")), "")
            names[code] = nm
    rows = []
    for _, r in body.iterrows():
        nid = norm_id(r.iloc[idc])
        if not ID_RE.match(nid):
            continue
        rec = {"nid": nid, "name": str(r.iloc[idc + 1]).strip()}
        for j, code in cols.items():
            v = r.iloc[j]
            rec[code] = 0.0 if str(v).strip() in ("-", "") else pd.to_numeric(v, errors="coerce")
        rows.append(rec)
    return pd.DataFrame(rows).drop_duplicates("nid"), names


def fuel_group(name):
    n = name.lower()
    if ("heat recovery" in n or "heat produced by heat pumps" in n or "secondary heat" in n
            or "reaction heat" in n):
        return "hr"
    if "electricity consumed by heat pump" in n:
        return "hp_elec"
    if n.startswith("total fuel"):
        return "fuel_total"
    if n.startswith("of which"):
        return None
    if "peat" in n:
        return "peat"
    if "natural gas" in n:
        return "gas"
    if "oil" in n or "lpg" in n or "refinery gas" in n or "asphaltene" in n:
        return "oil"
    if "coal" in n or "coke" in n:
        return "coal"
    if any(k in n for k in ["recovered fuels", "municipal", "demolition", "impregnated", "waste",
                            "rubber", "deinking", "mixed", "plastics", "hazardous"]):
        return "waste"
    if "electric" in n:
        return "elec"
    if any(k in n for k in ["wood", "chips", "bark", "saw dust", "shavings", "liquor", "willow",
                            "hog fuel", "pellets", "vegetable", "animal", "biogas", "bioliquid",
                            "biomass", "forest fuel"]):
        return "bio"
    return "other"


def fuel_group_fi(name):
    """Finnish Table 3 headers (2010, 2014)."""
    n = name.lower()
    if "lämpöpumpulla" in n or "sekundäärilämpö" in n:
        return "hr"
    if n.startswith("edellisestä"):
        return None
    if "yhteensä" in n:
        return "fuel_total"
    if "turve" in n:
        return "peat"
    if "maakaasu" in n:
        return "gas"
    if "öljy" in n:
        return "oil"
    if "kivihiili" in n or "koksi" in n:
        return "coal"
    if any(k in n for k in ["puu", "hake", "murske", "halot", "pellet", "jäteliem", "biomass",
                            "biokaasu", "kasviperäi", "eläinperäi", "biopolttonest", "energiapaju",
                            "metsäpolttoaine"]):
        return "bio"
    if any(k in n for k in ["kierrätys", "sekapolttoaine", "jäte"]):
        return "waste"
    if "sähkö" in n:
        return "elec"
    return "other"


def parse_year(year, fname):
    path = RAW_PRODUCTION / fname
    t1, n1 = read_table(path, "Taul1", 1)
    km_name = n1.get("1.11", "").lower()
    if "length" in km_name or "pituus" in km_name:
        m1 = T1_OLD
    elif "length" in n1.get("1.12", "").lower():
        m1 = T1_NEW
    else:
        raise ValueError(f"{year}: cannot detect Table 1 layout")
    a = t1[["nid", "name"] + list(m1.values())].rename(columns={v: k for k, v in m1.items()})

    t3, n3 = read_table(path, "Taul3", 3)
    grp = fuel_group_fi if year in FINNISH else fuel_group
    g = t3.drop(columns="name").set_index("nid")
    g.columns = [grp(n3[c]) for c in g.columns]
    g = g.loc[:, [c is not None for c in g.columns]].T.groupby(level=0).sum().T

    t5, _ = read_table(path, "Taul5", 5)
    t6, _ = read_table(path, "Taul6", 6)
    t5 = t5.set_index("nid")[list(T5.values())].rename(columns={v: k for k, v in T5.items()})
    t6 = t6.set_index("nid")[list(T6.values())].rename(columns={v: k for k, v in T6.items()})

    names = pd.concat([t1.set_index("nid").name, t3.set_index("nid").name])
    names = names[~names.index.duplicated()]
    m = a.drop(columns="name").set_index("nid").join([g, t5, t6], how="outer")
    m.insert(0, "name", names.reindex(m.index))
    m = m.reset_index()
    m["year"] = year
    return m


def link_to_price_ids(p):
    """Use the network row if present; map a company row X to X.01 when the company has no
    separate network rows that year (e.g. Nivos in 2015 and 2023-24)."""
    p = p.drop_duplicates(["year", "nid"])
    out = []
    for _, g in p.groupby("year"):
        ids = set(g.nid)
        for _, r in g.iterrows():
            r = r.copy()
            r["price_nid"] = r.nid
            out.append(r)
            if "." not in r.nid and not any(i.startswith(r.nid + ".") for i in ids):
                r2 = r.copy()
                r2["price_nid"] = r.nid + ".01"
                out.append(r2)
    return pd.DataFrame(out).drop_duplicates(["year", "price_nid"], keep="last")


# Mäntsälä values hand-transcribed from the Finnish PDFs before the 2016-17 Excel files were
# added; kept only as a cross-check (printed by main()).
PDF_CHECK = {2016: dict(supply_gwh=54.4, hr=16.1, gas=30.5), 2017: dict(supply_gwh=48.2, hr=22.4, gas=22.3)}


def main():
    p = pd.concat([parse_year(y, f) for y, f in FILES.items()], ignore_index=True)
    for c in FUELS + ["hr", "hp_elec", "fuel_total"]:
        if c not in p:
            p[c] = 0.0
        p[c] = p[c].fillna(0.0)
    p["fuel_sum"] = p[FUELS].sum(axis=1)
    for c in FUELS:
        p[f"sh_{c}"] = p[c] / p.fuel_sum.where(p.fuel_sum > 0)
    pos = lambda s: s.where(s > 0)
    p["hr_share"] = p.hr / pos(p.supply_gwh)
    p["purch_share"] = p.purchased_gwh / pos(p.supply_gwh)
    # structural covariates
    p["density_mwh_m"] = p.delivery_gwh / pos(p.network_km)          # GWh/km = MWh/m
    p["loss_rate"] = p.losses_gwh / pos(p.supply_gwh)
    p["chp"] = ((p.chp_elec_gwh > 0) | (p.chp_plants > 0)).astype(float).where(
        p.chp_elec_gwh.notna() | p.chp_plants.notna())
    p["network_age"] = (p.year - p.dh_start_year).where(p.dh_start_year > 1900)
    p["heat_per_cust_mwh"] = 1000 * p.heat_deliv_gwh / pos(p.customers)
    p["dwelling_cust_share"] = p.cust_dwelling / pos(p.customers)
    p = link_to_price_ids(p)
    p.to_csv(PROCESSED / "production_panel.csv", index=False)

    print(p.groupby("year").price_nid.nunique().rename("networks").to_frame().T.to_string())
    mt = p[p.price_nid == "114.01"].set_index("year")
    for y, vals in PDF_CHECK.items():
        for k, v in vals.items():
            print(f"Mäntsälä {y} {k}: excel={mt.at[y, k]:.1f}  pdf={v}")
    print("-> data/processed/production_panel.csv")


if __name__ == "__main__":
    main()
