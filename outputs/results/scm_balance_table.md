| Covariate (2010–2015 average) | Unit | Mäntsälä | Synthetic Mäntsälä | Donor-pool average | Share of synthetic weight with data |
|---|---|---:|---:|---:|---:|
| Log heat supply | log GWh | 3.73 | 2.44 | 4.13 | 93% |
| CHP production | share of years | 0.00 | 0.07 | 0.17 | 100% |
| Heat density | MWh/m | 1.34 | 1.46 | 1.79 | 100% |
| Fixed-fee share of Type III price | share | 0.09 | 0.13 | 0.13 | 100% |
| Pre-period mean price | €/MWh | 98.21 | 98.18 | 74.30 | 100% |

Synthetic Mäntsälä of the main specification: 75 clean donors, all 11 semiannual prices Jul 2010 – Jul 2015, equal V, scpi_pkg weights (pre-RMSPE 0.49 €/MWh, ATT -1.00 €/MWh). Synthetic values use the main-spec weights renormalised over the donors that have the covariate; the last column is the share of synthetic weight those donors carry. Donor-pool average is unweighted. Donors with no 2010–2015 production row are missing; for donors whose 2010–2015 rows are multi-network company totals, level variables (log supply) are missing and ratio variables are kept (docs/COVARIATES.md). CHP is the share of 2010–2015 years with CHP production. Mäntsälä's production values are company rows and include the small Saari network (114.02). Proxies: Hammaslahti (152.13) is not in the 2010–2015 production statistics (Vapo did not report it until 2016), so its 2016–2018 values are used; Lumijoki (141.01) is inside an Oulun Seudun Sähkö company total until 2019, so its own 2020–2024 supply is used for log supply. Suomu (085.03) has no rows of its own and is reported in the Kemijärven Energia ja Vesi company total (085): ratio variables from 085, log supply missing (docs/DATA_NOTES.md).

Robustness, covariates as predictors: a separate synthetic on the 11 lags, the pre-period mean price and the 4 kept covariates, equal V, scpi_pkg weights, 62 clean donors with complete data: pre-RMSPE 1.98 €/MWh, ATT +5.30 €/MWh, post-RMSPE placebo p = 0.23 (61 placebos with pre-RMSPE ≤ 5× Mäntsälä's), 0.24 with all 62.
