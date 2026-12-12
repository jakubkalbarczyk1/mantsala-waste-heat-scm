"""Step 9: SCM Robustness Checks.

Check 1 — Alternative treatment years (in-time placebos):
    2017 (further heat-recovery jump to 46.5%) and 2014 (pure placebo, no treatment).
Check 2 — Leave-one-out on top donors:
    Drop each donor with W > 0.01 one at a time, re-run main SCM (treatment=2016).
Predictors: every price period before the (alternative) treatment date; config.PRE_LAGS for 2016.

Input:  data/processed/series_short.csv
        outputs/archive/results/scm_scpi_weights.csv
Output: outputs/archive/figures/scm_robust_alt_year_2014.png
        outputs/archive/figures/scm_robust_alt_year_2017.png
        outputs/archive/figures/scm_robust_loo.png
        outputs/archive/results/scm_robust_alt_year_summary.csv
        outputs/archive/results/scm_robust_loo_summary.csv
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc  # scpi_pkg simplex SCM, equal V on the lagged prices
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

# ---------- Load data ----------

S = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
S.columns = S.columns.astype(str)
S = S.loc[S.index <= POST_END]

long = S.stack().reset_index()
long.columns = ["period", "unit", "price"]

controls = sorted([c for c in S.columns if c != TREATED])
all_periods = sorted(S.index)

# ---------- Helper ----------

def fit_scm(treated_id, ctrl_ids, treatment_year, lag_years, post_end=POST_END):
    """Fit SCM with given treatment year and lag years.
    Returns (gaps_series, att, pre_rmspe, post_rmspe)."""
    pre = sorted([p for p in all_periods if p < treatment_year])
    post = sorted([p for p in all_periods if treatment_year <= p <= post_end])

    gaps, _ = sc.fit(S, treated_id, ctrl_ids, lag_years, post_periods=post)
    gaps.name = treated_id

    pre_rmspe = np.sqrt((gaps.loc[pre] ** 2).mean())
    post_rmspe = np.sqrt((gaps.loc[post] ** 2).mean())
    att = gaps.loc[post].mean()
    return gaps, att, pre_rmspe, post_rmspe


# ======================================================================
# CHECK 1: Alternative treatment years
# ======================================================================

# (treatment_year, lag_years, post_end); lags = every price period before the treatment year
# 2014 placebo must end before real treatment (2016) to stay clean
alt_years = {
    2014.0: ([p for p in PRE_LAGS if p < 2014.0],            TREATMENT_PERIOD - 0.5),  # end at 2015.5
    2016.0: (PRE_LAGS,                                       POST_END),                # baseline
    2017.0: (PRE_LAGS + [2016.0, 2016.5],                    POST_END),                # real shift
}

alt_results = []

for year, (lags, year_post_end) in alt_years.items():
    label = f"treatment={int(year)}"
    print(f"\n--- {label} ---")
    sys.stdout.flush()

    pre = sorted([p for p in all_periods if p < year])
    post = sorted([p for p in all_periods if year <= p <= year_post_end])

    # Main fit
    gaps, att, pre_r, post_r = fit_scm(TREATED, controls, year, lags, post_end=year_post_end)
    ratio = post_r / max(pre_r, 1e-6)
    print(f"  ATT: {att:.2f}, pre-RMSPE: {pre_r:.4f}, post/pre ratio: {ratio:.2f}")

    # In-space placebos for p-value
    pls = []
    for i, ctrl in enumerate(controls):
        ctrl_controls = [c for c in controls if c != ctrl] + [TREATED]
        try:
            g, _, pr, por = fit_scm(ctrl, ctrl_controls, year, lags, post_end=year_post_end)
            pls.append((pr, por))
        except Exception:
            pass
        if (i + 1) % 20 == 0:
            print(f"    placebo {i + 1}/{len(controls)}")
            sys.stdout.flush()

    pls = np.array(pls)
    p_val, p_all, n_keep = sc.placebo_p(post_r, pre_r, pls[:, 0], pls[:, 1])   # post-RMSPE, 5x pre-fit filter
    print(f"  p-value: {p_val:.3f} ({n_keep} placebos with pre-RMSPE <= 5x; all placebos: {p_all:.3f})")

    alt_results.append({
        "treatment_year": int(year),
        "att_eur_mwh": round(att, 2),
        "pre_rmspe": round(pre_r, 4),
        "post_rmspe": round(post_r, 4),
        "ratio": round(ratio, 2),
        "p_value": round(p_val, 3),
        "n_placebos": n_keep,
        "p_value_all": round(p_all, 3),
    })

    # Path plot for non-baseline years
    if year != TREATMENT_PERIOD:
        fig, ax = plt.subplots(figsize=(10, 5))
        y1 = S[TREATED]
        synthetic = y1 - gaps
        ax.plot(y1.index, y1.values, "b-", lw=1.5, label="Mäntsälä (treated)")
        ax.plot(synthetic.index, synthetic.values, "r--", lw=1.5, label="Synthetic Mäntsälä")
        ax.axvline(year, color="grey", linestyle=":", lw=1, label=f"Treatment ({int(year)})")
        ax.set_xlabel("Period")
        ax.set_ylabel("DH price (EUR/MWh, incl. VAT)")
        ax.set_title(f"In-time placebo: treatment = {int(year)}")
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fname = FIGURES / f"scm_robust_alt_year_{int(year)}.png"
        fig.savefig(fname, dpi=150)
        plt.close(fig)
        print(f"  Saved: {fname}")

# Summary CSV
alt_df = pd.DataFrame(alt_results)
alt_df.to_csv(RESULTS / "scm_robust_alt_year_summary.csv", index=False)
print(f"\nSaved: {RESULTS / 'scm_robust_alt_year_summary.csv'}")
sys.stdout.flush()

# ======================================================================
# CHECK 2: Leave-one-out on top donors
# ======================================================================

print("\n\n=== Leave-one-out robustness ===")
sys.stdout.flush()

weights = pd.read_csv(RESULTS / "scm_scpi_weights.csv", dtype={0: str})
weights = weights.set_index(weights.columns[0])
top_donors = weights[weights["weights"] > 0.01].index.tolist()
print(f"Top donors (W > 0.01): {len(top_donors)}")

baseline_lags = PRE_LAGS

# Baseline fit
baseline_gaps, baseline_att, _, _ = fit_scm(TREATED, controls, TREATMENT_PERIOD, baseline_lags)

loo_results = []

for donor in top_donors:
    reduced_controls = [c for c in controls if c != donor]
    try:
        g, att, pre_r, post_r = fit_scm(TREATED, reduced_controls, TREATMENT_PERIOD, baseline_lags)
        loo_results.append({
            "dropped_donor": donor,
            "att_eur_mwh": round(att, 2),
            "pre_rmspe": round(pre_r, 4),
            "post_rmspe": round(post_r, 4),
            "ratio": round(post_r / max(pre_r, 1e-6), 2),
        })
        print(f"  Drop {donor}: ATT={att:.2f}")
    except Exception as e:
        print(f"  Drop {donor}: FAILED ({e})")
    sys.stdout.flush()

# Add baseline row
loo_results.insert(0, {
    "dropped_donor": "none (baseline)",
    "att_eur_mwh": round(baseline_att, 2),
    "pre_rmspe": round(np.sqrt((baseline_gaps.loc[[p for p in all_periods if p < TREATMENT_PERIOD]] ** 2).mean()), 4),
    "post_rmspe": round(np.sqrt((baseline_gaps.loc[[p for p in all_periods if TREATMENT_PERIOD <= p <= POST_END]] ** 2).mean()), 4),
    "ratio": "",
})

loo_df = pd.DataFrame(loo_results)
loo_df.to_csv(RESULTS / "scm_robust_loo_summary.csv", index=False)
print(f"\nSaved: {RESULTS / 'scm_robust_loo_summary.csv'}")

# Leave-one-out overlay plot
fig, ax = plt.subplots(figsize=(10, 5))

y1 = S[TREATED]
baseline_synthetic = y1 - baseline_gaps
ax.plot(y1.index, y1.values, "b-", lw=2, label="Mäntsälä (treated)", zorder=10)
ax.plot(baseline_synthetic.index, baseline_synthetic.values, "r--", lw=2, label="Synthetic (baseline)", zorder=9)

for donor in top_donors:
    reduced_controls = [c for c in controls if c != donor]
    try:
        g, _, _, _ = fit_scm(TREATED, reduced_controls, TREATMENT_PERIOD, baseline_lags)
        synth_loo = y1 - g
        ax.plot(synth_loo.index, synth_loo.values, color="grey", lw=0.8, alpha=0.6)
    except Exception:
        pass

ax.axvline(TREATMENT_PERIOD, color="grey", linestyle=":", lw=1, label="Treatment (2016)")
ax.set_xlabel("Period")
ax.set_ylabel("DH price (EUR/MWh, incl. VAT)")
ax.set_title(f"Leave-one-out: dropping each top donor (n={len(top_donors)})")
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig(FIGURES / "scm_robust_loo.png", dpi=150)
plt.close(fig)
print(f"Saved: {FIGURES / 'scm_robust_loo.png'}")

plt.close("all")
print("\nDone.")
