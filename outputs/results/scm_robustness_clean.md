| Check | Pool | Donors | Pre-RMSPE | ATT (€/MWh) | p | p (all placebos) |
|---|---|---:|---:|---:|---:|---:|
| Main spec | Clean (hr ≤ 10%) | 75 | 0.49 | -1.00 | 0.69 | 0.71 |
| Main spec | Full | 120 | 0.49 | -0.93 | 0.76 | 0.79 |
| Screen 2016–2022, at least one year covered | Clean (hr ≤ 10%) | 77 | 0.49 | -1.00 | 0.67 | 0.69 |
| Screen 2016–2022, at least one year covered | Full | 123 | 0.49 | -0.93 | 0.75 | 0.77 |
| Screen 2019–2024 (previous main spec) | Clean (hr ≤ 10%) | 73 | 0.49 | -1.00 | 0.66 | 0.69 |
| Screen 2019–2024 (previous main spec) | Full | 122 | 0.49 | -0.93 | 0.76 | 0.78 |
| In-time placebo 2014 | Clean (hr ≤ 10%) | 75 | 0.07 | +1.26 | 0.59 | 0.64 |
| In-time placebo 2014 | Full | 120 | 0.07 | +1.26 | 0.54 | 0.61 |
| Treatment 2017 | Clean (hr ≤ 10%) | 75 | 0.48 | -0.40 | 0.69 | 0.71 |
| Treatment 2017 | Full | 120 | 0.46 | +0.52 | 0.68 | 0.71 |
| Leave-one-out (6 drops) | Clean (hr ≤ 10%) | 74 | 0.51–3.15 | -1.10 to +3.64 | 0.67 / 0.31 | 0.69 / 0.31 |
| Leave-one-out (7 drops) | Full | 119 | 0.49–2.59 | -1.05 to +8.34 | 0.69 / 0.11 | 0.72 / 0.12 |
| Type I price | Clean (hr ≤ 10%) | 78 | 0.00 | +6.83 | 0.22 | 0.23 |
| Type I price | Full | 123 | 0.00 | +6.31 | 0.25 | 0.27 |
| Type II price | Clean (hr ≤ 10%) | 80 | 0.89 | -1.94 | 0.58 | 0.60 |
| Type II price | Full | 125 | 0.67 | +3.11 | 0.47 | 0.48 |
| Long series 2002–2022 | Clean (hr ≤ 10%) | 35 | 6.32 | +10.36 | 0.06 | 0.06 |
| Long series 2002–2022 | Full | 61 | 6.29 | +9.52 | 0.10 | 0.10 |
| Size-restricted (20–100 GWh) | Clean (hr ≤ 10%) | 24 | 11.59 | +12.35 | 0.04 | 0.04 |
| Size-restricted (20–100 GWh) | Full | 46 | 11.59 | +12.35 | 0.04 | 0.04 |
| Demeaned, gas-majority donors ⚠ too few donors | Clean (hr ≤ 10%) | 9 | 1.58 | -2.15 | 0.60 | 0.60 |
| Demeaned, gas-majority donors ⚠ too few donors | Full | 13 | 1.58 | -2.15 | 0.71 | 0.71 |
| Covariates as predictors (step 15) | Clean (hr ≤ 10%) | 62 | 1.98 | +5.30 | 0.23 | 0.24 |

Main spec: Type III price, all pre-period prices as predictors, equal V, treatment Jan 2016, post period Jan 2016 – Jan 2022. Every pool keeps only donors whose hr_share can be checked in every year 2016–2022 (own rows or, year by year, the network or company total reporting them after a merger; donor_screen.md). Clean pool: donors with hr_share > 10% in any year 2016–2022 dropped, applied to each check's own donors. Screen 2019–2024 (previous main spec): the main spec with the previous screen (max hr_share 2019–2024, own rows else the merged-into network), as reported before 2026-12-11. Screen 2016–2022, at least one year covered: the 2016–2022 screen keeping donors covered in only some of the 7 years (rule before the full-coverage decision). p: share of in-space placebos with post-period RMSPE at least Mäntsälä's, (1 + #≥)/(1 + n), among placebos with pre-RMSPE ≤ 5× Mäntsälä's; p (all placebos): every placebo. In-time placebo 2014: post period Jan 2014 – Jul 2015. Demeaned, gas-majority: donors with > 50% gas in their 2010–2015 fuel mix, every unit's 2010–2015 mean price subtracted before fitting. ⚠ too few donors: fewer than 20 donors, so the smallest attainable p is 1/(donors + 1) and the placebo p says little. Covariates as predictors: from step 15 (clean donors with complete kept covariates, equal V).

Leave-one-out: every donor with positive weight in the main fit dropped in turn; the ATT range is min to max, p is shown for the min-ATT / max-ATT drop. Clean (hr ≤ 10%): min when dropping 134, max when dropping 019.02; largest move 019.02 (+4.64). Full: min when dropping 134, max when dropping 034.01; largest move 034.01 (+9.26).
