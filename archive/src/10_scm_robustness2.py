"""Step 10: Additional SCM Robustness Checks.

Check 1 — Long series (2002–2022): more pre-treatment periods, fewer donors.
Check 2 — Alternative building types (Type I and Type II): different customer segments.
Check 3 — Restricted donor pool (size-similar): networks with supply 20–100 GWh in 2019.
Predictors: every pre-treatment price (config.PRE_LAGS; all 28 pre-periods for the long series).

Input:  data/processed/series_short.csv
        data/processed/series_long.csv
        data/processed/prices_long.csv
        data/processed/production_panel.csv
Output: outputs/archive/figures/scm_robust2_long.png
        outputs/archive/figures/scm_robust2_typeI.png
        outputs/archive/figures/scm_robust2_typeII.png
        outputs/archive/figures/scm_robust2_size_restrict.png
        outputs/archive/results/scm_robust2_summary.csv
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc  # scpi_pkg simplex SCM, equal V on the lagged prices
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

# ---------- Helper ----------

def fit_scm(S_wide, treated_id, ctrl_ids, treatment_year, lag_years, post_end=POST_END):
    """Fit SCM on a wide-format panel. Returns (gaps_series, att, pre_rmspe, post_rmspe)."""
    S = S_wide.loc[S_wide.index <= post_end]
    all_periods = sorted(S.index)
    pre = sorted([p for p in all_periods if p < treatment_year])
    post = sorted([p for p in all_periods if treatment_year <= p <= post_end])

    gaps, _ = sc.fit(S, treated_id, ctrl_ids, lag_years, post_periods=post)
    gaps.name = treated_id

    pre_rmspe = np.sqrt((gaps.loc[pre] ** 2).mean())
    post_rmspe = np.sqrt((gaps.loc[post] ** 2).mean())
    att = gaps.loc[post].mean()
    return gaps, att, pre_rmspe, post_rmspe


def run_check(S_wide, label, treatment_year, lag_years, fig_path, post_end=POST_END):
    """Run main SCM + full in-space placebos. Returns summary dict."""
    S = S_wide.loc[S_wide.index <= post_end].copy()
    S.columns = S.columns.astype(str)
    controls = sorted([c for c in S.columns if c != TREATED])
    print(f"\n=== {label} ({len(controls)} donors, {S.shape[0]} periods) ===")
    sys.stdout.flush()

    # Main fit
    gaps, att, pre_r, post_r = fit_scm(S, TREATED, controls, treatment_year, lag_years, post_end)
    ratio = post_r / max(pre_r, 1e-6)
    print(f"  ATT: {att:.2f}, pre-RMSPE: {pre_r:.4f}, ratio: {ratio:.2f}")
    sys.stdout.flush()

    # In-space placebos
    pls = []
    for i, ctrl in enumerate(controls):
        ctrl_controls = [c for c in controls if c != ctrl] + [TREATED]
        try:
            _, _, pr, por = fit_scm(S, ctrl, ctrl_controls, treatment_year, lag_years, post_end)
            pls.append((pr, por))
        except Exception:
            pass
        if (i + 1) % 20 == 0:
            print(f"    placebo {i + 1}/{len(controls)}")
            sys.stdout.flush()

    pls = np.array(pls)
    p_val, p_all, n_keep = sc.placebo_p(post_r, pre_r, pls[:, 0], pls[:, 1])   # post-RMSPE, 5x pre-fit filter
    print(f"  p-value: {p_val:.3f} ({n_keep} placebos with pre-RMSPE <= 5x; all placebos: {p_all:.3f})")

    # Path plot
    fig, ax = plt.subplots(figsize=(10, 5))
    y1 = S[TREATED]
    synthetic = y1 - gaps
    ax.plot(y1.index, y1.values, "b-", lw=1.5, label="Mäntsälä (treated)")
    ax.plot(synthetic.index, synthetic.values, "r--", lw=1.5, label="Synthetic Mäntsälä")
    ax.axvline(treatment_year, color="grey", linestyle=":", lw=1, label=f"Treatment ({int(treatment_year)})")
    ax.set_xlabel("Period")
    ax.set_ylabel("DH price (EUR/MWh, incl. VAT)")
    ax.set_title(label)
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)
    print(f"  Saved: {fig_path}")

    return {
        "check": label,
        "n_donors": len(controls),
        "n_periods": S.shape[0],
        "att_eur_mwh": round(att, 2),
        "pre_rmspe": round(pre_r, 4),
        "post_rmspe": round(post_r, 4),
        "ratio": round(ratio, 2),
        "p_value": round(p_val, 3),
        "n_placebos": n_keep,
        "p_value_all": round(p_all, 3),
    }


# ======================================================================
# Baseline (series_short, Type III, all donors)
# ======================================================================

S_short = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
S_short.columns = S_short.columns.astype(str)
baseline_lags = PRE_LAGS

results = []
results.append(run_check(
    S_short, "Baseline (Type III, short series)", TREATMENT_PERIOD, baseline_lags,
    FIGURES / "scm_robust2_baseline.png",  # not saved separately, just for summary
))

# ======================================================================
# CHECK 1: Long series (2002–2022)
# ======================================================================

S_long = pd.read_csv(PROCESSED / "series_long.csv", index_col=0)
S_long.columns = S_long.columns.astype(str)
long_lags = [p for p in S_long.index if p < TREATMENT_PERIOD]  # all 28 pre-periods, Jan 2002 - Jul 2015

results.append(run_check(
    S_long, "Long series (2002–2022)", TREATMENT_PERIOD, long_lags,
    FIGURES / "scm_robust2_long.png",
))

# ======================================================================
# CHECK 2: Alternative building types
# ======================================================================

prices = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)

for btype in ["I", "II"]:
    panel = prices[(prices.method == "new") & (prices.btype == btype)].pivot_table(
        index="period", columns="nid", values="price")
    balanced = panel.dropna(axis=1)
    results.append(run_check(
        balanced, f"Type {btype}", TREATMENT_PERIOD, baseline_lags,
        FIGURES / f"scm_robust2_type{btype}.png",
    ))

# ======================================================================
# CHECK 3: Restricted donor pool (size-similar, 20–100 GWh)
# ======================================================================

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
p19 = prod[prod["year"] == 2019]
size_match = p19[(p19["supply_gwh"] >= 20) & (p19["supply_gwh"] <= 100)]
size_nids = set(size_match["price_nid"].unique())

# Intersect with series_short columns
short_cols = set(S_short.columns)
restricted_nids = (size_nids & short_cols) | {TREATED}
S_restricted = S_short[sorted(restricted_nids)]

results.append(run_check(
    S_restricted, "Size-restricted donors (20–100 GWh)", TREATMENT_PERIOD, baseline_lags,
    FIGURES / "scm_robust2_size_restrict.png",
))

# ======================================================================
# Summary CSV
# ======================================================================

summary = pd.DataFrame(results)
summary.to_csv(RESULTS / "scm_robust2_summary.csv", index=False)
print(f"\nSaved: {RESULTS / 'scm_robust2_summary.csv'}")

# Clean up baseline plot (not needed as separate output)
import os
baseline_fig = FIGURES / "scm_robust2_baseline.png"
if baseline_fig.exists():
    os.remove(baseline_fig)

plt.close("all")
print("\nDone.")
