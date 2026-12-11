| Pool | Donors | Pre-RMSPE scpi / scipy | ATT scpi / scipy | p scpi / scipy | Max weight diff | Max placebo post-RMSPE diff (all / imperfect pre-fit) | Placebos with perfect pre-fit |
|---|---:|---|---|---|---:|---:|---:|
| Clean, screened (main) | 75 | 0.4874 / 0.4874 | -1.000 / -1.000 | 0.687 / 0.701 | 0.0000 | 0.652 / 0.000 | 11 |
| Full, screened | 120 | 0.4864 / 0.4864 | -0.926 / -0.926 | 0.764 / 0.755 | 0.0000 | 2.004 / 0.000 | 25 |

scpi_pkg (cvxpy) vs step 06's scipy solver (lsq_linear, bvls) on the same problem: pre-period prices matched with w ≥ 0, Σw = 1, equal V. Placebo p on post-period RMSPE with the 5× filter, every placebo refitted with each solver. Placebos with a perfect pre-period fit have non-unique weights, so their post-period gaps can differ between solvers even when both fits are optimal.
