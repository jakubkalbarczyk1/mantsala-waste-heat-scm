"""Step 22: energy-fee-only outcome (midterm robustness table, "2016 tariff restructuring": did the energy fee
fall relative to synthetic Mäntsälä even if the total price did not?).

Outcome: the Type III energy fee (€/MWh), new method, balanced panel Jul 2010 - Jan 2022. Same design as the
main spec: all 11 pre-period values as predictors, equal V, scpi_pkg simplex weights (step 16's fit_panel),
in-space placebos ranked on post-period RMSPE with the 5x pre-fit filter, MDE as in step 16. Pools: the
screened full and clean pools (src/donor_screen.py) restricted to networks in this panel.

Input:  data/processed/prices_long.csv, production_panel.csv
Output: outputs/results/scm_energy_fee.csv, outputs/results/scm_energy_fee.md,
        outputs/results/scm_energy_fee_weights.csv (donor weights per pool)
"""
import importlib
import numpy as np
import pandas as pd
import donor_screen as ds
from config import PROCESSED, RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

s16 = importlib.import_module("16_scm_pool_cutoffs_mde")


def energy_panel():
    P = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
    E = P[(P.method == "new") & (P.btype == "III")].pivot_table(index="period", columns="nid", values="energy")
    E = E.loc[(E.index >= PRE_LAGS[0]) & (E.index <= POST_END)].dropna(axis=1)
    E.columns = E.columns.astype(str)
    return E


def main():
    E = energy_panel()
    pre = [p for p in E.index if p < TREATMENT_PERIOD]
    post = [p for p in E.index if p >= TREATMENT_PERIOD]
    assert pre == PRE_LAGS and post == s16.POST and TREATED in E.columns
    units = sorted(c for c in E.columns if c != TREATED)
    pools = {"Full (screened)": ds.screened(units), "Clean (screened, hr ≤ 10%)": ds.clean_pool(units, 0.10)}
    rows, wts = [], []
    for name, pool in pools.items():
        gaps, w = s16.fit_panel(E, TREATED, pool, pre)
        wts += [dict(pool=name, donor=d, weight=round(float(v), 4)) for d, v in w.sort_values(ascending=False).items() if v > 1e-4]
        pre_r, post_r = s16.rmspe(gaps, pre), s16.rmspe(gaps, post)
        pl = s16.placebo_rmspe(pool, E, pre, post)
        p, p_all, n_keep = s16.p_value(post_r, pre_r, pl[:, 0], pl[:, 1])
        top = ", ".join(f"{k} {v:.3f}" for k, v in w.sort_values(ascending=False).head(5).items() if v > 0.001)
        rows.append(dict(pool=name, n_donors=len(pool), pre_rmspe=round(pre_r, 3),
                         att_eur_mwh=round(float(gaps.loc[post].mean()), 2), post_rmspe=round(post_r, 3),
                         p_value=round(p, 3), n_placebos_5x=n_keep, p_value_all=round(p_all, 3),
                         mde_cut_p10=s16.mde(gaps, pl[:, 0], pl[:, 1], -1, 0.10),
                         mde_cut_p05=s16.mde(gaps, pl[:, 0], pl[:, 1], -1, 0.05), top_weights=top))
        print(rows[-1], flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(RESULTS / "scm_energy_fee.csv", index=False)
    pd.DataFrame(wts).to_csv(RESULTS / "scm_energy_fee_weights.csv", index=False)   # donor weights per pool (> 0.0001)
    mant = E[TREATED]
    md = ["| Donor pool | Donors | Pre-RMSPE | ATT (€/MWh) | p | p (all placebos) | MDE cut, p≤0.10 / 0.05 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for t in R.itertuples():
        md.append(f"| {t.pool} | {t.n_donors} | {t.pre_rmspe:.2f} | {t.att_eur_mwh:+.2f} | {t.p_value:.2f} | "
                  f"{t.p_value_all:.2f} | {t.mde_cut_p10:.2f} / {t.mde_cut_p05:.2f} |")
    md += ["", f"Outcome: Type III energy fee (€/MWh), balanced panel of {E.shape[1]} networks, Jul 2010 – Jan 2022. "
           f"Mäntsälä's energy fee: {mant.loc[2015.5]:.2f} (Jul 2015) → {mant.loc[2016.0]:.2f} (Jan 2016) → "
           f"{mant.loc[POST_END]:.2f} (Jan 2022, seasonal tariff from Jul 2017); the fixed fee is flat. Predictors: all "
           "11 pre-period energy fees, equal V, scpi_pkg simplex weights. Pools: screened donors (src/donor_screen.py) "
           "in this panel. p: post-period RMSPE among placebos with pre-RMSPE ≤ 5× Mäntsälä's; MDE as in step 16."]
    (RESULTS / "scm_energy_fee.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
