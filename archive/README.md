# Archived scripts (project history, not part of the paper pipeline)

`run_pipeline.py` does not run anything in this folder. These scripts are kept as a record of how the
specification was reached. They expect the repository layout and config of git tag **`history-2026-12`**
(commit 241574d), where they still run as part of the pipeline; at that tag `python run_pipeline.py`
regenerates their outputs under `outputs/archive/` (with a README listing every file). To reproduce them:

```bash
git checkout history-2026-12
python run_pipeline.py
```

Run from the current tree they will fail (they import config paths and each other's outputs that no longer
exist). No paper exhibit (Figs. 1–5, Tables 1–8, Appendices A–E) depends on them; the paper text was checked for every
Appendix D item (long series, size-restricted pool, demeaned gas-majority donors, all-placebo p-values), all of
which come from steps 16 and 18.

| Script | What it was |
|---|---|
| `src/05_first_look.py` | First descriptive look at Mäntsälä's price vs network averages |
| `src/06_scm_explore.py` | Early synthetic control with a hand-written SciPy solver and outcome transformations (its solver now lives in `src/scm_helpers.py` for the replication check) |
| `src/08_scm_scpi.py` | First scpi_pkg fit on the unscreened 127-donor pool, January lags (9 Nov 2026) |
| `src/09_scm_robustness.py` | Alternative treatment years and leave-one-out on that pool |
| `src/10_scm_robustness2.py` | Long series, Type I / II and size-restricted pools on that pool |
| `src/11_scm_clean_donors.py` | First clean pools (hr_share > 10%, growth > 10 pp) without the donor screen (81 donors) |
| `src/12_scm_covariates.py` | Covariate specifications and covariate-weight sweep on the 81-donor pool |
| `src/12b_scm_single_covariates.py` | Each covariate alone at 5% / 20% of V |
| `src/13_scm_spec_search.py` | Search over lag sets x covariates, scored on pre-RMSPE |
| `src/13b_scm_lagset_placebos.py` | Placebo p-values for the lag-set specifications |
| `src/17_scm_cutoff_jump.py` | Why the estimate moves between the 10% and 15% cutoffs (add-one decomposition of the 18 extra donors); explanatory, feeds no exhibit |
| `src/19_covariate_screen.py` | Covariate screen for the balance table (coverage and fit cost of each candidate covariate; docs/COVARIATES.md). Its covariate definitions, which steps 15 and 18 need, are now `src/covariates.py` |
| `src/20_scpi_intervals.py` | scpi prediction intervals, dropped from the paper on 2026-12-12 (last results in `DATA_NOTES.md`). Already outside the pipeline at the tag: run it by hand there (`cd src && python ../archive/20_scpi_intervals.py`) after the pipeline |
| `src/24_fig_mantsala_context.py` | Two-panel version of paper Figures 1–2 |
| `src/25_descriptives_table.py` | Descriptive statistics, Mäntsälä vs the 75 clean donors (planned Table 1; the paper's Table 1 became the donor weights) |
