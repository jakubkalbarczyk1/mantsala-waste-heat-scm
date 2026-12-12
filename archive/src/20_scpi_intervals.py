# ARCHIVED 2026-12-12: scpi prediction intervals dropped (different inference framework, likely too narrow with 11 pre-periods; docs/DATA_NOTES.md). Not run by run_pipeline.py.
"""Step 20: scpi_pkg prediction intervals for the main specification (Cattaneo, Feng & Titiunik 2021).

Main spec: Type III price, all 11 pre-period prices (config.PRE_LAGS), simplex weights, treatment
Jan 2016, post period Jan 2016 - Jan 2022. Run on the clean pool (hr_share > 10% excluded, the
preferred spec) and on the full pool, side by side.

The interval for each post period covers the synthetic price with both sources of uncertainty that
scpi_pkg models: in-sample (the weights are estimated from 11 pre-periods) and out-of-sample (the
post-period shock to Mäntsälä's price). Settings: scpi_pkg defaults for the in-sample part
(misspecification allowed, HC1 variance; a first-order polynomial is requested, but with 11 pre-periods
scpi_pkg sets u_order and e_order to 0 to avoid over-fitting, see the sensitivity table) and Gaussian
bounds for the out-of-sample part; 95% for each part, 200 simulations, fixed seed. The gap interval is
Mäntsälä's price minus the synthetic interval. This complements, not replaces, the in-space placebo
p-values of steps 16 and 18.

Input:  data/processed/series_short.csv, production_panel.csv
Output: outputs/results/scpi_intervals.csv   (period x pool: synthetic, interval, gap, gap interval)
        outputs/results/scpi_intervals.md    (summary table)
        outputs/results/scpi_intervals_sensitivity.csv / .md  (clean pool: u_missp x u_order x e_method grid)
        outputs/figures/scpi_intervals.png
"""
import importlib
import time
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc
from config import FIGURES, RESULTS, TREATED

warnings.filterwarnings("ignore")
s16 = importlib.import_module("16_scm_pool_cutoffs_mde")
S, PRE, POST = s16.S, s16.PRE, s16.POST


def main():
    pools = {"Clean pool (screened, hr_share ≤ 10%)": s16.clean_pool(s16.donors, 0.10),
             "Full pool (screened)": s16.donors}
    frames, rows = [], []
    for name, pool in pools.items():
        t0 = time.time()
        ci, w = sc.intervals(S, TREATED, pool, PRE, POST)
        gaps, w_est = sc.fit(S, TREATED, pool, PRE)
        assert np.allclose(ci.gap.values, gaps.loc[POST].values, atol=1e-3), "scpi and scest gaps differ"
        ci.insert(0, "pool", name)
        ci.insert(1, "n_donors", len(pool))
        frames.append(ci.reset_index())
        excl = ((ci.gap_lo > 0) | (ci.gap_hi < 0))
        rows.append(dict(pool=name, n_donors=len(pool), att=float(ci.gap.mean()),
                         pre_rmspe=s16.rmspe(gaps, PRE),
                         mean_gap_lo=float(ci.gap_lo.mean()), mean_gap_hi=float(ci.gap_hi.mean()),
                         n_post=len(ci), n_excl_zero=int(excl.sum()),
                         n_below_zero=int((ci.gap_hi < 0).sum()), n_above_zero=int((ci.gap_lo > 0).sum())))
        print(rows[-1], f"({time.time() - t0:.0f}s)", flush=True)
    out = pd.concat(frames)
    out.round(4).to_csv(RESULTS / "scpi_intervals.csv", index=False)

    md = ["| Donor pool | Donors | Pre-RMSPE | ATT (€/MWh) | Mean 95% gap interval | Post periods with interval excluding 0 (below / above) |",
          "|---|---:|---:|---:|---|---:|"]
    for r in rows:
        md.append(f"| {r['pool']} | {r['n_donors']} | {r['pre_rmspe']:.2f} | {r['att']:+.2f} | "
                  f"[{r['mean_gap_lo']:+.2f}, {r['mean_gap_hi']:+.2f}] | {r['n_excl_zero']} of {r['n_post']} "
                  f"({r['n_below_zero']} / {r['n_above_zero']}) |")
    md += ["", "scpi_pkg prediction intervals (Cattaneo, Feng & Titiunik 2021) for each post period, Jan 2016 – "
           "Jan 2022: in-sample uncertainty from the estimated weights (misspecification allowed, HC1) plus "
           "out-of-sample uncertainty (Gaussian bounds), 95% each, 200 simulations. \"Mean gap interval\" averages "
           "the per-period bounds and is a summary, not an interval for the ATT. Per-period values in "
           "scpi_intervals.csv."]
    (RESULTS / "scpi_intervals.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    for ax, (name, pool) in zip(axes, pools.items()):
        d = out[out.pool == name]
        gaps, _ = sc.fit(S, TREATED, pool, PRE)
        ax.plot(S.index, gaps.values, color="#d62728", lw=2, label="Gap: Mäntsälä − synthetic")
        ax.fill_between(d.period, d.gap_lo, d.gap_hi, color="#d62728", alpha=0.18, lw=0,
                        label="95% scpi prediction interval")
        ax.axhline(0, color="#333", lw=0.8)
        ax.axvline(2016, color="#666", ls=":", lw=1)
        ax.set_title(f"{name}, {len(pool)} donors", fontsize=11, loc="left")
        ax.set_ylabel("€/MWh")
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(fontsize=8.5, frameon=False, loc="lower left")
    fig.text(0.01, 0.005, "Type III price. Predictors: all 11 semiannual prices Jul 2010 – Jul 2015, simplex weights "
             "(scpi_pkg). Intervals: in-sample + out-of-sample uncertainty, 95% each.", fontsize=8, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIGURES / "scpi_intervals.png", dpi=170)
    print(f"Saved: {FIGURES / 'scpi_intervals.png'}")


def sensitivity():
    """Clean pool: how the intervals depend on scpi_pkg's settings (in-sample: misspecification allowed or not,
    polynomial order 0/1 in the donors' prices; out-of-sample: Gaussian, location-scale or quantile-regression
    bounds). The main table above uses u_missp=True, u_order=1, e_method='gaussian'."""
    pool = s16.clean_pool(s16.donors, 0.10)
    rows = []
    for u_missp in [True, False]:
        for u_order in [0, 1]:
            for e_method in ["gaussian", "ls", "qreg"]:
                t0 = time.time()
                try:
                    ci, _ = sc.intervals(S, TREATED, pool, PRE, POST, u_missp=u_missp, u_order=u_order,
                                         e_method=e_method)
                except Exception as e:      # some settings are not identified with 11 pre-periods
                    rows.append(dict(u_missp=u_missp, u_order=u_order, e_method=e_method, error=str(e)[:80]))
                    print(rows[-1], flush=True)
                    continue
                w = (ci.gap_hi - ci.gap_lo)
                rows.append(dict(u_missp=u_missp, u_order=u_order, e_method=e_method,
                                 mean_gap_lo=float(ci.gap_lo.mean()), mean_gap_hi=float(ci.gap_hi.mean()),
                                 mean_width=float(w.mean()), n_excl_zero=int(((ci.gap_lo > 0) | (ci.gap_hi < 0)).sum()),
                                 n_below_zero=int((ci.gap_hi < 0).sum()), n_above_zero=int((ci.gap_lo > 0).sum()),
                                 n_post=len(ci), error=""))
                print(rows[-1], f"({time.time() - t0:.0f}s)", flush=True)
    R = pd.DataFrame(rows)
    R.round(4).to_csv(RESULTS / "scpi_intervals_sensitivity.csv", index=False)
    md = ["| Misspecification allowed | Polynomial order | Out-of-sample bounds | Mean 95% gap interval | Mean width | "
          "Periods excluding 0 (below / above) |", "|---|---:|---|---|---:|---:|"]
    for t in R.itertuples():
        if t.error:
            md.append(f"| {t.u_missp} | {t.u_order} | {t.e_method} | failed: {t.error} | | |")
        else:
            md.append(f"| {t.u_missp} | {t.u_order} | {t.e_method} | [{t.mean_gap_lo:+.2f}, {t.mean_gap_hi:+.2f}] | "
                      f"{t.mean_width:.2f} | {t.n_excl_zero} of {t.n_post} ({t.n_below_zero} / {t.n_above_zero}) |")
    md += ["", f"Clean pool ({len(pool)} screened donors), main spec, 95% in-sample + 95% out-of-sample, 200 simulations, "
           "fixed seed. Main table setting: misspecification allowed, order 1 requested, Gaussian. Gap = Mäntsälä − synthetic. "
           "With 11 pre-periods scpi_pkg resets u_order and e_order to 0 (it needs more than 10 + #parameters "
           "observations to estimate higher-order moments), so the order-0 and order-1 rows coincide, and with "
           "e_order = 0 the location-scale and quantile-regression bounds coincide too."]
    (RESULTS / "scpi_intervals_sensitivity.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
    sensitivity()
