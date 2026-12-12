"""Step 21: paper Fig 5, the distribution of the placebo test statistic for the main spec.
(The gap and placebo-gap figures this step also drew until 2026-12-12, superseded by Fig 4, reproduce at tag
history-2026-12.)

Main spec: 75 screened clean donors (src/donor_screen.py), all 11 pre-period prices, equal V, scpi_pkg simplex
weights; inference on post-period RMSPE among placebos with pre-RMSPE <= 5x Mäntsälä's (src/scm_scpi.py).

Output: outputs/figures/scm_clean_hr10_ratios.png   (distribution of the test statistic, post-period RMSPE;
                                                      file name kept from the old post/pre ratio figure)
"""
import importlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scm_scpi as sc
from config import FIGURES, TREATED

s16 = importlib.import_module("16_scm_pool_cutoffs_mde")
S, PRE, POST = s16.S, s16.PRE, s16.POST
POOL = s16.clean_pool(s16.donors, 0.10)
assert len(POOL) == 75
def main():
    gaps, _ = s16.fit_panel(S, TREATED, POOL, PRE)
    pre_r, post_r = s16.rmspe(gaps, PRE), s16.rmspe(gaps, POST)
    pl = []
    for c in POOL:
        g, _ = s16.fit_panel(S, c, [x for x in POOL if x != c] + [TREATED], PRE)
        pl.append((s16.rmspe(g, PRE), s16.rmspe(g, POST)))
    pl = np.array(pl)
    keep = sc.placebo_keep(pre_r, pl[:, 0])
    p, p_all, n_keep = sc.placebo_p(post_r, pre_r, pl[:, 0], pl[:, 1])
    att = float(gaps.loc[POST].mean())

    # test-statistic distribution
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.hist(pl[keep, 1], bins=20, color="#ddd", edgecolor="#888", label=f"{n_keep} placebos (pre-RMSPE ≤ 5× Mäntsälä's)")
    ax.axvline(post_r, color="#d62728", lw=2.2, label=f"Mäntsälä (post-RMSPE {post_r:.2f}, p = {p:.2f})")
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Post-period RMSPE, Jan 2016 – Jan 2022 (€/MWh)")
    ax.set_ylabel("Number of placebos")
    ax.legend(frameon=False, fontsize=9)
    # no footer (2026-12-12): the paper's caption carries it
    fig.tight_layout()
    fig.savefig(FIGURES / "scm_clean_hr10_ratios.png", dpi=170)
    plt.close(fig)
    print(f"pre-RMSPE {pre_r:.3f}  ATT {att:+.2f}  post-RMSPE {post_r:.3f}  p {p:.2f} ({n_keep} kept)  p_all {p_all:.2f}")


if __name__ == "__main__":
    main()
