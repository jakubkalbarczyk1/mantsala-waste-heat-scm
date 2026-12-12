# Replication package: Does Recycled Heat Make Heating Cheaper?

Code and results for

> Kalbarczyk, J. (2026). *Does Recycled Heat Make Heating Cheaper? A Synthetic Control Analysis
> of Data Center Waste Heat in Mäntsälä, Finland.* Capstone paper, Minerva University.

## What the paper finds

From 2016, Mäntsälä's district heating network took in waste heat from a data center, which supplied
30–62% of its heat. Compared with a synthetic control built from 75 Finnish networks without heat recovery,
Mäntsälä's price for an apartment block was on average only 1.00 €/MWh lower over 2016–2022, well within
the range seen in placebo networks (p = 0.69). The design could have detected a price cut of about
5 €/MWh, which is below the cut that full pass-through of the fuel savings would have produced.

## Quick start

```bash
python3.9 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# download the 19 raw files listed in data/raw/README.md into data/raw/prices and data/raw/production
(cd data/raw && shasum -a 256 -c SHA256SUMS)   # every line should say OK (Linux: sha256sum -c)
python run_pipeline.py
```

One command, `python run_pipeline.py`, rebuilds `data/processed/` and every file in `outputs/` from the
raw files. It runs the scripts in `src/` in order and stops at the first failure. Once the earlier steps
have run, a single step can be run from inside `src/` (for example `cd src && python 21_fig_clean_placebos.py`).
`outputs/` already holds the results as reported in the paper, so they can be checked without re-running.

## Computational requirements

- **Software:** Python 3.9 (tested with 3.9.6). [`requirements.txt`](requirements.txt) pins the exact
  version of every package in the environment that produced the results (`pip freeze`). All synthetic
  control fits use `scpi_pkg` 4.0.0 (Cattaneo, Feng, Palomba and Titiunik).
- **Hardware:** a laptop. Tested on macOS 26, Apple M2, 8 GB RAM. Disk: under 50 MB including the data.
- **Runtime:** about 5 minutes (5 min 7 s on the test machine from a fresh clone in a new environment,
  2026-12-12). Steps 14–23 run thousands of synthetic control fits and take most of the time.
- **Determinism:** results do not depend on random numbers. Repeated runs from the raw files have reproduced
  every file in `outputs/` byte for byte. The last test (2026-12-12, commit f71c82c): a fresh clone, a new Python 3.9.6 environment from
  `requirements.txt`, the 19 raw files (checksums OK) and `python run_pipeline.py` reproduced all 28 files in
  `outputs/` byte for byte.

## Data sources

| Citation in paper | Data | Used for | Included here |
|---|---|---|---|
| Finnish Energy (2026a) | District heating price statistics, by network and building type, Jan 1999 – Jul 2026 (4 Excel files) | Outcome: Type III price (energy fee + fixed fee) and Types I / II | No: download (below) |
| Finnish Energy (2026b) | Annual district heating statistics ("Vuositaulukot"), 2010–2024 (15 Excel files; 2011–2013 from the Internet Archive) | Heat-recovery shares for donor screening, fuel mix, covariates | No: download (below) |
| Statistics Finland (2017) | Energy prices, 4th quarter 2016, appendix table 2 (gas price in heat production) | Table 4 only (hand calculation) | Values quoted in `ESTIMATION.md` |
| Statistics Finland (2020) | Energy prices, 1st quarter 2020, appendix table 1 (excise tax on natural gas) | In-text numbers, Section 3.2 only | Values quoted in the paper; not read by any script |
| Eurostat (2026) | Electricity prices for non-household consumers, bi-annual (`nrg_pc_205`), Finland, band ID | Table 4 only (hand calculation) | Values quoted in `DATA_NOTES.md` |

Full references:

- Finnish Energy [Energiateollisuus ry]. (2026a). *Kaukolämmön hinta* [District heating prices], price
  tables 1999–2015, 2016–2019, 2020–2024 (updated 20 April 2026) and 01/2025–07/2026.
  <https://energia.fi/tilastot/kaukolampotilastot/kaukolammon-hinta/>. Accessed 23 September 2026.
- Finnish Energy [Energiateollisuus ry]. (2026b). *District heating statistics: annual tables
  (Vuositaulukot) 2010–2024.* <https://energia.fi/en/statistics/district-heating-statistics/>.
  Accessed 23 September and 29 October 2026. The 2011–2013 files are no longer on energia.fi and were
  retrieved from the Internet Archive copy of the publisher's former site (snapshots of 24–25 August 2016,
  `web.archive.org/web/2016082*/energia.fi/sites/default/files/dokumentit/tilastot-ja-julkaisut/vuositaulukot1{1,2,3}_eng.xls`),
  accessed 29 October 2026.
- Statistics Finland. (2017). *Energy prices 2016, 4th quarter*, appendix table 2.
  <https://www.stat.fi/til/ehi/2016/04/ehi_2016_04_2017-03-08_tau_002_en.html>. Accessed 12 December 2026.
- Statistics Finland. (2020). *Energy prices 2020, 1st quarter*, appendix table 1. Archived copy (Internet Archive,
  snapshot of 20 August 2022): <https://web.archive.org/web/20220820022002/https://stat.fi/til/ehi/2020/01/ehi_2020_01_2020-06-11_tau_001_en.html>.
  Accessed 12 December 2026.
- Eurostat. (2026). *Electricity prices for non-household consumers – bi-annual data (from 2007 onwards)*
  (`nrg_pc_205`). <https://doi.org/10.2908/NRG_PC_205>. Accessed 12 December 2026.

**Raw files are not included.** Finnish Energy holds the copyright (© Energiateollisuus ry) and publishes
no license that allows redistribution, so the 19 files are not in this package. They are free to download:
[`data/raw/README.md`](data/raw/README.md) gives every file name, its source page and its SHA-256 checksum
(`data/raw/SHA256SUMS`). If Finnish Energy re-issues a file with corrections, the checksum will fail and
results may differ slightly. The Statistics Finland (2017) and Eurostat figures enter only the back-of-the-envelope estimate in Table 4,
and Statistics Finland (2020) only the gas excise tax quoted in Section 3.2. They are quoted, with their sources,
in `ESTIMATION.md`, `DATA_NOTES.md` and the paper; no script reads them.

## Paper exhibits

| Exhibit | Content | Output file(s) | Script |
|---|---|---|---|
| Fig. 1 | Heat recovery and natural gas in Mäntsälä, 2010–2024 | `outputs/figures/mantsala_heat_sources.png` | `src/26_fig_mantsala_split.py` |
| Fig. 2 | Mäntsälä Type III price and energy fee, 2010–2024 | `outputs/figures/mantsala_price.png` | `src/26_fig_mantsala_split.py` |
| Fig. 3 | Mäntsälä and synthetic Mäntsälä | `outputs/figures/scm_clean_paths.png` | `src/14_fig_clean_all11.py` |
| Fig. 4 | Gap with 66 filtered placebo gaps | `outputs/figures/scm_clean_gaps.png` | `src/14_fig_clean_all11.py` |
| Fig. 5 | Post-treatment RMSPE across the 66 filtered placebos | `outputs/figures/scm_clean_hr10_ratios.png` | `src/21_fig_clean_placebos.py` |
| Table 1 | Donor weights, main specification | Clean: `outputs/results/scm_balance_weights.csv`; both pools: `scm_pool_cutoffs_weights.csv` (rows "Exclude hr_share > 10%" and "Full pool") | `src/15_scm_balance_table.py`, `src/16_scm_pool_cutoffs_mde.py` |
| Table 2 | Covariate balance, 2010–2015 averages | `outputs/results/scm_balance_table.md` (proxy values: `scm_balance_proxies.csv`) | `src/15_scm_balance_table.py` |
| Table 3 | Main results, both pools (incl. MDE) | `outputs/results/scm_pool_cutoffs.md` (rows "Exclude hr_share > 10%" and "Full pool") | `src/16_scm_pool_cutoffs_mde.py` |
| Table 4 | Price cut implied by full pass-through of fuel savings | `ESTIMATION.md` (hand calculation, inputs and formulas) | none |
| Table 5 | Robustness to the donor pool | `outputs/results/scm_pool_cutoffs.md` | `src/16_scm_pool_cutoffs_mde.py` |
| Table 6 | Robustness to the treatment date | `outputs/results/scm_robustness_clean.md` (main spec, in-time placebo 2014, treatment 2017) | `src/18_scm_robustness_clean.py` |
| Table 7 | Leave-one-out estimates | `outputs/results/scm_robustness_clean_loo.csv` | `src/18_scm_robustness_clean.py` |
| Table 8 | Robustness to the outcome and predictors | `outputs/results/scm_robustness_clean.md` (Type I, Type II, covariates); `scm_energy_fee.md` (energy fee) | `src/18_scm_robustness_clean.py`, `src/22_scm_energy_fee.py` (covariate fit from `src/15_scm_balance_table.py`) |
| Appendix A | Parsing of both sources and panel checks | `data/processed/*` (rebuilt, not shipped); checks printed by step 07 | `src/01`–`04`, `src/07_checks.py`; `DATA_NOTES.md` |
| Appendix B | Donor screening, 2016–2022 | `outputs/results/donor_screen.md` (21 donors without own rows in every year), `donor_screen.csv` (all 127) | `src/donor_screen.py`, `src/16_scm_pool_cutoffs_mde.py` |
| Appendix C | Donor weights for every specification | `scm_pool_cutoffs_weights.csv` (Tables 1, 3, 5), `scm_robustness_clean_weights.csv` (Tables 6–8, every leave-one-out drop, Appendix D checks), `scm_energy_fee_weights.csv`, `scm_balance_weights.csv` | steps 15, 16, 18, 22 |
| Appendix D | Long series, size-restricted pool, demeaned gas-majority donors; p over all placebos; MDE for cuts and increases at p ≤ 0.10 / 0.05 | `scm_robustness_clean.md`, `scm_pool_cutoffs.md`, `scm_pool_mde.csv`, `scm_energy_fee.csv` | `src/16`, `src/18`, `src/22` |
| Appendix E | Implementation check: `scpi_pkg` against an independent SciPy solver | `outputs/results/replication_check.md` | `src/23_replication_check.py` |

Also in `outputs/results/`: `scm_balance_predictors.csv`, `scm_balance_summary.csv` (step 15 details behind
Tables 2 and 8).

### In-text numbers

Numbers the paper cites in the text, outside any figure or table. Step 27 writes them to
`outputs/results/in_text_numbers.md` / `.csv`.

| Paper section | Number | Value | Made by |
|---|---|---|---|
| 3.2 | Mäntsälä's mean Type III price, Jul 2010 – Jul 2015 | 98.2 €/MWh (also Table 2, 98.21) | `src/27_in_text_numbers.py` (and step 15) |
| 3.2 | Share of the 128 networks with a lower 2010–2015 mean price | 97.7% (125 of 128) | `src/27_in_text_numbers.py` |
| 3.2 | Mäntsälä's energy fee, 2013–2015 | 95.53 €/MWh | `src/27_in_text_numbers.py` (also Fig. 2) |
| 3.2, 8 | Natural gas, share of Mäntsälä's fuel input, 2015 | 89% | `src/27_in_text_numbers.py` (also Fig. 1) |
| 3.2 | Other networks running mainly on gas (> 50% of fuel input, 2010–2015 average) | 13 of 127 (19 without fuel data); 13 of 120 full, 9 of 75 clean | `src/27_in_text_numbers.py` (the 9 / 13 are the Appendix D donors of step 18) |
| 3.3 | Heat-recovery share of heat supply: 2015, 2016, 2017, peak | 6.8%, 29.6%, 46.5%, 61.7% in 2020 | `src/27_in_text_numbers.py` (also Fig. 1; step 07 checks 2015–2017) |
| Table 4 | Average heat-recovery share, 2016–2021 | 49.4% | `src/27_in_text_numbers.py` |
| 8.2 | Mäntsälä's Type III fixed fee, 2015 (around it) | 7.63 €/MWh (8.85) | `src/27_in_text_numbers.py` |
| 3.2 | Gas excise tax 2011 / 2015 / 2019 | 8.9 / 15.4 / 20.6 €/MWh | External: Statistics Finland (2020), see Data sources; not computed |

## Description of programs

### Paper pipeline (`python run_pipeline.py`)

| Step(s) | What it does | Writes to |
|---|---|---|
| `src/config.py`, `src/scm_scpi.py`, `src/donor_screen.py`, `src/scm_helpers.py`, `src/covariates.py` | Modules, not steps: paths and constants; the one wrapper every synthetic control fit goes through; the donor-screening rule; shared helpers (panel loader, lags-only fit, the independent SciPy solver; reads nothing on import); covariate definitions for Table 2 and the gas-majority donors (reads the processed panels on import) | — |
| 01–02 | Parse and clean the price tables (FIM → EUR, stable network IDs, outcome = energy fee + fixed fee) | `data/processed/prices_long*.csv` |
| 03 | Parse the annual statistics into a network × year panel (fuel mix, heat recovery, size, CHP, customers) | `data/processed/production_panel.csv` |
| 04 | Build the balanced outcome panels (nominal prices, not deflated) | `data/processed/series_*.csv` |
| 07 | Sanity checks on the processed data (Appendix A; 14 checks, the pipeline stops if one fails) | console |
| 14 | Main fit, Figs. 3–4 | `outputs/figures/` |
| 15 | Main-spec weights (Table 1), covariate balance (Table 2), covariates-as-predictors fit (Table 8) | `outputs/results/scm_balance_*` |
| 16 | Donor screen (Appendix B), donor-pool cutoffs (Tables 3, 5), MDE (Table 3, Appendix D), weights (Appendix C) | `outputs/results/donor_screen.*`, `scm_pool_*` |
| 18 | Timing, leave-one-out, outcomes and the Appendix D checks (Tables 6–8), weights (Appendix C) | `outputs/results/scm_robustness_clean*` |
| 21 | Fig. 5 | `outputs/figures/scm_clean_hr10_ratios.png` |
| 22 | Energy-fee-only outcome (Table 8), weights (Appendix C) | `outputs/results/scm_energy_fee*` |
| 23 | Implementation check (Appendix E) | `outputs/results/replication_check.*` |
| 26 | Figs. 1–2 | `outputs/figures/mantsala_*.png` |
| 27 | In-text numbers (Sections 3.2, 3.3, 8.2; Table 4 share) | `outputs/results/in_text_numbers.*` |

### Project history (optional, not run)

Steps that feed no paper exhibit are in `archive/src/` and reproduce at git tag `history-2026-12`
(`git checkout history-2026-12 && python run_pipeline.py`); [`archive/README.md`](archive/README.md) has details.

| Step | What it was |
|---|---|
| 05 | First descriptive look at Mäntsälä's price |
| 06 | Early synthetic control with a hand-written SciPy solver (now `scm_helpers.scm_weights`) |
| 08–10 | First scpi_pkg fits and robustness on the unscreened 127-donor pool, January lags (9 Nov 2026) |
| 11 | First clean pools without the donor screen (81 donors) |
| 12, 12b | Covariate specifications, covariate-weight sweep, single covariates on the 81-donor pool |
| 13, 13b | Search over lag sets × covariates and their placebo p-values |
| 17 | Why the estimate moves between the 10% and 15% cutoffs (explanatory) |
| 19 | Covariate screen behind the choice of balance covariates (its definitions are now `src/covariates.py`) |
| 20 | scpi prediction intervals, dropped from the paper (last results in `DATA_NOTES.md`) |
| 24 | Two-panel version of Figs. 1–2 |
| 25 | Descriptive statistics table (not in the paper) |

## Known data quirks

These are documented in detail in [`DATA_NOTES.md`](DATA_NOTES.md); none changes the main result.

- **Saari in Mäntsälä's 2010–2016 production rows.** Until 2016 the annual statistics report Mäntsälän
  Sähkö as one company total that includes the small, separate Saari network (114.02). Mäntsälä's
  2010–2016 heat-recovery and fuel shares (Fig. 1, Table 2) are therefore company totals; from 2017 the
  centre network (114.01) is reported on its own.
- **`hr_share` is broader than waste heat.** The statistics' "heat recovery and heat pumps" category also
  includes flue-gas condensers at biomass plants and other heat pumps. For donors it is an upper bound on
  external waste heat, so the 10% screen is conservative.
- **Lieksa label under 152.05.** Network 152.05 is Forssa ("Vapo Oy, Forssa" to 2019, then "Nevel Oy,
  Forssa"), but its July 2009 and January 2010 price rows carry the name "Vapo Oy, Lieksa" (Lieksa is
  152.03). Only the long-series check (from 2002) uses those periods. Forssa's weight is 0 in the clean pool
  and 0.011 in the full pool.
- **Identical Fortum series.** Fortum's Espoo, Kauniainen and Kirkkonummi networks (148.26, 148.27,
  148.28) have identical price series. As placebos, each is matched almost exactly by its twins, so their
  placebo ratios are uninformative; they are kept so that the placebo set is not chosen by hand.
- **Mäntsälä's 2015 fixed fee.** In both 2015 price tables Mäntsälä's Type III fixed fee is 7.63 €/MWh, the
  same value as the Saari network's, against 8.85 in July 2014 and January 2016. The January 2015 published
  total (111.79) is Saari's total, a source error; the outcome is recomputed as energy fee + fixed fee
  (103.16), and step 07 checks that the error is flagged. The fixed fee is kept as published.

## License and citation

Code: MIT. Results, figures and documentation: CC BY 4.0. See [`LICENSE`](LICENSE). The source data are
covered by neither: they belong to Finnish Energy, Statistics Finland and Eurostat under their own terms.
To cite this package, use [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" button reads it).

## References

- Abadie, A., Diamond, A., & Hainmueller, J. (2010). Synthetic control methods for comparative case studies.
  *Journal of the American Statistical Association*, 105(490), 493–505.
- Cattaneo, M. D., Feng, Y., Palomba, F., & Titiunik, R. (2025). scpi: Uncertainty quantification for synthetic
  control methods. `scpi_pkg` 4.0.0, <https://pypi.org/project/scpi-pkg/>.

This README follows the [Social Science Data Editors template](https://social-science-data-editors.github.io/template_README/).
