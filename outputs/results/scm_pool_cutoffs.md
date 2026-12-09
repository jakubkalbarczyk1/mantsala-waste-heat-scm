| Donor pool | Donors | Pre-RMSPE | ATT (€/MWh) | Post-RMSPE | p | Placebos kept | p (all placebos) | MDE cut, p≤0.10 | MDE cut, p≤0.05 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full pool | 122 | 0.49 | -0.93 | 1.94 | 0.76 | 111 | 0.78 | 6.23 | 11.59 |
| Exclude hr_share > 5% | 58 | 0.80 | +3.18 | 3.40 | 0.34 | 54 | 0.37 | 8.67 | 10.41 |
| Exclude hr_share > 10% | 73 | 0.49 | -1.00 | 1.95 | 0.66 | 64 | 0.69 | 4.66 | 5.18 |
| Exclude hr_share > 15% | 92 | 0.49 | -1.00 | 1.95 | 0.68 | 83 | 0.70 | 5.18 | 8.06 |
| Clean, own production data only | 66 | 1.00 | +3.73 | 4.08 | 0.27 | 62 | 0.28 | 8.73 | 10.26 |
| Clean, zero-hr successors only | 69 | 0.70 | +2.43 | 2.67 | 0.55 | 63 | 0.56 | 8.56 | 9.08 |
| Clean, without Juankoski (034.01) | 72 | 0.70 | +2.44 | 2.71 | 0.55 | 65 | 0.56 | 8.55 | 9.08 |
| Clean, unscreened kept (pre-2026-12-02) | 81 | 0.22 | +1.19 | 2.57 | 0.63 | 59 | 0.68 | 6.80 | 8.05 |
| Full, unscreened kept (pre-2026-12-02) | 127 | 0.18 | +1.64 | 2.95 | 0.52 | 93 | 0.59 | 8.91 | 13.97 |

Predictors: all 11 semiannual prices Jul 2010 – Jul 2015, equal V, scpi_pkg simplex weights; post period Jan 2016 – Jan 2022. Every pool keeps only donors whose hr_share 2019–2024 can be checked (own rows or the network reporting them after a merger; donor_screen.md), except the two "unscreened kept" rows. hr_share pools drop donors whose heat recovery share exceeds the cutoff in any year 2019–2024. p: share of in-space placebos with post-period RMSPE at least Mäntsälä's, (1 + #≥)/(1 + n), among placebos whose pre-RMSPE is at most 5× Mäntsälä's; p (all placebos) uses every placebo. MDE: smallest constant post-period price cut that makes Mäntsälä's post-RMSPE significant at the given level with the 5× filter (price rises and the all-placebo version are in scm_pool_mde.csv). Mäntsälä's pre-2016 energy fee was about 95.5 €/MWh.
