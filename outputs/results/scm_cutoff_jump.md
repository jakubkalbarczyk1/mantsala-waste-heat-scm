# Why the ATT moves between the 10% and 15% hr_share cutoffs

ATT: 81-donor pool +1.19, 99-donor pool +1.64 (jump +0.45 €/MWh), 127-donor full pool +1.64. Main pool unchanged (10% cutoff).

## The 18 donors in the 15% pool only

| nid | Name | hr 2015 | max hr 19–24 (year) | first >10% | bio 2015 | gas 2015 | w (99) | w (127) | Add-one ATT | Flag |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 099 | Kauhajoen Lämpöhuolto Oy, Kauhajoki | 13% | 11.6% (2024) | 2015 | 34% | 0% | 0.058 | 0.058 | +1.64 | likely flue-gas condenser |
| 004.01 | Lahti Energia Oy, Lahti | 0% | 12.3% (2023) | 2021 | 18% | 4% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 004.04 | Lahti Energia Oy, Asikkala | 0% | 11.6% (2021) | 2019 | 0% | 98% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 010 | Tampereen Energia Oy, Nokia, Pirkkala, Tampere, Ylöjärvi | 3% | 13.8% (2023) | 2017 | 31% | 45% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 011 | Imatran Lämpö Oy, Imatra | 0% | 14.8% (2023) | 2017 | 20% | 80% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 042.01 | Nurmeksen Lämpö Oy, Nurmes | 0% | 10.9% (2023) | 2016 | 95% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 084 | Kausalan Kaukolämpö Oy, Iitti | 13% | 12.5% (2021) | 2011 | 75% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 086.01 | Kurikan Energia Oy, Kurikka | 4% | 10.8% (2024) | 2022 | 38% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 103.01 | Leppäkosken Lämpö Oy, Ikaalinen | 0% | 10.3% (2024) | 2024 | 90% | 10% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 110 | Kangasalan Lämpö Oy, Kangasala | 0% | 11.8% (2024) | 2024 | 10% | 90% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 125 | Someron Lämpö Oy, Somero | 12% | 14.6% (2024) | 2011 | 90% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 140 | Kokemäen Lämpö Oy, Kokemäki | 0% | 10.4% (2021) | 2021 | 93% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 145 | Virtain Energia Oy, Virrat | 16% | 14.1% (2021) | 2015 | 87% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 147.03 | Lempeä Lämpö Oy, Rantasalmi | 0% | 11.8% (2023) | 2023 | 98% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 147.05 | Lempeä Lämpö Oy, Puumala | 0% | 11.8% (2023) | 2021 | 96% | 0% | 0.000 | 0.000 | +1.19 | likely genuine heat recovery |
| 152.11 | Nevel Oy, Mynämäki | 0% | 12.7% (2022) | 2022 | 89% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 161.03 | Loimua Oy, Hämeenlinna | 0% | 14.4% (2024) | 2020 | 63% | 10% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |
| 185 | Teuvan Kaukolämpö Oy, Teuva | 0% | 12.9% (2023) | 2022 | 14% | 0% | 0.000 | 0.000 | +1.19 | likely flue-gas condenser |

Flags: Rule (peak hr year, company-level panel): est. heat-pump output = 3 x heat-pump electricity. 'likely genuine heat recovery' if est. heat-pump output >= 50% of hr, or hr > 35% of moist-fuel input (bio+peat+waste; more than flue-gas condensing can plausibly recover); 'likely flue-gas condenser' if neither holds and moist fuels are >= 40% of fuel input; otherwise 'unclear'. All flags: check by hand against plant-level Table 4 (plant type 'lp').

## Weights, 81- vs 99-donor fit (donors with weight > 0.01 in either)

| nid | Name | w (81) | w (99) | 15%-only donor |
|---|---|---:|---:|---|
| 141.01 | Oulun Seudun Sähkö, Lumijoki | 0.355 | 0.374 |  |
| 121 | Liperin Aluelämpö Oy, Liperi | 0.171 | 0.216 |  |
| 034.01 | Savon Voima Oyj, Juankoski | 0.142 | 0.118 |  |
| 019.02 | Pori Energia Oy, Kristiinankaupunki | 0.116 | 0.108 |  |
| 152.13 | Nevel Oy, Hammaslahti | 0.111 | 0.101 |  |
| 099 | Kauhajoen Lämpöhuolto Oy, Kauhajoki | 0.000 | 0.058 | yes |
| 162.01 | Inergia Lämpö Oy, Inari | 0.038 | 0.018 |  |
| 178 | Laihian Nuuka Lämpö Oy, Laihia | 0.042 | 0.000 |  |
| 104 | Paraisten Kaukolämpö Oy, Parainen | 0.017 | 0.000 |  |

## Decomposition

| Starting from the 81-donor pool, add… | Donors | Pre-RMSPE | ATT | Share of jump |
|---|---:|---:|---:|---:|
| add all with w_99 > 0.05: 099 | 82 | 0.183 | +1.64 | 100% |
| extra: add all with w_99 > 0.001: 099 | 82 | 0.183 | +1.64 | 100% |
| reference: 81-donor pool (10%) | 81 | 0.219 | +1.19 | 0% |
| reference: 99-donor pool (15%) | 99 | 0.183 | +1.64 | 100% |
| reference: 127-donor full pool | 127 | 0.183 | +1.64 | 100% |
| add one: 099 (Kauhajoen Lämpöhuolto Oy, Kauhajoki) | 82 | 0.183 | +1.64 | 100% |
| add one: 004.01 (Lahti Energia Oy, Lahti) | 82 | 0.219 | +1.19 | 0% |
| add one: 125 (Someron Lämpö Oy, Somero) | 82 | 0.219 | +1.19 | -0% |

All 18 one-at-a-time additions are in scm_cutoff_jump_addone.csv.

## Kauhajoki (099, Kauhajoen Lämpöhuolto Oy, Kauhajoki)

| Year | Supply GWh | hr GWh | hr share | HP elec GWh | Bio | Peat | Gas | Oil | Coal | Waste | Elec | Other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 86.8 | 0.0 | 0.0% | 0.0 | 4% | 84% | 0% | 12% | 0% | 0% | 0% | 0% |
| 2011 | 71.3 | 0.0 | 0.0% | 0.0 | 4% | 82% | 0% | 15% | 0% | 0% | 0% | 0% |
| 2012 | 83.9 | 0.0 | 0.0% | 0.0 | 20% | 65% | 0% | 16% | 0% | 0% | 0% | 0% |
| 2013 | 79.1 | 0.0 | 0.0% | 0.0 | 38% | 50% | 0% | 12% | 0% | 0% | 0% | 0% |
| 2014 | 85.0 | 8.2 | 9.6% | 0.0 | 40% | 53% | 0% | 7% | 0% | 0% | 0% | 0% |
| 2015 | 79.4 | 10.5 | 13.2% | 0.0 | 34% | 57% | 0% | 9% | 0% | 0% | 0% | 0% |
| 2016 | 84.1 | 6.6 | 7.8% | 0.0 | 28% | 59% | 0% | 14% | 0% | 0% | 0% | 0% |
| 2017 | 84.5 | 9.3 | 11.0% | 0.0 | 37% | 53% | 0% | 10% | 0% | 0% | 0% | 0% |
| 2018 | 89.0 | 7.9 | 8.9% | 0.0 | 28% | 61% | 0% | 11% | 0% | 0% | 0% | 0% |
| 2019 | 89.8 | 7.5 | 8.4% | 0.0 | 28% | 61% | 0% | 12% | 0% | 0% | 0% | 0% |
| 2020 | 83.9 | 6.8 | 8.1% | 0.0 | 31% | 62% | 0% | 7% | 0% | 0% | 0% | 0% |
| 2021 | 84.9 | 3.7 | 4.4% | 0.0 | 35% | 60% | 0% | 5% | 0% | 0% | 0% | 0% |
| 2022 | 82.7 | 4.2 | 5.1% | 0.0 | 34% | 63% | 0% | 4% | 0% | 0% | 0% | 0% |
| 2023 | 91.6 | 4.2 | 4.6% | 0.0 | 22% | 65% | 0% | 13% | 0% | 0% | 0% | 0% |
| 2024 | 87.8 | 10.2 | 11.6% | 0.0 | 24% | 68% | 0% | 8% | 0% | 0% | 0% | 0% |

Fuel shares are shares of fuel input; hr share is heat recovery / heat pump output over supply. Years missing from the table are missing from the production panel.

| Pool | Kauhajoki weight |
|---|---:|
| 127-donor full pool | 0.058 |
| 99-donor pool (15%) | 0.058 |
| 82 donors (81 + Kauhajoki) | 0.058 |
| 81-donor pool (10%) | not in pool |
| 69-donor pool (5%) | not in pool |

## Explanation

1 of the 18 added donors gets weight in the 99-donor fit (Kauhajoen Lämpöhuolto Oy, Kauhajoki 0.058), 1 above 0.05; adding just this donor gives ATT +1.64, 100% of the +0.45 jump. Kauhajoen Lämpöhuolto Oy, Kauhajoki alone moves the ATT to +1.64 (100% of the jump) while improving the pre-period fit (0.183 vs 0.219). Kauhajoki burns biomass or peat with no heat-pump electricity: it starts reporting heat recovery in 2014 and passes 10% in 2015, before Mäntsälä's treatment, and falls out of the 10% pool only because of 2024 (11.6%; every other year 2019–24 is at most 8.4%), the flue-gas-condenser pattern, as for nearly all 18 (rule above, check by hand). So neither cutoff is clearly more correct; either way the cutoff effect is well below the clean pool's MDE of 6.8 €/MWh (step 16).
