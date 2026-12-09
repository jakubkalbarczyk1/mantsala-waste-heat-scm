"""Step 1: Parse Finnish Energy district heating price statistics (1999-2026) into a long table.

Input:  data/raw/prices/*.xlsx  (4 files, one sheet per period)
Output: data/processed/prices_long_raw.csv  (one row = network x period x building type)

Format notes
- 1999 - Jan 2010 ("old method"): 5 building types I-V; energy fee is one column, then fixed fee
  and total per type. Jul 2010 is published under BOTH methods (sheets 'vanha' and 'uusi').
- Jul 2010 - 2015 ("new method"): 3 building types I-III, same column logic.
- 2016 onwards: per building type energy fee, fixed fee, total, EUR/month; plus connection fees.
- 1999 - Jan 2001 prices are in markka (converted at the fixed rate); Jul 2001 uses the euro sheet.
- Quarterly sheets (4.99, 10.99, 10.00, 04.01) are skipped: only 1 Jan and 1 Jul are used.
- 2005 sheets have no network-ID column (IDs are filled in step 2).
"""
import re
import openpyxl
import pandas as pd
from config import RAW_PRICES, PROCESSED, FIM_PER_EUR

ROMAN = {"I", "II", "III", "IV", "V"}
HEADER_LABELS = ("LÄMPÖYHTIÖ", "LÄMMÖNMYYJÄ")


def period_from_sheet(title):
    t = title.strip()
    m = re.match(r"^(\d{1,2})\.(\d{2})", t)                # '1.99', '07.10', '01.15'
    if m:
        mon, yy = int(m.group(1)), int(m.group(2))
        return (1900 + yy if yy > 50 else 2000 + yy), mon
    m = re.match(r"^(Tammi|Heinä)_?(\d{4})$", t)          # 'Tammi_2016', 'Heinä2025'
    if m:
        return int(m.group(2)), (1 if m.group(1) == "Tammi" else 7)
    return None


def num(v):
    return v if isinstance(v, (int, float)) else None


def clean_id(v):
    if v is None or str(v).strip() == "":
        return None
    return str(v).strip()


def parse_old_format(rows):
    """1999-2015 layout: groups of roman-numeral columns; energy fee is an unlabelled column."""
    hdr_i = next(i for i, r in enumerate(rows)
                 if any(isinstance(c, str) and c.strip() in HEADER_LABELS for c in r))
    hdr = rows[hdr_i]
    units = " ".join(str(c) for r in rows[:hdr_i] for c in r if c)
    fx = FIM_PER_EUR if "mk/MWh" in units else 1.0

    rcols = [j for j, c in enumerate(hdr) if isinstance(c, str) and c.strip() in ROMAN]
    groups, cur = [], [rcols[0]]
    for j in rcols[1:]:
        if j == cur[-1] + 1 and hdr[j].strip() != "I":
            cur.append(j)
        else:
            groups.append(cur)
            cur = [j]
    groups.append(cur)
    conn, fixed, total = groups[0], groups[1], groups[2]
    energy_col = conn[-1] + 1

    name_col = next(j for j, c in enumerate(hdr) if isinstance(c, str) and c.strip() in HEADER_LABELS)
    # 2005 sheets: header label sits in column 0 but names are in column 1 (no ID column)
    sample = [r for r in rows[hdr_i + 1:hdr_i + 30] if len(r) > 1]
    if name_col == 0 and sum(isinstance(r[1], str) and len(r[1]) > 3 for r in sample) > \
            sum(isinstance(r[0], str) and len(r[0]) > 3 for r in sample):
        name_col = 1

    out = []
    for r in rows[hdr_i + 1:]:
        r = list(r) + [None] * 40
        name = r[name_col]
        if not isinstance(name, str) or not name.strip():
            continue
        if all(num(r[j]) is None for j in total):
            continue
        for k, j in enumerate(total):
            if num(r[j]) is None:
                continue
            e, f = num(r[energy_col]), num(r[fixed[k]])
            out.append(dict(
                net_id=clean_id(r[name_col - 1]) if name_col > 0 else None,
                name=name.strip(), btype=hdr[j].strip(),
                energy=e / fx if e is not None else None,
                fixed=f / fx if f is not None else None,
                total=r[j] / fx, conn=num(r[conn[k]]), n_types=len(total)))
    return out


def parse_new_format(rows):
    """2016+ layout: per building type (energy, fixed, total, EUR/month) + 3 connection fees."""
    hi = next(i for i, r in enumerate(rows)
              if any(isinstance(c, str) and c.startswith("Kokonaishinta") for c in r))
    tcols = [j for j, c in enumerate(rows[hi]) if isinstance(c, str) and c.startswith("Kokonaishinta")]
    out = []
    for r in rows[hi + 2:]:
        r = list(r) + [None] * 10
        if not isinstance(r[1], str) or not r[1].strip():
            continue
        for k, j in enumerate(tcols):
            if num(r[j]) is None:
                continue
            cj = tcols[-1] + 2 + k
            out.append(dict(
                net_id=clean_id(r[0]), name=r[1].strip(), btype=["I", "II", "III"][k],
                energy=num(r[j - 2]), fixed=num(r[j - 1]), total=r[j],
                conn=num(r[cj]) if cj < len(r) else None,
                seasonal=bool(r[2] and str(r[2]).strip().lower() == "x"), n_types=3))
    return out


def main():
    recs = []
    for f in sorted(RAW_PRICES.glob("*.xlsx")):
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        for ws in wb.worksheets:
            t = ws.title
            if t == "07.01":                      # use the euro version '07.01,eurot'
                continue
            p = period_from_sheet(t)
            if p is None or p[1] not in (1, 7):   # skip quarterly sheets
                continue
            rows = list(ws.iter_rows(values_only=True))
            method = "old" if ("vanha" in t or p[0] < 2010 or (p[0] == 2010 and p[1] == 1)) else "new"
            parsed = parse_new_format(rows) if p[0] >= 2016 else parse_old_format(rows)
            for d in parsed:
                d.update(year=p[0], month=p[1], method=method, sheet=t, file=f.name)
            recs += parsed
    df = pd.DataFrame(recs)
    df["period"] = df.year + (df.month - 1) / 12
    df.to_csv(PROCESSED / "prices_long_raw.csv", index=False)
    print(f"Parsed {len(df):,} rows, {df.period.nunique()} periods "
          f"({df.period.min():.1f}-{df.period.max():.1f}) -> data/processed/prices_long_raw.csv")


if __name__ == "__main__":
    main()
