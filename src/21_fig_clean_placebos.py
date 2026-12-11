"""Step 21: main-spec placebo figures (regenerates the scm_clean_hr10_* figures, which since commit e32c5eb had
no generating script and showed the old January-lag spec).

Main spec: 75 screened clean donors (src/donor_screen.py), all 11 pre-period prices, equal V, scpi_pkg simplex
weights; inference on post-period RMSPE among placebos with pre-RMSPE <= 5x Mäntsälä's (src/scm_scpi.py).

Output: outputs/figures/scm_clean_hr10_gaps.png     (Mäntsälä's gap: actual - synthetic)
        outputs/figures/scm_clean_hr10_placebo.png  (gap with in-space placebos passing the 5x filter)
        outputs/figures/scm_clean_hr10_ratios.png   (distribution of the test statistic, post-period RMSPE;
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
FOOT = (f"Type III price. {len(POOL)} screened clean donors (hr_share ≤ 10% in every year 2016–2022), all 11 semiannual prices "
        "Jul 2010 – Jul 2015, equal V, scpi_pkg simplex weights.")


def style(ax):
    ax.axvline(2016, color="#666", ls=":", lw=1)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)


def main():
    gaps, _ = s16.fit_panel(S, TREATED, POOL, PRE)
    pre_r, post_r = s16.rmspe(gaps, PRE), s16.rmspe(gaps, POST)
    pl_gaps, pl = [], []
    for c in POOL:
        g, _ = s16.fit_panel(S, c, [x for x in POOL if x != c] + [TREATED], PRE)
        pl_gaps.append(g)
        pl.append((s16.rmspe(g, PRE), s16.rmspe(g, POST)))
    pl = np.array(pl)
    keep = sc.placebo_keep(pre_r, pl[:, 0])
    p, p_all, n_keep = sc.placebo_p(post_r, pre_r, pl[:, 0], pl[:, 1])
    att = float(gaps.loc[POST].mean())

    # gaps
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.plot(S.index, gaps.values, color="#d62728", lw=2.2, label=f"Mäntsälä − synthetic (ATT {att:+.2f} €/MWh)")
    ax.axhline(0, color="#333", lw=0.8)
    style(ax)
    ax.set_title("Gap: Mäntsälä − synthetic Mäntsälä, main specification", loc="left", fontsize=11)
    ax.set_ylabel("€/MWh")
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.text(0.01, 0.005, FOOT + f"\nPre-RMSPE {pre_r:.2f} €/MWh.", fontsize=7.5, color="#555")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIGURES / "scm_clean_hr10_gaps.png", dpi=170)
    plt.close(fig)

    # placebos
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for g, k in zip(pl_gaps, keep):
        if k:
            ax.plot(S.index, g.values, color="#bbb", lw=0.7, alpha=0.8)
    ax.plot([], [], color="#bbb", lw=1, label=f"{n_keep} placebos (pre-RMSPE ≤ 5× Mäntsälä's)")
    ax.plot(S.index, gaps.values, color="#d62728", lw=2.2, label=f"Mäntsälä (ATT {att:+.2f} €/MWh)")
    ax.axhline(0, color="#333", lw=0.8)
    style(ax)
    ax.set_title("In-space placebos: gap for each donor treated as if it were Mäntsälä", loc="left", fontsize=11)
    ax.set_ylabel("€/MWh")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.text(0.01, 0.005, FOOT + f"\nPlacebo p (post-RMSPE) = {p:.2f}; {p_all:.2f} with all {len(POOL)} placebos.",
             fontsize=7.5, color="#555")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIGURES / "scm_clean_hr10_placebo.png", dpi=170)
    plt.close(fig)

    # test-statistic distribution
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.hist(pl[keep, 1], bins=20, color="#ddd", edgecolor="#888", label=f"{n_keep} placebos (pre-RMSPE ≤ 5× Mäntsälä's)")
    ax.axvline(post_r, color="#d62728", lw=2.2, label=f"Mäntsälä (post-RMSPE {post_r:.2f}, p = {p:.2f})")
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Placebo distribution of the test statistic: post-period RMSPE", loc="left", fontsize=11)
    ax.set_xlabel("Post-period RMSPE, Jan 2016 – Jan 2022 (€/MWh)")
    ax.set_ylabel("Number of placebos")
    ax.legend(frameon=False, fontsize=9)
    fig.text(0.01, 0.005, FOOT + "\np = (1 + #placebos with post-RMSPE ≥ Mäntsälä's) / (1 + #placebos).",
             fontsize=7.5, color="#555")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIGURES / "scm_clean_hr10_ratios.png", dpi=170)
    plt.close(fig)
    print(f"pre-RMSPE {pre_r:.3f}  ATT {att:+.2f}  post-RMSPE {post_r:.3f}  p {p:.2f} ({n_keep} kept)  p_all {p_all:.2f}")


if __name__ == "__main__":
    main()
