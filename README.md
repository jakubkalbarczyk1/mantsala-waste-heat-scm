# Replication package: Data center waste heat and district heating prices in Mäntsälä, Finland

Code and results for the paper

> Kalbarczyk, J. (2026). *Does Recycled Heat Make Heating Cheaper? A Synthetic Control Analysis
> of Data Center Waste Heat in Mäntsälä, Finland.* Capstone paper, Minerva University.

## Overview

The paper asks whether feeding a data center's waste heat into Mäntsälä's district heating network
(from 2015) lowered the price customers pay. It compares Mäntsälä with a synthetic control built
from Finnish networks that did not adopt heat recovery. The estimates come from `scpi_pkg`
(Cattaneo, Feng, Palomba & Titiunik). The outcome is the Type III price (an 80-apartment block,
600 MWh a year, VAT included), semiannually from July 2010 to January 2022.

`python run_pipeline.py` runs the whole analysis, from raw data to every figure and table, in
about **9 minutes** on a laptop. The `outputs/` folder holds the results as they appear in the
paper, so you can check them without re-running anything.

## Data availability

All data are public, but they are **not included here** because their publisher holds the
copyright and grants no license to redistribute them.

| Data | Publisher | Access | Included |
|---|---|---|---|
| District heating prices by network, 1999–2026 (4 Excel files) | Finnish Energy (Energiateollisuus ry) | Free download from energia.fi | No |
| Annual district heating statistics, 2010–2024 (15 Excel files) | Finnish Energy (Energiateollisuus ry) | Free download from energia.fi; 2011–2013 from the Internet Archive | No |

[`data/raw/README.md`](data/raw/README.md) lists every file with its source, download date and
SHA-256 checksum. [`DATA_NOTES.md`](DATA_NOTES.md) documents how the files are parsed and cleaned.

## Computational requirements

- **Python 3.9** (tested with 3.9.6 on macOS 26, Apple M2, 8 GB RAM).
- Packages: [`requirements.txt`](requirements.txt) pins the direct dependencies, and
  [`requirements-lock.txt`](requirements-lock.txt) records the exact environment the results were
  produced with.
- Runtime: about 9 minutes for the full pipeline (8 min 43 s on the test machine). Steps 08–19 run thousands of synthetic control fits
  and take most of the time.
- Disk: under 50 MB including the data.

The results are deterministic. A run from the raw files in a fresh environment (2026-12-10) reproduced every file in `outputs/` byte for byte. After the donor-screen update of 2026-12-11 (heat recovery checked in every year 2016–2022; see `DATA_NOTES.md`, "Donor screening"), a second run from the raw files (8 min 37 s, same package versions) again reproduced every file in `outputs/` byte for byte. After the prediction intervals (former step 20) were dropped on 2026-12-12, a third run from the raw files (6 min 1 s) did the same. The latest run (2026-12-12, after the balance-table proxy rule, the figure changes and the per-drop leave-one-out p-values) again reproduced every result byte for byte; the only file that can differ between runs is the `fit_seconds` timing column of `scm_covariates_summary.csv`. After the Mäntsälä context figure was split into Figures 1–2 (step 26), a run from the raw files (7 min 47 s) again reproduced every file byte for byte.

## Instructions

```bash
python3.9 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt          # or requirements.txt
# download the 19 files listed in data/raw/README.md into data/raw/prices and data/raw/production
(cd data/raw && shasum -a 256 -c SHA256SUMS)  # every line should say OK
python run_pipeline.py
```

`run_pipeline.py` runs the steps in `src/` in order and stops if any step fails. You can also run
a single step from inside `src/` once the steps before it have run (for example
`cd src && python 21_fig_clean_placebos.py`).

## Description of programs

| Steps | What they do | Writes |
|---|---|---|
| `src/config.py`, `src/scm_scpi.py`, `src/donor_screen.py` | Shared paths and constants; the single wrapper every synthetic control fit goes through; the donor-screening rule | — |
| 01–02 | Parse and clean the price tables (FIM→EUR, stable network IDs, outcome = energy fee + fixed fee) | `data/processed/prices_long*.csv` |
| 03 | Parse the annual statistics into a network × year panel (fuel mix, heat recovery, size, CHP, customers) | `data/processed/production_panel.csv` |
| 04 | Build the balanced outcome panels | `data/processed/series_*.csv` |
| 05–07 | First look, exploratory fit, sanity checks | `outputs/` |
| 08–13b | Main fits, robustness, covariates, specification search, placebo tests on lag sets | `outputs/results/` |
| 14–21 | Final specification: figures, balance table, donor-pool cut-offs and minimum detectable effect, robustness, covariate screen, placebo figures (there is no step 20) | `outputs/` |
| 22 | Energy-fee-only outcome | `outputs/results/scm_energy_fee.*` |
| 23 | Replication check: `scpi_pkg` against an independent `scipy` solver | `outputs/results/replication_check.*` |
| 24–26 | Two-panel Mäntsälä context figure, Table 1 (descriptive statistics), and paper Figures 1–2 (heat sources and price in Mäntsälä) | `outputs/figures/mantsala_context.png`, `outputs/results/descriptives_table.*`, `outputs/figures/mantsala_heat_sources.png`, `outputs/figures/mantsala_price.png` |

## List of figures and tables

Numbering follows the submitted paper.

| Paper | File | Made by |
|---|---|---|
| Figure 1 | `outputs/figures/mantsala_heat_sources.png` | `src/26_fig_mantsala_split.py` |
| Figure 2 | `outputs/figures/mantsala_price.png` | `src/26_fig_mantsala_split.py` |
| Figure 3 | `outputs/figures/scm_clean_paths.png` | `src/14_fig_clean_all11.py` |
| Figure 4 | `outputs/figures/scm_clean_gaps.png` | `src/14_fig_clean_all11.py` |
| Figure 5 | `outputs/figures/scm_clean_hr10_ratios.png` | `src/21_fig_clean_placebos.py` |
| (not in paper) | `outputs/figures/mantsala_context.png` (Figures 1–2 as two panels), `scm_clean_all11.png` (Figures 3–4 as two panels), `scm_clean_hr10_gaps.png`, `scm_clean_hr10_placebo.png` | `src/24_fig_mantsala_context.py`, `src/14_fig_clean_all11.py`, `src/21_fig_clean_placebos.py` |
| Table 1 | `outputs/results/descriptives_table.md` | `src/25_descriptives_table.py` |
| Table 2 | `outputs/results/scm_balance_table.md` | `src/15_scm_balance_table.py` |
| Table 3 | `outputs/results/scm_balance_weights.csv` | `src/15_scm_balance_table.py` |
| Table 4 | `outputs/results/scm_robustness_clean.md`, `outputs/results/scm_pool_cutoffs.md` | `src/18_scm_robustness_clean.py`, `src/16_scm_pool_cutoffs_mde.py` |
| Appendix | `outputs/results/donor_screen.md` | `src/donor_screen.py` |
| Appendix | `outputs/results/scm_balance_proxies.csv` (balance-table proxy rule) | `src/15_scm_balance_table.py` |
| Appendix | `outputs/results/scm_pool_mde.csv` | `src/16_scm_pool_cutoffs_mde.py` |
| Appendix | `outputs/results/scm_robustness_clean_loo.csv` (leave-one-out, every drop with placebo p) | `src/18_scm_robustness_clean.py` |
| Appendix | `outputs/results/replication_check.md` | `src/23_replication_check.py` |
| Appendix | `outputs/results/scm_energy_fee.md` | `src/22_scm_energy_fee.py` |

Other files in `outputs/` come from exploratory and robustness steps reported in the text or not
used in the paper.

## License and citation

Code: MIT. Results, figures and documentation: CC BY 4.0. See [`LICENSE`](LICENSE). The source data
are not covered by either license. To cite this package, use [`CITATION.cff`](CITATION.cff)
(GitHub's "Cite this repository" button reads it).

## References

- Abadie, A., Diamond, A., & Hainmueller, J. (2010). Synthetic control methods for comparative case
  studies. *Journal of the American Statistical Association*, 105(490), 493–505.
- Cattaneo, M. D., Feng, Y., Palomba, F., & Titiunik, R. `scpi_pkg` 4.0.0 (Python package).
  <https://pypi.org/project/scpi-pkg/>
- Finnish Energy (Energiateollisuus ry). District heating price statistics, 1999–2026. energia.fi.
- Finnish Energy (Energiateollisuus ry). Annual district heating statistics, 2010–2024. energia.fi.

This README follows the [Social Science Data Editors template](https://social-science-data-editors.github.io/template_README/).
