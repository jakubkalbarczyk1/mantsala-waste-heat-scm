"""Step 24: two-panel figure of the treatment in Mäntsälä (kept as an output; the paper uses step 26's
split versions, mantsala_heat_sources.png and mantsala_price.png).

Top: heat-recovery share and natural-gas share of Mäntsälä's fuel input, 2010-2024 (annual statistics).
Bottom: Mäntsälä's Type III energy fee and total price, Jul 2010 - Jul 2024 (semiannual), with the fee
changes and the estimation window (post period Jan 2016 - Jan 2022) marked.
2010-2016 production values are company rows (Mäntsälän Sähkö / Nivos Energia) and include the small Saari
network (114.02), as in docs/DATA_NOTES.md.

Input:  data/processed/production_panel.csv, prices_long.csv
Output: outputs/archive/figures/mantsala_context.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, TREATED, TREATMENT_PERIOD, POST_END

prod = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"nid": str, "price_nid": str})
m = prod[prod.price_nid == TREATED].set_index("year").sort_index()
assert m.index.is_unique and m.index.min() == 2010 and m.index.max() == 2024

pr = pd.read_csv(PROCESSED / "prices_long.csv", dtype={"nid": str}, low_memory=False)
p = pr[(pr.nid == TREATED) & (pr.btype == "III") & pr.period.between(2010.5, 2024.5)]
p = p[(p.period != 2010.5) | (p.method == "new")].set_index("period").sort_index()  # Jul 2010 published twice
assert p.index.is_unique

fig, (a, b) = plt.subplots(2, 1, figsize=(9, 6.6), sharex=True, gridspec_kw=dict(height_ratios=[1, 1]))
yrs = m.index + 0.5  # annual values plotted mid-year
a.plot(yrs, m.hr_share * 100, color="#d62728", lw=2.2, marker="o", ms=4, label="Heat recovery (data center waste heat)")
a.plot(yrs, m.sh_gas * 100, color="#555", lw=2, marker="s", ms=3.5, label="Natural gas")
a.set_ylabel("% of fuel input / supply")
a.set_ylim(0, 100)
a.set_title("Mäntsälä district heating: heat sources", fontsize=11, loc="left")
a.legend(fontsize=9, frameon=False, loc="center left")

b.step(p.index, p.price, where="post", color="#111", lw=2, label="Total price (energy + fixed fee)")
b.step(p.index, p.energy, where="post", color="#1f77b4", lw=1.6, ls="--", label="Energy fee")
for t, txt, off in [(2016.0, "Jan 2016\n95.53 → 89.33", (0, -34)), (2017.5, "Jul 2017\n→ 88.00", (0, -34)),
                    (2022.5, "Jul 2022\n→ 96.68", (34, -40))]:
    b.annotate(txt, (t, p.energy.loc[t]), xytext=off, textcoords="offset points", fontsize=7.5,
               color="#1f77b4", ha="center", arrowprops=dict(arrowstyle="-", color="#1f77b4", lw=0.7))
b.set_ylabel("€/MWh incl. VAT (Type III)")
b.set_ylim(60, 120)
b.set_title("Mäntsälä Type III price (80-apartment block, 600 MWh/yr)", fontsize=11, loc="left")
b.legend(fontsize=9, frameon=False, loc="upper left")

for ax in (a, b):
    ax.axvspan(TREATMENT_PERIOD, POST_END + 0.5, color="#d62728", alpha=0.06, lw=0)
    ax.axvline(TREATMENT_PERIOD, color="#666", ls=":", lw=1)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
a.text(TREATMENT_PERIOD + 0.1, 96, "post period (Jan 2016 – Jan 2022)", fontsize=8, color="#a33", va="top")
b.set_xlim(2010.5, 2025)
b.set_xticks(range(2011, 2025, 1))
b.tick_params(axis="x", labelsize=8)
fig.text(0.01, 0.005, "Sources: Finnish Energy annual district heating statistics (shares) and price statistics. "
         "2010–2016 shares are company totals incl. the small Saari network.", fontsize=7.5, color="#555")
fig.tight_layout(rect=(0, 0.025, 1, 1))
fig.savefig(FIGURES / "mantsala_context.png", dpi=170)
print("ok", FIGURES / "mantsala_context.png")
