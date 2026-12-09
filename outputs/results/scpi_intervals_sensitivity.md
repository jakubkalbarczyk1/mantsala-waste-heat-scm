| Misspecification allowed | Polynomial order | Out-of-sample bounds | Mean 95% gap interval | Mean width | Periods excluding 0 (below / above) |
|---|---:|---|---|---:|---:|
| True | 0 | gaussian | [-8.94, +1.06] | 10.01 | 5 of 13 (5 / 0) |
| True | 0 | ls | [-8.76, +1.11] | 9.86 | 5 of 13 (5 / 0) |
| True | 0 | qreg | [-8.76, +1.11] | 9.86 | 5 of 13 (5 / 0) |
| True | 1 | gaussian | [-8.94, +1.06] | 10.01 | 5 of 13 (5 / 0) |
| True | 1 | ls | [-8.76, +1.11] | 9.86 | 5 of 13 (5 / 0) |
| True | 1 | qreg | [-8.76, +1.11] | 9.86 | 5 of 13 (5 / 0) |
| False | 0 | gaussian | [-9.17, +1.11] | 10.28 | 5 of 13 (5 / 0) |
| False | 0 | ls | [-8.98, +1.15] | 10.13 | 5 of 13 (5 / 0) |
| False | 0 | qreg | [-8.98, +1.15] | 10.13 | 5 of 13 (5 / 0) |
| False | 1 | gaussian | [-9.17, +1.11] | 10.28 | 5 of 13 (5 / 0) |
| False | 1 | ls | [-8.98, +1.15] | 10.13 | 5 of 13 (5 / 0) |
| False | 1 | qreg | [-8.98, +1.15] | 10.13 | 5 of 13 (5 / 0) |

Clean pool (73 screened donors), main spec, 95% in-sample + 95% out-of-sample, 200 simulations, fixed seed. Main table setting: misspecification allowed, order 1 requested, Gaussian. Gap = Mäntsälä − synthetic. With 11 pre-periods scpi_pkg resets u_order and e_order to 0 (it needs more than 10 + #parameters observations to estimate higher-order moments), so the order-0 and order-1 rows coincide, and with e_order = 0 the location-scale and quantile-regression bounds coincide too.
