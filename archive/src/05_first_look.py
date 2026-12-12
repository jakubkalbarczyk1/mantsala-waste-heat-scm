"""Step 5: Descriptive first look — Mäntsälä vs. donor median, plus heat recovery share.

Input:  data/processed/series_short.csv, data/processed/production_panel.csv
Output: outputs/archive/results/first_look_type3.csv, outputs/archive/figures/mantsala_first_look.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from config import PROCESSED, ARCHIVE_FIGURES as FIGURES, ARCHIVE_RESULTS as RESULTS, TREATED, TREATMENT_PERIOD, POST_END

SITRA_2018 = 54.0   # Sitra case study: 20 GWh = 54% of Mäntsälä's heat need in 2018 (not in ET data)


def main():
    S = pd.read_csv(PROCESSED / "series_short.csv", index_col=0)
    S.columns = S.columns.astype(str)
    m, donors = S[TREATED], S.drop(columns=TREATED)
    f = pd.DataFrame({"mantsala": m, "donor_median": donors.median(axis=1),
                      "percentile": donors.lt(m, axis=0).mean(axis=1) * 100})
    f["ratio_to_median"] = f.mantsala / f.donor_median
    f.round(3).to_csv(RESULTS / "first_look_type3.csv")

    pl = pd.read_csv(PROCESSED / "production_panel.csv", dtype={"price_nid": str})
    dose = (pl[pl.price_nid == TREATED].set_index("year").hr_share * 100).sort_index()

    plt.rcParams.update({"font.size": 10})
    fig, (a, b) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True,
                               gridspec_kw={"height_ratios": [2.3, 1]})
    a.plot(f.index, f.mantsala, color="#c0392b", lw=2.2, drawstyle="steps-post",
           label="Mäntsälä (Nivos, centre network)")
    a.plot(f.index, f.donor_median, color="#555", lw=1.6, ls="--", drawstyle="steps-post",
           label=f"Median of {donors.shape[1]} other networks")
    for ax in (a, b):
        ax.axvline(TREATMENT_PERIOD, color="#2c7fb8", lw=1.2)
        ax.axvspan(POST_END, f.index.max() + 0.4, color="#eee", zorder=0)
        ax.spines[["top", "right"]].set_visible(False)
    a.text(TREATMENT_PERIOD + 0.1, 121, "Jan 2016: first\nprice cut", color="#2c7fb8",
           fontsize=8.5, va="top")
    a.text(POST_END + 0.15, 60, "Energy crisis\n(excluded from main window)", fontsize=8, color="#777")
    a.set_ylabel("€/MWh incl. taxes")
    a.set_ylim(55, 125)
    a.set_title("District heating price, 80-apartment building (type III), Jul 2010 – Jul 2026",
                loc="left", fontsize=11)
    a.legend(frameon=False, loc="upper left", fontsize=9)
    b.bar(dose.index + 0.5, dose.values, width=0.7, color="#e67e22")
    b.bar([2018.5], [SITRA_2018], width=0.7, color="none", edgecolor="#e67e22", hatch="///")
    b.text(2018.5, SITRA_2018 + 3, "Sitra", ha="center", fontsize=7.5, color="#e67e22")
    b.set_ylabel("Waste heat,\n% of supply")
    b.set_ylim(0, 75)
    b.set_xlim(f.index.min() - 0.2, f.index.max() + 0.4)
    fig.text(0.01, 0.005, "Sources: Finnish Energy price statistics (energy + fixed fee) and annual "
             "district heating statistics; 2018 share from Sitra. Descriptive only.",
             fontsize=7, color="#666")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(FIGURES / "mantsala_first_look.png", dpi=180)
    print("-> outputs/archive/results/first_look_type3.csv, outputs/archive/figures/mantsala_first_look.png")


if __name__ == "__main__":
    main()
