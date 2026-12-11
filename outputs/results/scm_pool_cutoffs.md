| Donor pool | Donors | Pre-RMSPE | ATT (€/MWh) | Post-RMSPE | p | Placebos kept | p (all placebos) | MDE cut, p≤0.10 | MDE cut, p≤0.05 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full pool | 120 | 0.49 | -0.93 | 1.94 | 0.76 | 109 | 0.79 | 6.23 | 11.59 |
| Exclude hr_share > 5% | 64 | 1.27 | +3.49 | 3.92 | 0.30 | 63 | 0.31 | 9.41 | 9.98 |
| Exclude hr_share > 10% | 75 | 0.49 | -1.00 | 1.95 | 0.69 | 66 | 0.71 | 4.66 | 5.40 |
| Exclude hr_share > 15% | 93 | 0.49 | -1.00 | 1.95 | 0.73 | 84 | 0.74 | 5.46 | 12.64 |
| Clean, own rows in every year 2016–2022 (no successors) | 64 | 1.28 | +4.51 | 4.96 | 0.19 | 63 | 0.20 | 9.46 | 10.93 |
| Clean, zero-hr successors only | 67 | 1.00 | +3.73 | 4.08 | 0.33 | 63 | 0.34 | 9.69 | 10.26 |
| Clean, without Juankoski (034.01) | 74 | 0.85 | +2.93 | 3.39 | 0.42 | 68 | 0.44 | 8.91 | 9.46 |
| Clean, screen 2016–2022, at least one year covered | 77 | 0.49 | -1.00 | 1.95 | 0.67 | 68 | 0.69 | 4.66 | 5.40 |
| Full, screen 2016–2022, at least one year covered | 123 | 0.49 | -0.93 | 1.94 | 0.75 | 112 | 0.77 | 6.23 | 11.59 |
| Clean, screen 2019–2024 (previous main spec) | 73 | 0.49 | -1.00 | 1.95 | 0.66 | 64 | 0.69 | 4.66 | 5.18 |
| Full, screen 2019–2024 (previous main spec) | 122 | 0.49 | -0.93 | 1.94 | 0.76 | 111 | 0.78 | 6.23 | 11.59 |
| Clean, unscreened kept (pre-2026-12-02) | 81 | 0.22 | +1.19 | 2.57 | 0.63 | 59 | 0.68 | 6.80 | 8.05 |
| Full, unscreened kept (pre-2026-12-02) | 127 | 0.18 | +1.64 | 2.95 | 0.52 | 93 | 0.59 | 8.91 | 13.97 |

Predictors: all 11 semiannual prices Jul 2010 – Jul 2015, equal V, scpi_pkg simplex weights; post period Jan 2016 – Jan 2022. Every pool keeps only donors whose hr_share can be checked in every year 2016–2022 (own rows or, year by year, the network or company total reporting them after a merger; donor_screen.md), except the "at least one year covered" rows (also keep donors covered in only some years), the "screen 2019–2024" rows (previous rule: max hr_share 2019–2024) and the two "unscreened kept" rows. hr_share pools drop donors whose heat recovery share exceeds the cutoff in any year 2016–2022. p: share of in-space placebos with post-period RMSPE at least Mäntsälä's, (1 + #≥)/(1 + n), among placebos whose pre-RMSPE is at most 5× Mäntsälä's; p (all placebos) uses every placebo. MDE: smallest constant post-period price cut that makes Mäntsälä's post-RMSPE significant at the given level with the 5× filter (price rises and the all-placebo version are in scm_pool_mde.csv). Mäntsälä's pre-2016 energy fee was about 95.5 €/MWh.
