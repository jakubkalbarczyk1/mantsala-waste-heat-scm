"""Shared paths and constants. All scripts are run from the repo root: `python src/<script>.py`."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_PRICES = ROOT / "data" / "raw" / "prices"
RAW_PRODUCTION = ROOT / "data" / "raw" / "production"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "outputs" / "figures"
RESULTS = ROOT / "outputs" / "results"

for p in (PROCESSED, FIGURES, RESULTS):
    p.mkdir(parents=True, exist_ok=True)

FIM_PER_EUR = 5.94573          # fixed conversion rate, markka -> euro
TREATED = "114.01"             # Mäntsälä centre network (Mäntsälän Sähkö -> Nivos)
TREATMENT_PERIOD = 2016.0      # Jan 2016: first energy-fee cut; heat recovery 30% of supply in 2016
POST_END = 2022.0              # last period before the 2022 energy crisis
# SCM price predictors: every pre-treatment semiannual price, Jul 2010 - Jul 2015 (11 periods).
# Pre-RMSPE is scored over these same periods, so the fit targets what it is judged on.
PRE_LAGS = [2010.5 + 0.5 * i for i in range(11)]
