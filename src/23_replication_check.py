"""Step 23: replication check (#studyreplication): the main specification refitted with an independent solver.

scpi_pkg (src/scm_scpi.py, cvxpy) and an independent scipy solver (src/scm_helpers.py scm_weights, formerly step 06: bounded least squares,
lsq_linear method='bvls', sum-to-one enforced by a heavily weighted extra row) solve the same problem:
minimise the pre-period sum of squared gaps over w >= 0, sum w = 1. For each pool this compares the donor
weights, the pre-period objective, the ATT and the placebo p-value (every placebo refitted with both solvers).
Where the pre-period fit is perfect the weights are not unique, so weights can differ while the fit agrees.

Output: outputs/results/replication_check.csv, outputs/results/replication_check.md
"""
import importlib
import numpy as np
import pandas as pd
import scm_scpi as sc
import scm_helpers as h
from config import RESULTS, TREATED

s16 = importlib.import_module("16_scm_pool_cutoffs_mde")
S, PRE, POST = s16.S, s16.PRE, s16.POST


def fit_scipy(treated, ctrls):
    w = h.scm_weights(S.loc[PRE, treated].values, S.loc[PRE, ctrls].values)
    gaps = S[treated] - S[ctrls].values @ w
    return gaps, pd.Series(w, index=ctrls)


def stats(fitter, pool):
    gaps, w = fitter(TREATED, pool)
    pre_r, post_r = s16.rmspe(gaps, PRE), s16.rmspe(gaps, POST)
    pl = []
    for c in pool:
        g, _ = fitter(c, [x for x in pool if x != c] + [TREATED])
        pl.append((s16.rmspe(g, PRE), s16.rmspe(g, POST)))
    pl = np.array(pl)
    p, p_all, _ = sc.placebo_p(post_r, pre_r, pl[:, 0], pl[:, 1])
    return dict(pre=pre_r, att=float(gaps.loc[POST].mean()), p=p, p_all=p_all), w, pl


def main():
    pools = {"Clean, screened (main)": s16.clean_pool(s16.donors, 0.10), "Full, screened": s16.donors}
    rows = []
    for name, pool in pools.items():
        a, wa, pla = stats(lambda t, c: s16.fit_panel(S, t, c, PRE), pool)
        b, wb, plb = stats(fit_scipy, pool)
        rows.append(dict(pool=name, n_donors=len(pool),
                         pre_rmspe_scpi=a["pre"], pre_rmspe_scipy=b["pre"],
                         att_scpi=a["att"], att_scipy=b["att"], p_scpi=a["p"], p_scipy=b["p"],
                         p_all_scpi=a["p_all"], p_all_scipy=b["p_all"],
                         max_abs_weight_diff=float((wa - wb).abs().max()),
                         max_abs_placebo_pre_rmspe_diff=float(np.abs(pla[:, 0] - plb[:, 0]).max()),
                         max_abs_placebo_post_rmspe_diff=float(np.abs(pla[:, 1] - plb[:, 1]).max()),
                         # same, among placebos whose pre-period fit is not perfect under either solver
                         max_abs_placebo_post_rmspe_diff_imperfect=float(np.abs(pla[:, 1] - plb[:, 1])[
                             (pla[:, 0] > 0.01) & (plb[:, 0] > 0.01)].max()),
                         n_placebos_perfect_fit=int(((pla[:, 0] <= 0.01) | (plb[:, 0] <= 0.01)).sum())))
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
    R = pd.DataFrame(rows)
    R.round(4).to_csv(RESULTS / "replication_check.csv", index=False)
    md = ["| Pool | Donors | Pre-RMSPE scpi / scipy | ATT scpi / scipy | p scpi / scipy | Max weight diff | "
          "Max placebo post-RMSPE diff (all / imperfect pre-fit) | Placebos with perfect pre-fit |",
          "|---|---:|---|---|---|---:|---:|---:|"]
    for t in R.itertuples():
        md.append(f"| {t.pool} | {t.n_donors} | {t.pre_rmspe_scpi:.4f} / {t.pre_rmspe_scipy:.4f} | "
                  f"{t.att_scpi:+.3f} / {t.att_scipy:+.3f} | {t.p_scpi:.3f} / {t.p_scipy:.3f} | "
                  f"{t.max_abs_weight_diff:.4f} | {t.max_abs_placebo_post_rmspe_diff:.3f} / "
                  f"{t.max_abs_placebo_post_rmspe_diff_imperfect:.3f} | {t.n_placebos_perfect_fit} |")
    md += ["", "scpi_pkg (cvxpy) vs step 06's scipy solver (lsq_linear, bvls) on the same problem: pre-period "
           "prices matched with w ≥ 0, Σw = 1, equal V. Placebo p on post-period RMSPE with the 5× filter, every "
           "placebo refitted with each solver. Placebos with a perfect pre-period fit have non-unique weights, so "
           "their post-period gaps can differ between solvers even when both fits are optimal."]
    (RESULTS / "replication_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
