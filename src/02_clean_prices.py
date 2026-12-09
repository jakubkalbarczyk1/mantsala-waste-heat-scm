"""Step 2: Stable network IDs and the analysis outcome variable.

Input:  data/processed/prices_long_raw.csv
Output: data/processed/prices_long.csv

- Missing IDs (2005 sheets) are filled by exact name match to other periods.
- Pre-2011 IDs have no network suffix (e.g. '114'); after the 2011 network splits they become
  '114.01', '114.02'. X is mapped to X.01 when X.01 exists in the new-method era.
- Outcome `price` = energy fee + fixed fee. In ~1.4% of rows the reported total disagrees with
  energy + fixed (source errors, e.g. Mäntsälä Jan 2015 = Saari network's energy fee + centre's
  fixed fee). Mismatches are flagged in `total_mismatch`; the reported total is kept in `total`.
"""
import pandas as pd
from config import PROCESSED


def main():
    d = pd.read_csv(PROCESSED / "prices_long_raw.csv", dtype={"net_id": str}, low_memory=False)
    d["net_id"] = d.net_id.str.strip()
    # numeric IDs read as floats may have lost a trailing zero ('191.10' -> '191.1')
    d["id_suspect"] = d.net_id.str.match(r"^\d+\.\d$", na=False)

    named = d.dropna(subset=["net_id"]).groupby("name").net_id.agg(lambda s: s.mode().iloc[0])
    miss = d.net_id.isna()
    d.loc[miss, "net_id"] = d.loc[miss, "name"].map(named)

    new_ids = set(d.loc[d.method == "new", "net_id"].dropna())
    d["nid"] = d.net_id.map(lambda x: f"{x}.01" if isinstance(x, str) and "." not in x
                            and f"{x}.01" in new_ids else x)

    d["total_calc"] = d.energy + d.fixed
    d["total_mismatch"] = (d.total - d.total_calc).abs() > 0.5
    d["price"] = d.total_calc.where(d.total_calc.notna(), d.total)

    d.to_csv(PROCESSED / "prices_long.csv", index=False)
    print(f"Rows without ID: {d.nid.isna().sum()} | suspect float IDs: {d.id_suspect.sum()} | "
          f"total != energy+fixed: {d.total_mismatch.sum()} -> data/processed/prices_long.csv")


if __name__ == "__main__":
    main()
