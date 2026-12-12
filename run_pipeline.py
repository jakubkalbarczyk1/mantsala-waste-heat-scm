"""Run the paper pipeline, raw files -> every paper exhibit, in order: python run_pipeline.py
All synthetic control fits use scpi_pkg (Cattaneo, Feng, Palomba & Titiunik) through src/scm_scpi.py.
Steps that feed no paper exhibit (05, 06, 08-13b, 17, 19's covariate screen, 24, 25) and the dropped
prediction intervals (20) are in archive/src/ and are not run; they reproduce at git tag history-2026-12.
The covariate definitions steps 15 and 18 need are in src/covariates.py (a module, not a step)."""
import subprocess, sys
from pathlib import Path

STEPS = [
    ["01_parse_prices.py"], ["02_clean_prices.py"], ["03_parse_production.py"],
    ["04_build_series.py"], ["07_checks.py"],
    ["14_fig_clean_all11.py"],        # main fit, Figs 3-4
    ["15_scm_balance_table.py"],      # Tables 1-2, covariates-as-predictors row of Table 8
    ["16_scm_pool_cutoffs_mde.py"],   # Appendix B, Tables 3 and 5, MDE
    ["18_scm_robustness_clean.py"],   # Tables 6-8, Appendix D; reads step 15's covariates-as-predictors row
    ["21_fig_clean_placebos.py"],     # Fig 5
    ["22_scm_energy_fee.py"],         # energy-fee row of Table 8
    ["23_replication_check.py"],      # Appendix E
    ["26_fig_mantsala_split.py"],     # Figs 1-2
    ["27_in_text_numbers.py"],        # numbers cited in the text (Sections 3.2, 3.3, 8.2)
]
src = Path(__file__).parent / "src"
for s in STEPS:
    print(f"\n=== {' '.join(s)} ===", flush=True)
    r = subprocess.run([sys.executable, *s], cwd=src)
    if r.returncode != 0:
        sys.exit(f"Step {' '.join(s)} failed.")
print("\nPipeline finished.")
