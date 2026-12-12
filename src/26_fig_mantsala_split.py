"""Step 26: paper Figures 1 and 2 (until 2026-12-12 also drawn as one two-panel figure by step 24, now archived).

Same style as step 14's scm_clean_paths.png: 16 cm wide, 9 pt, no title inside the image, no source footer.
Both shade the post period Jan 2016 - Jan 2022 (ending at 2022.0) with a dotted line at Jan 2016.

  mantsala_heat_sources.png  heat-recovery and natural-gas shares, 2010-2024 (annual, plotted mid-year)
  mantsala_price.png         Type III total price and energy fee, Jul 2010 - Jul 2024, fee changes annotated

2010-2016 shares are company rows (Mäntsälän Sähkö / Nivos Energia) incl. the small Saari network (114.02),
as in docs/DATA_NOTES.md; the source note belongs in the caption.

Input:  data/processed/production_panel.csv, prices_long.csv
Output: outputs/figures/mantsala_heat_sources.png, mantsala_price.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from config import PROCESSED, FIGURES, TREATED, TREATMENT_PERIOD, POST_END

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
m = prod[prod.price_nid == TREATED].set_index("year").sort_index()
assert m.index.is_unique and m.index.min() == 2010 and m.index.max() == 2024

pr = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
p = pr[(pr.nid == TREATED) & (pr.btype == "III") & pr.period.between(2010.5, 2024.5)]
p = p[(p.period != 2010.5) | (p.method == "new")].set_index("period").sort_index()  # Jul 2010 published twice
assert p.index.is_unique

W_IN, H_IN, FS = 16 / 2.54, 3.4, 9
RC = {'font.size': FS, 'axes.labelsize': FS, 'xtick.labelsize': FS - 0.5,
      'ytick.labelsize': FS - 0.5, 'legend.fontsize': FS - 0.5}


def frame(ax):
    ax.axvspan(TREATMENT_PERIOD, POST_END, color="#d62728", alpha=0.06, lw=0)
    ax.axvline(TREATMENT_PERIOD, color="#666", ls=":", lw=1)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(2010.5, 2025)
    ax.set_xticks(range(2011, 2025))


with plt.rc_context(RC):
    f1, ax = plt.subplots(figsize=(W_IN, H_IN))
    yrs = m.index + 0.5  # annual values plotted mid-year
    ax.plot(yrs, m.hr_share * 100, color="#d62728", lw=2, marker="o", ms=3.5,
            label="Heat recovery (share of heat supply)")
    ax.plot(yrs, m.sh_gas * 100, color="#555", lw=1.8, marker="s", ms=3, label="Natural gas (share of fuel input)")
    ax.set_ylabel("Share (%)")
    ax.set_ylim(0, 100)
    frame(ax)
    ax.legend(frameon=True, framealpha=0.9, facecolor="white", edgecolor="none", loc="lower right")
    f1.tight_layout(); f1.savefig(FIGURES / "mantsala_heat_sources.png", dpi=300); plt.close(f1)

    f2, ax = plt.subplots(figsize=(W_IN, H_IN))
    ax.step(p.index, p.price, where="post", color="#111", lw=1.8, label="Total price (energy + fixed fee)")
    ax.step(p.index, p.energy, where="post", color="#1f77b4", lw=1.5, ls="--", label="Energy fee")
    for t, txt, off in [(2016.0, "Jan 2016\n95.53 → 89.33", (-30, -30)), (2017.5, "Jul 2017\n→ 88.00", (14, -30)),
                        (2022.5, "Jul 2022\n→ 96.68", (30, -34))]:
        ax.annotate(txt, (t, p.energy.loc[t]), xytext=off, textcoords="offset points", fontsize=FS - 1.5,
                    color="#1f77b4", ha="center", arrowprops=dict(arrowstyle="-", color="#1f77b4", lw=0.7))
    ax.set_ylabel("Type III price (€/MWh incl. VAT)")
    ax.set_ylim(60, 120)
    frame(ax)
    ax.legend(frameon=False, loc="upper left")
    f2.tight_layout(); f2.savefig(FIGURES / "mantsala_price.png", dpi=300); plt.close(f2)

print("ok", FIGURES / "mantsala_heat_sources.png", FIGURES / "mantsala_price.png")
