"""Step 8: Classic Synthetic Control Method (Abadie, Diamond & Hainmueller) fitted with scpi_pkg
(Cattaneo, Feng, Palomba & Titiunik) through src/scm_scpi.py.

Input:  data/processed/series_short.csv
Output: outputs/archive/figures/scm_scpi_path.png
        outputs/archive/figures/scm_scpi_gaps.png
        outputs/archive/figures/scm_scpi_placebo.png
        outputs/archive/results/scm_scpi_weights.csv
        outputs/archive/results/scm_scpi_summary.csv
        outputs/archive/results/scm_scpi_gaps.csv

Treatment: Mäntsälä (114.01), Jan 2016. Post-period ends Jan 2022 (before energy crisis).

Predictors: all 11 pre-period prices (config.PRE_LAGS).
Weights: scpi_pkg simplex constraint, V = identity on the lagged prices (equal weights, no nested
V-optimization; standard when predictors are all lagged outcomes, ADH 2010, §3.1).
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

# ---------- 1. Load & reshape to long format ----------

S = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
S.columns = S.columns.astype(str)
S = S.loc[S.index <= POST_END]

long = S.stack().reset_index()
long.columns = ["period", "unit", "price"]

controls = sorted([c for c in S.columns if c != TREATED])
all_periods = sorted(S.index)
pre_periods = sorted(S.index[S.index < TREATMENT_PERIOD])
post_periods = sorted(S.index[(S.index >= TREATMENT_PERIOD) & (S.index <= POST_END)])

print(f"Units: {len(S.columns)}, Donors: {len(controls)}, "
      f"Pre-periods: {len(pre_periods)}, Post-periods: {len(post_periods)}")
sys.stdout.flush()

# ---------- 2. Lagged outcomes as predictors ----------

lag_years = PRE_LAGS  # all 11 pre-period prices, Jul 2010 - Jul 2015
special_preds = [("price", [yr], "mean") for yr in lag_years]
n_preds = len(special_preds)

# ---------- 3. Helper to fit one unit ----------

def fit_unit(treated_id, ctrl_ids):
    """Fit scpi_pkg simplex SCM for one treated unit, matching the prices in lag_years.
    Returns (donor weights, full_gaps_series)."""
    full_gaps, w = sc.fit(S, treated_id, ctrl_ids, lag_years)
    full_gaps.name = treated_id
    return w, full_gaps

# ---------- 4. Main fit ----------

print("Fitting main Synth for Mäntsälä...")
sys.stdout.flush()
w_all, gaps = fit_unit(TREATED, controls)

# Weights
w = w_all.round(4).rename("weights")
w = w[w > 0.001]
print("\n=== Control unit weights (> 0.001) ===")
print(w[w > 0.001].sort_values(ascending=False).to_string())

# Summary table
summary = pd.DataFrame({"treated": S.loc[lag_years, TREATED].values,
                        "synthetic": S.loc[lag_years, controls].values @ w_all.values,
                        "sample_mean": S.loc[lag_years, controls].mean(axis=1).values},
                       index=[f"price_{y}" for y in lag_years]).round(3)
print("\n=== Predictor balance ===")
print(summary.to_string())

# ATT — manual from full gaps
att_val = gaps.loc[post_periods].mean()
att_se = gaps.loc[post_periods].std() / np.sqrt(len(post_periods))
print(f"\n=== Average Treatment Effect (ATT) ===")
print(f"ATT: {att_val:.2f} EUR/MWh")
print(f"SE:  {att_se:.2f}")

# Pre-period fit
pre_rmspe = np.sqrt((gaps.loc[pre_periods] ** 2).mean())
post_rmspe = np.sqrt((gaps.loc[post_periods] ** 2).mean())
print(f"\nPre-period RMSPE: {pre_rmspe:.4f}")
print(f"Post-period RMSPE: {post_rmspe:.4f}")
print(f"Post/Pre RMSPE ratio: {post_rmspe / pre_rmspe:.2f}")
sys.stdout.flush()

# ---------- 5. Save outputs ----------

w.to_csv(RESULTS / "scm_scpi_weights.csv")
summary.to_csv(RESULTS / "scm_scpi_summary.csv")
gaps.to_frame("gap_eur").to_csv(RESULTS / "scm_scpi_gaps.csv")

# ---------- 6. Path plot ----------

fig, ax = plt.subplots(figsize=(10, 5))
y1 = S[TREATED]
synthetic = y1 - gaps
ax.plot(y1.index, y1.values, "b-", linewidth=1.5, label="Mäntsälä (treated)")
ax.plot(synthetic.index, synthetic.values, "r--", linewidth=1.5, label="Synthetic Mäntsälä")
ax.axvline(TREATMENT_PERIOD, color="grey", linestyle=":", linewidth=1, label="Treatment (2016)")
ax.set_xlabel("Period")
ax.set_ylabel("DH price (EUR/MWh, incl. VAT)")
ax.set_title("Mäntsälä vs. Synthetic Mäntsälä")
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig(FIGURES / "scm_scpi_path.png", dpi=150)
print(f"\nSaved: {FIGURES / 'scm_scpi_path.png'}")

# Gaps plot
fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.plot(gaps.index, gaps.values, "b-", linewidth=1.5)
ax2.axhline(0, color="grey", linestyle="--", linewidth=0.8)
ax2.axvline(TREATMENT_PERIOD, color="red", linestyle="--", linewidth=1, label="Treatment (2016)")
ax2.set_xlabel("Period")
ax2.set_ylabel("Gap (EUR/MWh)")
ax2.set_title("Treatment Effect: Mäntsälä − Synthetic Mäntsälä")
ax2.legend()
ax2.grid(True, alpha=0.3)
fig2.tight_layout()
fig2.savefig(FIGURES / "scm_scpi_gaps.png", dpi=150)
print(f"Saved: {FIGURES / 'scm_scpi_gaps.png'}")
sys.stdout.flush()

# ---------- 7. In-space placebo test ----------

print("\nRunning in-space placebo tests...")
sys.stdout.flush()
placebo_gaps = {TREATED: gaps}

for i, ctrl in enumerate(controls):
    ctrl_controls = [c for c in controls if c != ctrl] + [TREATED]
    try:
        _, g = fit_unit(ctrl, ctrl_controls)
        placebo_gaps[ctrl] = g
    except Exception as e:
        print(f"  Placebo {ctrl} failed: {e}")
    if (i + 1) % 20 == 0:
        print(f"  {i + 1}/{len(controls)} done")
        sys.stdout.flush()

print(f"  {len(placebo_gaps)} placebos completed (incl. treated)")

# Placebo p-value: post-RMSPE, placebos with pre-RMSPE <= 5x treated (src/scm_scpi.py)
rm = {u: (np.sqrt((g.loc[pre_periods] ** 2).mean()), np.sqrt((g.loc[post_periods] ** 2).mean()))
      for u, g in placebo_gaps.items()}
pl = np.array([v for u, v in rm.items() if u != TREATED])
p_value, p_all, n_keep = sc.placebo_p(rm[TREATED][1], rm[TREATED][0], pl[:, 0], pl[:, 1])
print(f"\nPlacebo p-value (post-RMSPE, {n_keep} placebos with pre-RMSPE <= 5x): {p_value:.3f}; all placebos: {p_all:.3f}")

# Placebo gaps plot — exclude units with pre-RMSPE > 5x treated
treated_pre_rmspe = np.sqrt((placebo_gaps[TREATED].loc[pre_periods] ** 2).mean())
threshold = 5 * treated_pre_rmspe

fig3, ax3 = plt.subplots(figsize=(10, 5))
n_plotted = 0
for unit, g in placebo_gaps.items():
    unit_pre_rmspe = np.sqrt((g.loc[pre_periods] ** 2).mean())
    if unit == TREATED:
        ax3.plot(g.index, g.values, "b-", linewidth=2, label=f"Mäntsälä ({TREATED})", zorder=10)
    elif unit_pre_rmspe <= threshold:
        ax3.plot(g.index, g.values, color="grey", linewidth=0.4, alpha=0.5)
        n_plotted += 1

ax3.axhline(0, color="black", linestyle="-", linewidth=0.5)
ax3.axvline(TREATMENT_PERIOD, color="red", linestyle="--", linewidth=1, label="Treatment (2016)")
ax3.set_xlabel("Period")
ax3.set_ylabel("Gap (EUR/MWh)")
ax3.set_title(f"In-space placebos ({n_plotted} donors with pre-RMSPE ≤ {threshold:.1f})")
ax3.legend()
ax3.grid(True, alpha=0.3)
fig3.tight_layout()
fig3.savefig(FIGURES / "scm_scpi_placebo.png", dpi=150)
print(f"Saved: {FIGURES / 'scm_scpi_placebo.png'}")

plt.close("all")
print("\nDone.")
