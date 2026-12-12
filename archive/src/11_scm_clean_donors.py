"""Step 11: SCM with Contaminated Donor Exclusion.

Some donors adopted significant heat recovery (hr) during the post-treatment period,
which could bias ATT toward zero. This script re-runs SCM with clean donor pools:

1. Full pool (baseline, for comparison)
2. Exclude donors with hr_share > 10% in any post-treatment year (2019–2024)
3. Exclude donors with hr_share growth > 10pp from 2015 to post-treatment max

Donors with no production data are kept (conservative — can't confirm contamination).
Predictors: all 11 pre-period prices (config.PRE_LAGS), equal V.

Input:  data/processed/series_short.csv
        data/processed/production_panel.csv
Output: outputs/archive/figures/scm_clean_full.png
        outputs/archive/figures/scm_clean_hr10.png
        outputs/archive/figures/scm_clean_growth10.png
        outputs/archive/results/scm_clean_donors_summary.csv
        outputs/archive/results/scm_clean_donors_excluded.csv
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc  # scpi_pkg simplex SCM, equal V on the lagged prices
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END, PRE_LAGS

# ---------- Helpers (reused from step 10) ----------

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
# Load data
# ======================================================================

S_short = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
S_short.columns = S_short.columns.astype(str)
baseline_lags = PRE_LAGS

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})

all_donors = sorted([c for c in S_short.columns if c != TREATED])
print(f"Total donors in price panel: {len(all_donors)}")

# ======================================================================
# Identify contaminated donors
# ======================================================================

post_prod = prod[prod["year"].isin([2019, 2020, 2021, 2022, 2023, 2024])]
pre_prod = prod[prod["year"] == 2015]

# Strategy 1: hr_share > 10% in any post-treatment year
max_hr_post = post_prod.groupby("price_nid")["hr_share"].max()
exclude_hr10 = set(max_hr_post[max_hr_post > 0.10].index) - {TREATED}

# Strategy 2: hr_share growth > 10pp from 2015 baseline to post-treatment max
hr_2015 = pre_prod.groupby("price_nid")["hr_share"].max()
hr_growth = max_hr_post.subtract(hr_2015, fill_value=0)
exclude_growth10 = set(hr_growth[hr_growth > 0.10].index) - {TREATED}

# Donors with no production data at all — keep them (conservative)
donors_in_prod = set(prod["price_nid"].unique())
donors_no_prod = set(all_donors) - donors_in_prod
print(f"Donors with no production data (kept): {len(donors_no_prod)}")
print(f"Excluded by hr_share > 10%: {len(exclude_hr10)}")
print(f"Excluded by hr_share growth > 10pp: {len(exclude_growth10)}")

# Build excluded donors detail table
excluded_rows = []
for nid in sorted(exclude_hr10 | exclude_growth10):
    hr_post_val = max_hr_post.get(nid, np.nan)
    hr_pre_val = hr_2015.get(nid, np.nan)
    growth_val = hr_growth.get(nid, np.nan)
    excluded_rows.append({
        "price_nid": nid,
        "hr_share_2015": round(hr_pre_val, 4) if pd.notna(hr_pre_val) else None,
        "max_hr_share_post": round(hr_post_val, 4) if pd.notna(hr_post_val) else None,
        "hr_growth_pp": round(growth_val, 4) if pd.notna(growth_val) else None,
        "excluded_hr10": nid in exclude_hr10,
        "excluded_growth10": nid in exclude_growth10,
    })

excluded_df = pd.DataFrame(excluded_rows)
excluded_df.to_csv(RESULTS / "scm_clean_donors_excluded.csv", index=False)
print(f"Saved: {RESULTS / 'scm_clean_donors_excluded.csv'}")

# ======================================================================
# Build filtered panels
# ======================================================================

# Intersect exclusion sets with actual donors in price panel
exclude_hr10_in_panel = exclude_hr10 & set(all_donors)
exclude_growth10_in_panel = exclude_growth10 & set(all_donors)

cols_hr10 = [TREATED] + sorted([c for c in all_donors if c not in exclude_hr10_in_panel])
cols_growth10 = [TREATED] + sorted([c for c in all_donors if c not in exclude_growth10_in_panel])

S_hr10 = S_short[cols_hr10]
S_growth10 = S_short[cols_growth10]

print(f"\nPool sizes — full: {len(all_donors)}, hr10: {len(cols_hr10)-1}, growth10: {len(cols_growth10)-1}")

# ======================================================================
# Run SCM for each pool
# ======================================================================

results = []

results.append(run_check(
    S_short, "Full pool (baseline)", TREATMENT_PERIOD, baseline_lags,
    FIGURES / "scm_clean_full.png",
))

results.append(run_check(
    S_hr10, "Exclude hr_share > 10%", TREATMENT_PERIOD, baseline_lags,
    FIGURES / "scm_clean_hr10.png",
))

results.append(run_check(
    S_growth10, "Exclude hr_share growth > 10pp", TREATMENT_PERIOD, baseline_lags,
    FIGURES / "scm_clean_growth10.png",
))

# ======================================================================
# Summary CSV
# ======================================================================

summary = pd.DataFrame(results)
summary.to_csv(RESULTS / "scm_clean_donors_summary.csv", index=False)
print(f"\nSaved: {RESULTS / 'scm_clean_donors_summary.csv'}")

plt.close("all")
print("\nDone.")
