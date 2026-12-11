# Data notes: Energiateollisuus district heating price statistics

Source: https://energia.fi/tilastot/kaukolampotilastot/kaukolammon-hinta/ (4 Excel files, downloaded 2026-09-23).
Semiannual prices (1 Jan, 1 Jul), tax-inclusive, EUR/MWh, per network and building type.

## Pipeline
1. `src/01_parse_prices.py` -> `data/processed/prices_long_raw.csv` (network x period x building type)
2. `src/02_clean_prices.py` -> `data/processed/prices_long.csv` (stable network ID `nid`, outcome `price` = energy + fixed fee)

## Decisions and known quirks
- **Periods:** Jan 1999 - Jul 2026, 56 semiannual periods (Jul 2010 published under both methods). Quarterly sheets (4.99, 10.99, 10.00, 04.01) skipped.
- **Currency:** 1999 - Jan 2001 in markka, converted at 5.94573 FIM/EUR. For Jul 2001 the euro sheet `07.01,eurot` is used.
- **Method break, July 2010:** old method = 5 building types (I-V), new = 3 (I = 18 MWh house, II = 150 MWh, III = 600 MWh / 80-apartment block). July 2010 is published under BOTH methods (`method` column) -> use it to splice if needed. Old and new type labels are NOT the same buildings.
- **Network IDs:** pre-2011 IDs lack a network suffix (e.g. `114`); after the 2011 network splits they become `114.01`, `114.02`. Mapped X -> X.01 when X.01 exists (assumes the main network kept .01; verify for each treated unit). 2005 sheets have no ID column; IDs filled by exact name match. 58 rows still have no ID; 30 IDs may have lost a trailing zero (float parsing) - flagged `id_suspect`.
- **Totals:** ~1.4% of rows have total != energy + fixed in the source files (e.g. Mäntsälä Jan 2015). Kept as reported.
- **Seasonal pricing:** from 2016 a flag `seasonal`; energy fee is ET's annualised value.

## Mäntsälä (treated unit)
- `114.01` = Mäntsälän Sähkö Oy -> Nivos Energia Oy (2017) -> Nivos Vesi ja Lämpö Oy (2020). Centre network ("keskusta"/"Mäntsälä"); `114.02` = Saari (small separate network, candidate placebo).
- Type I not reported 2001-2007 (types II-V present).
- Energy fee: 95.53 (2013-2015) -> 89.33 (Jan 2016) -> 88.00 (Jul 2017 - Jan 2022, flat) -> 96.68 (Jul 2022, after the Yandex grid cut-off in Apr 2022).

## Coverage
- New method (Jul 2010 - Jul 2026, 33 periods): 128 networks complete for type III (127 donors + Mäntsälä).
- Spliced long series (Jan 2002 - Jul 2026, old type IV rescaled at Jul 2010): 64 networks incl. Mäntsälä (`src/04_build_series.py`).

## Production panel (`src/03_parse_production.py` -> `data/processed/production_panel.csv`)
Source: Finnish Energy annual district heating statistics ("Vuositaulukot"), Tables 1, 3, 5 and 6.
Years: **2010-2024, complete** (Excel for every year; 2010 and 2014 tables are in Finnish).
- **2011-2013** are no longer on energia.fi. The publisher's original English Excel files
  (`vuositaulukot11_eng.xls`, `12_eng`, `13_eng`) were retrieved on 2026-10-29 from the Internet
  Archive copy of the old site: web.archive.org/web/2016082*/energia.fi/sites/default/files/
  dokumentit/tilastot-ja-julkaisut/vuositaulukot1{1,2,3}_eng.xls (snapshots 2016-08-24/25).
  Their Table 3 uses the short 2010-style fuel list: "Forest fuel" -> bio, "Industrial reaction
  heat" -> hr (same as Finnish "Teollisuuden sekundäärilämpö" in 2010).
- 2010, 2014, 2016, 2017, 2018 Excel files and the 2010/2018 report PDFs were downloaded from
  energia.fi/wp-content/uploads/ on 2026-10-29. The 2016/2017 Excel values for Mäntsälä match the
  earlier hand transcription from the PDFs exactly, so the hand-coded PDF rows were removed.
- **Table 1 layout changes in 2016**: a heat-recovery column is inserted as 1.2, so all later codes
  shift by one (network length 1.11 -> 1.12). The parser detects the layout per file.
- Variables: supply, purchased heat, delivery, network losses, CHP electricity, network length (km),
  number of CHP plants (T1); fuel inputs grouped (gas, oil, coal, peat, bio, waste, elec, other) and
  heat recovery / heat pump output `hr` (T3); customers, dwelling-house customers, connected load,
  heat delivered (T5); year DH sales / CHP began (T6).
- Derived: `density_mwh_m` = delivery / network length (GWh/km = MWh/m), `loss_rate` = losses /
  supply, `chp` (CHP electricity or CHP plants > 0), `network_age` = year - DH sales start,
  `heat_per_cust_mwh`, `dwelling_cust_share`, plus fuel shares `sh_*`, `hr_share`, `purch_share`.
- `price_nid` links to the price panel. Company rows are mapped to X.01 only when the company has no
  separate network rows that year.
- Fix (2026-10-29): Tables 1 and 3 are now merged on network ID only (previously ID + name). Three
  2021-22 rows (company 103, network 760) had lost their fuel data because the names differed
  between tables. No change to `hr`, `supply_gwh` or `purch_share` in any year.
- Coverage of the 81 clean donors (pre-2026-12-02 pool; see "Donor screening" below): 59 in all six pre-treatment years (2010-2015), 7 in one to five,
  15 in none (mostly small satellite networks reported only at company level).
- **Mäntsälä 2010-2016 values are company rows** (Mäntsälän Sähkö Oy / Nivos Energia Oy) and include
  the small Saari network (114.02). From 2017, 114.01 is reported as its own network (Pornainen and
  Pukkila also appear from 2017 as separate networks). The network expanded steadily before
  treatment: 21.3 km / 113 customers (2010) -> 37.2 km / 204 customers (2015); 33.1 km for 114.01
  alone in 2017. Density fell from 1.74 to 1.00 MWh/m over 2010-2015.
- CAVEAT: "heat recovery and heat pump production" also includes flue-gas condensers at biomass
  plants, so `hr_share` is not a clean measure of external waste heat for donors. Plant-level Table 4
  (plant type "lp" = heat pump) would be needed to separate them.

### Mäntsälä heat recovery share of supply
2010-2014: 0.0% | 2015: 6.8% | 2016: 29.6% | 2017: 46.5% | 2018: 46.8% | 2019: 57.4% | 2020: 61.7% | 2021: 54.3% | 2022: 55.7% | 2023: 51.6% | 2024: 41.9%
- 2015 fuel input: natural gas 89% of fuel.
- 2022: heat recovery stayed at 29.5 GWh (56%) despite the April 2022 grid cut-off -> the disruption was short; no meaningful "treatment reversal" in the annual data.

## Donor screening: prices vs production reporting units (decision 2026-12-02, `src/donor_screen.py`)

**Why some networks have prices but no production rows.** The price statistics and the production
statistics are two separate Finnish Energy surveys with different reporting units:

| | Price statistics | Production statistics |
|---|---|---|
| Unit | Each price list (tariff area) | Whatever reporting unit the company chooses |
| Frequency | Semiannual (Jan / Jul) | Annual |

After a merger the old price list usually survives (customers keep their own contracts and tariffs),
while the company reports production for the merged area as one unit. So the price series continues,
and the production rows move into a bigger network or a company total. Some small companies send prices
but never answer the production survey at all.

**Rule (2026-12-02; window superseded 2026-12-11, see below: the screen now covers 2016–2022, year by year).**
A donor enters any pool (full or clean) only if its max `hr_share` in 2019–2024 can be checked,
from its own production rows or from the network that reports it after a merger. Donors that cannot be
checked are dropped from both pools, so the full vs clean comparison differs only by the hr cutoff.
Result: 127 → **122 screened donors (full pool)**, **73 clean** (hr_share ≤ 10%). Before this rule,
donors without production data were kept by default (81 clean / 127 full); 15 of the 81 had no
2019–2024 rows and carried 31% of the synthetic weight (Liperi 0.171, Juankoski 0.142, the rest 0).

**Successor mappings** (a donor reported inside a bigger network gets that network's hr_share: exact when
it is 0, an approximation otherwise, since a small network's heat recovery can be diluted in a big total):

| Donor | Reported in (2019–2024) | Max hr_share | Status | Evidence |
|---|---|---:|---|---|
| 034.01 Juankoski | 034.12 Savon Voima, Kuopio | 7.6% | pass (approx.) | Juankoski merged into Kuopio 2017; 034.01 rows stop after 2016 and 034.12 supply jumps 38 → 57 GWh (Juankoski ≈ 18 GWh). Own rows 2010–16: max 6.2% |
| 152.14 Reijola | 152.24 Nevel, Joensuu (Hammaslahti, Reijola) | 0% | pass | Named in the 152.24 row from 2020 |
| 161.12 Tervakoski | 161.08 Loimua, Janakkala | 0% | pass | Tervakoski is in Janakkala; own rows stop 2014 |
| 038.02 Kouvola taajama | 038 KSS Lämpö, Kouvola | 0% | pass | Company row |
| 085.03 Suomu | 085 Kemijärven Energia ja Vesi | 6.6% | pass (approx.) | Company total |
| 071.02 Peräseinäjoki | 071 Seinäjoen Energia | 2.5% | pass (approx.) | Company total |
| 019.03 Reposaari | 019.01 Pori Energia, Pori | 6.4% | pass (approx.) | Reposaari is a district of Pori |
| 161.14 Lammi | 161.03 Loimua, Hämeenlinna | 14.4% | fails 10% | Lammi merged into Hämeenlinna 2009; own rows stop 2014 |
| 033.02 Kälviä | 033 Kokkolan Energia | 34.7% | fails 10% | Kälviä merged into Kokkola 2009; own rows stop 2014 |
| 070.02 Muurola | 070 / 070.01 Neve / Napapiirin Energia ja Vesi, Rovaniemi | 20.0% | fails 10% | Muurola is in Rovaniemi |

**Unscreenable (dropped from every pool):**
- 121 Liperin Aluelämpö, Liperi: publishes prices but has never sent production statistics (2010–2024).
  The only Liperi network in the production files is Adven's Ylämylly-Honkalampi (191.12), a different
  network with a different price series. It is listed in Kuntaliitto's 2016 survey of small heat plants
  (contact details only).
- 120 Savitaipale (municipality): no production rows in any year.
- 161.05 Laukaa, 161.13 Uurainen: not named anywhere; possibly inside Loimua "Jyväskylän seutu"
  (161.04, max 3.4%), but this cannot be confirmed.
- 062 Lapua: stops reporting after 2018; already at 12% hr_share by then, so it would fail anyway.

Full table generated by step 16: `outputs/results/donor_screen.md`. Robustness rows on the rule (step 16,
`scm_pool_cutoffs.md`): own production data only (66), zero-hr successors only (69), main clean pool
without Juankoski, and the old unscreened pools (81 / 127).

**Balance-table proxies (step 19 → step 15).** Two weighted main-spec donors lack usable 2010–2015
production values; proxies are used and footnoted in `scm_balance_table.md`:
- 152.13 Hammaslahti (Vapo → Nevel): owned by Vapo since 2009 (nevel.com/fi/kaukolampo/hammaslahti) but
  left out of Vapo's 2010–2015 production reporting (Vapo's company total equals the sum of its listed
  networks, so it is not hidden inside it). First own row 2016. 2016–2018 own values stand in for
  2010–2015: supply 8.5–8.9 GWh, network 4.7–5.3 km (Nevel: "about 5 km"), fuel 80–93% peat. The plant
  switched to wood from 2019 (2020–24 ≥ 97% wood, inside 152.24); Nevel's ">90% renewable" describes the
  current mix, not the pre-period.
- 141.01 Lumijoki (Oulun Seudun Sähkö): 2010–2019 production is a company total (~150 GWh, several
  networks), so log supply is missing under the company-total rule; its own 2020–2024 supply
  (3.5–4.2 GWh) stands in. Ratio variables keep the company-total values.
- 085.03 Suomu: no production rows of its own in any year; reported only inside the Kemijärven Energia ja
  Vesi company total (085). The usual company-total rule applies: ratio variables (fuel shares, CHP,
  purchased-heat share, density) from 085, log supply missing. Caveat: Suomu is a small resort network,
  so the town-level ratios describe it only roughly.

### 2026-12-11: screen window changed to 2016–2022 (written before seeing the new results)

**New rule.** A donor is contaminated if its `hr_share` exceeds the cutoff (10% main, 5% / 15% rows) in
any year **2016–2022**, the post-treatment window of the price analysis (Jan 2016 – Jan 2022; the
production data are annual, so 2016–2022 inclusive). The check is done **per year**: for each donor and
each year 2016–2022, its own production row is used if it exists, otherwise the row of the network that
reports it in that year (successor mapping, checked year by year against the 2016–2022 production files).
A donor is screenable if it has an own-or-successor row in at least one of the 7 years; the number of
years covered is reported and donors covered in fewer than 4 years are flagged. Everything else is fixed:
11 pre-period lags, equal V, scpi_pkg simplex weights, post-RMSPE statistic with the 5× filter, 10% main
cutoff, 5% / 15% cutoff rows.

**Reason.** The old window (2019–2024) was inherited from step 11 (2026-10-23), when only the later
production years existed as clean Excel files; it was never derived from the design. The question the
screen answers is whether a donor took in recovered heat while it was serving as a counterfactual, i.e.
during the post-treatment window Jan 2016 – Jan 2022. Years after 2022 lie outside the outcome window and
years 2016–2018 inside it were not checked. The old screen (2019–2024) is kept as a robustness row
("screen 2019–2024 (previous main spec)") in steps 16 and 18.

This entry was written before the pipeline was rerun under the new rule; results and the old-vs-new
comparison are in `docs/SCREEN_2016_2022.md`.

### 2026-12-11: successor mappings checked year by year, 2016–2022

Every donor without its own production row in all 7 years was checked against the 2016–2022 production
files (names, and company totals against the sum of their listed networks). A successor row is used only
in years with no own row and inside the mapping's year range (`SUCCESSORS` in `src/donor_screen.py`).

| Donor | Own rows 2016–2022 | Successor (years) | Evidence |
|---|---|---|---|
| 034.01 Juankoski | 2016 | 034.12 Savon Voima, Kuopio (2017–) | Merged into Kuopio 2017; Kuopio supply 38 → 57 GWh |
| 152.13 Hammaslahti | 2016–2019 (Vapo / Nevel) | 152.24 Nevel, Joensuu (Hammaslahti, Reijola) (2020–) | **New mapping.** Named in the 152.24 row |
| 152.14 Reijola | none | 152.24 (2020–) | 2016–2019: not named; Vapo's company total equals the sum of its listed networks, Reijola not among them → **covered 3 years, flagged** |
| 141.02 Muhos, 141.03 Tyrnävä, 141.04 Liminka, 141.05 Kempele | 2020–2022 | 141 Oulun Seudun Sähkö company total (2016–2019) | **New mappings.** Own rows start 2020; the 2020 company total (150.3 GWh) equals the sum of the five networks (incl. Lumijoki), so 2016–2019 totals contain them. Approximation (hr 0–0.4%) |
| 141.01 Lumijoki | 2016–2022 | – | 2016–2019 "own" rows are the company total (company-row convention of the panel), own network rows from 2020 |
| 147.07 Pertunmaa | 2020–2022 | none | Suur-Savon Sähkö's 2016–2019 company total equals the sum of its listed networks, Pertunmaa not among them → **covered 3 years, flagged** |
| 062 Lapua | 2016–2018 | none | Stops reporting after 2018. **Now screenable** (was unscreenable under 2019–2024); 3 years, flagged; max 10.4% (2017) → fails 10%, passes 15% |
| 161.12 Tervakoski | none | 161.08 Janakkala (all years) | Unchanged |
| 038.02, 085.03, 071.02, 019.03, 161.14, 033.02, 070.02 | none | as before (all years) | Unchanged; successors have rows in all 7 years |
| 121 Liperi, 120 Savitaipale, 161.05 Laukaa, 161.13 Uurainen | none | none | Not named in any 2016–2022 file → unscreenable, dropped |

Caveat noticed while checking (not acted on; same under both windows): Janakkala (161.08, successor of
Tervakoski 161.12) buys 45–67% of its supply, and the Tervakoski paper mill (Tervakoski Oy, 682) reports
65–88% heat recovery from 2017. If the purchased heat is the mill's recovered heat, `hr_share` (own
production only) does not see it. Purchased recovered heat is not screened anywhere in the pipeline.

### 2026-12-11 (later): full coverage required (decision by Jakub, written before rerunning)

**New rule.** A donor enters any pool (full or clean) only if its `hr_share` can be checked in **every
year 2016–2022**, from its own rows or from a successor network or company total (same year-by-year
sources as above). Clean = `hr_share` ≤ 10% in all 7 years.

**Reason.** One simple rule with no partially checked donors. The three partially covered donors (062
Lapua 2016–2018, 147.07 Pertunmaa 2020–2022, 152.14 Reijola 2020–2022) get zero weight in both main
fits, so the synthetic is unchanged.

**This rule was picked after seeing the results.** It was chosen after the "full 2016–2022 coverage
only" robustness row (`docs/SCREEN_COVERAGE.md`) had shown the same weights and ATT as the
"at least one year" rule (clean 75: −1.00, p 0.69; full 120: −0.93, p 0.76). It is not a
pre-specified choice. The "at least one year" rule (77 / 123) and the previous 2019–2024 screen
(73 / 122) stay as robustness rows in steps 16 and 18.

Expected: 75 clean / 120 full; 14 successor-screened donors; 7 unscreenable (120 Savitaipale, 121
Liperi, 161.05 Laukaa, 161.13 Uurainen with no data; 062, 147.07, 152.14 partially covered). The "own
production data only" robustness row is redefined as "own rows in every year 2016–2022, no successor
rows".

**After the rerun (added later; the note above is unchanged).** Pools 75 / 120, 14 successor-screened
donors, 7 unscreenable, as expected; 14/14 checks pass. The main fits are unchanged (−1.00, p 0.69 / 0.71;
−0.93, p 0.76 / 0.79). "The synthetic is unchanged" holds for the main fits only. **Reijola (152.14) carried
large weights in leave-one-out and pool-variant fits under the old rule** (66% when Kristiinankaupunki is
dropped, 38% in the clean Juankoski drop), so those rows move. Clean without Juankoski: +2.44 → +2.93, p
0.42. Full without Juankoski: +8.08 → +8.34, p 0.11. Zero-hr successors: +2.43 → +3.73. Energy-fee clean:
+2.95 → +1.93. Tervakoski (161.12) has weight 0 in the main fits and in every leave-one-out fit. Details:
`docs/SCREEN_2016_2022.md`.

## Juankoski sensitivity (2026-12-02, step 18 leave-one-out)

Juankoski (034.01) is the heaviest donor of the main spec (w 0.369 clean, 0.358 full). Dropping it:

| Pool | ATT | p (5× / all) | Pre-RMSPE |
|---|---:|---:|---:|
| Clean, 72 donors | +2.44 | 0.55 / 0.56 | 0.70 |
| Full, 121 donors | **+8.08** | **0.09 / 0.10** | 0.58 |

The full-pool fit is barely worse than the main spec (0.58 vs 0.49), so this is not a bad-fit artefact.
The explanation is contamination: without Juankoski, the full-pool synthetic puts **39% of its weight on
donors whose own hr_share exceeds 10% in 2019–2024**: Imatra (011, w 0.307, max 14.8%) and Mynämäki
(152.11, w 0.086, max 12.7%). Donors that adopted heat recovery are partly treated, so a synthetic built on
them is not an untreated counterfactual; the clean pool removes them, and there the same drop gives +2.44,
p 0.55. (Imatra also drove the old 10%→15% cutoff jump under the earlier pysyncon fits; under scpi_pkg
that jump came from Kauhajoki, step 17.) Leave-one-out ATTs range from −0.88 to +3.26 (clean) and −1.00 to
+8.08 (full); no leave-one-out run gives a significant price cut.

**Update 2026-12-11 (full-coverage screen, 75 / 120):** clean drop +2.93, p 0.42 (pre-RMSPE 0.85; Laihia
178 takes 0.30); full drop +8.34, p 0.11 / 0.12 (pre-RMSPE 0.58), with 42.5% of the weight on Imatra (0.314)
and Mynämäki (0.111). Leave-one-out ranges: −1.10 to +3.64 (clean) and −1.05 to +8.34 (full).

Juankoski's own screen: its own rows to 2016 (max 6.2%) and the merged Kuopio network 034.12 from 2017
(max 7.6%); see "Donor screening" above. Decision: reported in the robustness section as the biggest
single sensitivity, with this explanation.

## scpi prediction intervals dropped (decision 2026-12-12)

**Decision (Jakub).** The paper's design is Abadie–Diamond–Hainmueller synthetic control with in-space
placebo inference (post-RMSPE, 5× pre-fit filter) and a minimum detectable effect. The scpi prediction
intervals (Cattaneo, Feng & Titiunik 2021) come from a different inference framework and are likely too
narrow with 11 pre-periods (scpi_pkg reduces its error model to polynomial order 0, and the error
variance is estimated from 11 periods on a tight fit). They are dropped from the paper and the pipeline:
step 20 is removed from `run_pipeline.py` and its script moved to `archive/20_scpi_intervals.py`. The
scpi_pkg solver stays: every SCM fit still uses it (`src/scm_scpi.py`).

**Last results before removal** (main spec, full-coverage screen; 95% in-sample + 95% out-of-sample,
misspecification allowed, Gaussian bounds, 200 simulations, fixed seed; by the theory the combined
interval's guaranteed coverage is at least 90%):

| Pool | Donors | Mean gap interval (€/MWh) | Post periods excluding 0 (of 13) |
|---|---:|---|---|
| Clean | 75 | [−9.09, +1.28] | 5, all below 0 (Jan 2016, Jul 2016, Jan 2017, Jul 2017, Jan 2022) |
| Full | 120 | [−15.63, +1.25] | 5, all below 0 (same periods) |

Sensitivity grid (clean, 12 settings): mean intervals from [−8.90, +1.33] to [−9.20, +1.34]; 5 of 13
below 0 in every setting.
