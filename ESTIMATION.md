# Back-of-the-envelope estimate (#estimation)

Written 2026-11-08, before the solver-corrected results are in. Question: what is the largest
cut in Mäntsälä's Type III price that the recovered heat could plausibly have paid for, and could
the SCM detect it?

## Inputs

| Input | Value | Source |
|---|---|---|
| Recovered-heat share of supply | 29.6% (2016); 49.4% average over 2016–2021 | Production panel (`hr_share`, 114.01) |
| Gas price in heat production, incl. excise duties | €42.74/MWh fuel (Dec 2016), +11.5% on a year earlier, so about €38.3 in Dec 2015 | Statistics Finland, Energy prices, appendix table 2, Q4 2016 |
| Gas boiler efficiency | 0.90 | Assumption |
| Cost of heat from gas (fuel only) | €42.6–47.5/MWh heat; €45 used | 38.3/0.9 to 42.74/0.9 |
| Heat-pump COP | 3.2 (3.13–3.30 in 2016–2021) | Production panel: `hr` ÷ `hp_elec` for 114.01 |
| Electricity price for the heat pumps, excl. VAT | €65.9/MWh (2016 average); €67.3/MWh (2016–2021 average); €90/MWh as a high-cost scenario | Eurostat `nrg_pc_205`, Finland, non-household band ID (2,000–19,999 MWh/yr), excluding VAT and other recoverable taxes, semiannual 2016-S1 to 2021-S2 (updated 2026-12-12; was an assumed €60–90) |
| Distribution losses | 12.3% of supply (2010–2015 average) | Production panel; price is per MWh delivered, so savings are scaled by 1/(1 − 0.123) = 1.14 |

## Calculation

Saving per MWh sold = recovered-heat share × (cost of gas heat − cost of recovered heat) × 1.14.

The cost of recovered heat counts only the heat pumps' electricity: €65.9 ÷ 3.2 = €20.6/MWh in 2016,
€67.3 ÷ 3.2 = €21.0/MWh over 2016–2021, and €90 ÷ 3.2 = €28.1/MWh in the high-cost scenario. Each
column uses the electricity price of its own period. Distribution-loss factor 1/(1 − 0.123) = 1.140;
cost gaps are not rounded before multiplying (the earlier table rounded them, which put the €90 row's
average-share value at 9.6 instead of 9.5).
That leaves out what the utility pays Yandex for the heat and the cost of the heat-pump plant, so
it overstates the saving. The "free heat" row is a hard ceiling.

| Scenario | Cost gap, 2016 / 2016–2021 (€/MWh recovered heat) | 2016 (share 29.6%) | 2016–2021 average (49.4%) |
|---|---:|---:|---:|
| High-cost electricity, €90/MWh | 16.9 / 16.9 | 5.7 | 9.5 |
| Observed electricity price, Eurostat (€65.9 / €67.3/MWh) | 24.4 / 24.0 | 8.2 | 13.5 |
| Ceiling: recovered heat free | 45.0 / 45.0 | 15.2 | 25.3 |

All figures in €/MWh of Type III price, assuming full pass-through. With the heat purchase price
and capital costs, the realistic saving sits below the first two rows, and pass-through by a local
monopoly is expected to be less than full (see the pass-through discussion in the literature review).

**Upper bound on a plausible cut: about 6–8 €/MWh in 2016 (5.7–8.2), rising to about 10–14 €/MWh
(9.5–13.5) once the recovered share reached 50–60%.** Pre-2016, Mäntsälä's price was about 103 €/MWh,
so this is about 6–13%.

## Comparison

- **What Mäntsälä actually did:** cut the energy fee from 95.53 to 89.33 €/MWh in Jan 2016 and to
  88.00 in Jul 2017, a total of 7.53 €/MWh (7.9%), then held it flat to Jan 2022 while the
  recovered share rose to 55–60%. The first cut is about the full 2016 saving in the bound above;
  later savings were not passed on in the posted price.
- **Public claims:** Yandex said heating costs would fall by about 5%; Sitra's case description
  reports an 11% price reduction.
- **What comparable networks did:** the synthetic's price also fell at the same time, from 102.7
  (Jul 2015) to 99.8 (Jan 2016) and 96.0 (Jan 2018) (main spec, 75 screened clean donors; numbers
  rechecked 2026-12-12). Mäntsälä's nominal cut is therefore largely
  matched by its comparison group, which is why the SCM gap is near zero.
- **What the SCM can detect:** pre-RMSPE is 0.49 €/MWh, and the minimum detectable cut at p ≤ 0.10
  is 4.66 €/MWh for the main clean pool (75 screened donors, scpi_pkg weights, post-RMSPE placebo
  test with the 5× pre-fit filter; 5.40 at p ≤ 0.05). Earlier pools: 6.8 (81 donors, unscreened
  donors kept), 8.9 (pysyncon). Full screened pool (120 donors): 6.23 / 11.59.
- **Energy fee alone** (step 22): the energy-fee-only SCM gives +1.93 €/MWh (clean, 77 donors, p 0.44) and
  +5.54 (full, 122 donors, p 0.17): the fee did not fall relative to the synthetic either.

## What this means

The plausible effect is about the size of the detection threshold or larger. The study can rule
out cuts larger than about 5 €/MWh (4.66 at p ≤ 0.10, 5.40 at p ≤ 0.05), which is below the whole
range of what the recovered heat could have paid for with full pass-through in 2016 (5.7–8.2). It
cannot rule out a cut below about 5 €/MWh; Mäntsälä's actual 7.5 €/MWh fee cut is above the
threshold (but the synthetic's own price fell at the same time, so the gap is near zero). The MDE
depends on the pool: 8.91 / 9.46 €/MWh (p ≤ 0.10 / 0.05) when Juankoski, the merged-network donor, is dropped
(step 16), so state the main-pool number with that range. So the null should be framed as "no evidence of a cut beyond what
the cost savings could have funded", not "no effect".

To check: whether any public source gives the heat purchase price paid to Yandex. (The electricity
price is now the observed Eurostat price, 2026-12-12.)

Sources: Eurostat, "Electricity prices for non-household consumers – bi-annual data (from 2007
onwards)", dataset `nrg_pc_205`, Finland, band ID, excluding VAT and other recoverable taxes and
levies, EUR/kWh; Statistics Finland, Energy prices Q4 2016, appendix table 2
(https://www.stat.fi/til/ehi/2016/04/ehi_2016_04_2017-03-08_tau_002_en.html); DCD, "Yandex data
center heats Finnish city" (https://datacenterdynamics.com/en/news/yandex-data-center-heats-finnish-city);
Sitra case "District heating from data centre waste heat, Mäntsälä"
(https://arkisto.sitra.fi/en/cases/district-heating-from-data-centre-waste-heat-mantsala/).
