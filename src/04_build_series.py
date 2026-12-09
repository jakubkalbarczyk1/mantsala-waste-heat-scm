"""Step 4: Balanced outcome panels (period x network) for synthetic control.

Input:  data/processed/prices_long.csv
Output: data/processed/series_short.csv, data/processed/series_long.csv

short: new method, type III (80-apartment block, 600 MWh/yr), Jul 2010 - Jul 2026.
long:  old method type IV, Jan 2002 - Jan 2010, rescaled per network by its Jul 2010 ratio
       (new III / old IV; Jul 2010 is published under both methods), spliced onto `short`.
       Type IV is used because Mäntsälä has gaps in old type V. Across networks, new III and
       old IV correlate at ~0.98 in Jul 2010.
"""
import pandas as pd
from config import PROCESSED, TREATED


def main():
    d = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
    new = d[(d.method == "new") & (d.btype == "III")].pivot_table(
        index="period", columns="nid", values="price")
    old = d[(d.method == "old") & (d.btype == "IV") & (d.period >= 2002)].pivot_table(
        index="period", columns="nid", values="price")
    ratio = new.loc[2010.5] / old.loc[2010.5]
    long = pd.concat([old.drop(index=2010.5) * ratio, new]).sort_index()

    short_b, long_b = new.dropna(axis=1), long.dropna(axis=1)
    short_b.to_csv(PROCESSED / "series_short.csv")
    long_b.to_csv(PROCESSED / "series_long.csv")
    print(f"short: {short_b.shape[0]} periods x {short_b.shape[1]} networks | "
          f"long: {long_b.shape[0]} periods x {long_b.shape[1]} networks")
    print(f"splice ratio: mean {ratio.mean():.3f}, sd {ratio.std():.3f}, "
          f"Mäntsälä {ratio.get(TREATED, float('nan')):.3f}")


if __name__ == "__main__":
    main()
