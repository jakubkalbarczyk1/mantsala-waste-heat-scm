"""Run the full pipeline, raw files -> all results, in order: python run_pipeline.py
Steps 08-19 run thousands of SCM fits, all with scpi_pkg (Cattaneo, Feng, Palomba & Titiunik) through
src/scm_scpi.py. Step 20 (scpi prediction intervals) was dropped on 2026-12-12 and moved to archive/."""
import subprocess, sys
from pathlib import Path

STEPS = [
    ["01_parse_prices.py"], ["02_clean_prices.py"], ["03_parse_production.py"],
    ["04_build_series.py"], ["05_first_look.py"], ["06_scm_explore.py"], ["07_checks.py"],
    ["08_scm_scpi.py"], ["09_scm_robustness.py"], ["10_scm_robustness2.py"],
    ["11_scm_clean_donors.py"],
    ["12_scm_covariates.py"], ["12_scm_covariates.py", "--sweep"],
    ["12b_scm_single_covariates.py", "chp"],
    ["12b_scm_single_covariates.py", "customers", "density_mwh_m"],
    ["12b_scm_single_covariates.py", "log_supply", "network_km"],
    ["12b_scm_single_covariates.py", "network_age", "purch_share"],
    ["12b_scm_single_covariates.py", "purch_share", "sh_gas", "density_mwh_m", "--lags", "jan5"],
    ["13_scm_spec_search.py", "grid", "all11"],
    ["13_scm_spec_search.py", "grid", "jan5", "premean"],
    ["13_scm_spec_search.py", "grid", "jul6", "premean+3"],
    ["13_scm_spec_search.py", "refine", "0", "4", "80"],
    ["13_scm_spec_search.py", "refine", "4", "8", "80"],
    ["13b_scm_lagset_placebos.py", "all11_81", "jan5_81"],
    ["13b_scm_lagset_placebos.py", "jul6_81", "all11_65km"],
    ["14_fig_clean_all11.py"],
    ["15_scm_balance_table.py"],
    ["16_scm_pool_cutoffs_mde.py"],
    ["17_scm_cutoff_jump.py"],
    ["18_scm_robustness_clean.py"],   # reads step 15's covariates-as-predictors row
    ["19_covariate_screen.py"],
    ["21_fig_clean_placebos.py"],     # main-spec placebo / test-statistic / gap figures
    ["22_scm_energy_fee.py"],         # energy-fee-only outcome
    ["23_replication_check.py"],      # scpi_pkg vs step 06's scipy solver
    ["24_fig_mantsala_context.py"],   # two-panel Mäntsälä context figure (not in paper)
    ["25_descriptives_table.py"],     # paper Table 1
    ["26_fig_mantsala_split.py"],     # paper Figs 1-2: heat sources, price
]
src = Path(__file__).parent / "src"
for s in STEPS:
    print(f"\n=== {' '.join(s)} ===", flush=True)
    r = subprocess.run([sys.executable, *s], cwd=src)
    if r.returncode != 0:
        sys.exit(f"Step {' '.join(s)} failed.")
print("\nPipeline finished.")
