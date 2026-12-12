# Data notes: Energiateollisuus district heating price statistics

> **Final specification (2026-12-12).** Donor screen: heat-recovery share checked in every year 2016–2022
> (own rows, else the network or company total reporting the donor that year); 127 donors → 120 screened
> (106 from own rows in every year, 14 using a successor in at least one year), 7 unscreenable; 75 clean
> (hr_share ≤ 10% in every year). Main spec: pre-RMSPE 0.49 / 0.49, ATT −1.00 / −0.93, p 0.69 / 0.76
> (clean / full). The scpi prediction intervals are dropped (section below). Prices are nominal (no
> deflation anywhere in steps 01–04). Sections below dated earlier are kept as a record; where they give
> other pool sizes (73 / 122, 81 / 127) they describe superseded rules. Steps that feed no paper exhibit are
> in `archive/src/` and reproduce at git tag `history-2026-12`.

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
- **Mäntsälä 2015 fixed fee:** in both 2015 tables (Jan, Jul) Mäntsälä's Type III fixed fee is 7.63 €/MWh, equal
  to the Saari network's, against 8.85 in Jul 2014 and Jan 2016. The Jan 2015 published total (111.79) is Saari's
  total. The outcome is energy + fixed = 103.16 (step 07 checks this); the fixed fee is kept as published.
- **Lieksa label under 152.05:** 152.05 is Forssa ("Vapo Oy, Forssa" to 2019, then "Nevel Oy, Forssa"), but its
  Jul 2009 and Jan 2010 rows are named "Vapo Oy, Lieksa" (Lieksa is 152.03). Only the long series (from 2002)
  uses those periods; Forssa's weight is 0 (clean) / 0.011 (full). Not corrected.
- **Identical Fortum series:** 148.26 Espoo, 148.27 Kauniainen and 148.28 Kirkkonummi have identical price
  series, so as placebos each is matched by its twins and their placebo ratios are uninformative. Kept, so
  the placebo set is not hand-picked.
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

## Suomu (085.03) log-supply proxy for the balance table (2026-12-12)

**Problem.** Suomu carries 6.6% of the main-spec synthetic but has no production rows of its own in any
year 2010–2024; it is reported only inside the Kemijärvi company total (085). Under the company-total
rule its log supply was missing, so the log-supply row of the balance table covered 93% of synthetic
weight. Checked before choosing a proxy: no own rows 2016–2024 in any raw production file (so no
Lumijoki-style proxy), and no network-level customers, network length or heat delivered that split 085.
The only Suomu-specific data is Table 4, the plant list: in the 2010 list Suomu has three boilers
(0.4 MW from 2006, 1.1 MW from 2009, 3.5 MW from 2010), oil-fired ("kpö", "tept").

**Decision (Jakub).** Capacity-based estimate, balance table only: Suomu's 2010–2015 supply = 085's
2010–2015 average supply (96.5 GWh) × Suomu's share of 085's installed heat capacity in the 2010 plant
list (5.0 of 72.3 MW = 6.9%) = **6.7 GWh** (log 1.90). Computed in step 15 from the raw
`Vuositaulukot10.xls` Table 4. It likely overstates Suomu's supply: its plants are oil-fired peak
boilers that run little, while base load comes from the peat plant and the KeVo unit. The estimate is
footnoted as such in `scm_balance_table.md`.

**Scope.** Used only for the balance-table row. The covariates-as-predictors fit (step 15) and the step
18 robustness checks keep the company-total rule, so their pools and results are unchanged.

**Result (step 15 rerun only).** Log heat supply: synthetic 2.44 → **2.41**, donor-pool average 4.13 →
4.09 (64 donors with data, was 63), coverage 93% → **100%**. Main-spec weights, ATT (−1.00) and p-values
unchanged; covariates-as-predictors fit unchanged (62 donors, ATT +5.30, p 0.23).

## One proxy rule for the balance-table covariates (2026-12-12, supersedes the Suomu-only proxy above)

**Decision (Jakub).** One rule for each donor and each production covariate in the balance table (log
supply, CHP, heat density), applied in step 15 for the balance table only:

1. own 2010–2015 rows;
2. otherwise own rows from the nearest years after 2015 (implemented as up to six years, the length of
   2010–2015);
3. otherwise the company total allocated by the donor's share of the company's installed heat capacity
   in the 2010 plant list (Table 4, `Vuositaulukot10.xls`). Log supply = mean log company supply 2010–2015
   + log share. CHP and density take the company value: one common share leaves a ratio unchanged.

Otherwise missing. Fixed-fee share and pre-period mean price come from each donor's own prices. The
covariates-as-predictors fit (step 15) and the step 18 checks keep step 19's values, so their pools and
results are unchanged.

**What counts as "own".** A company row counts as a donor's own row only if the company had one priced
network in 2010–2015 (price file). This is stricter than step 19's rule, which counts priced networks in
the series panel. It reclassifies Inari (162.01, Inergia also priced Ivalo and Saariselkä), Tammisaari
(154.01) and Uusikaupunki (073.01, own row only in 2014) from own rows to company totals. Inari carries
weight 0.062: it used the whole Inergia total (38.2 GWh) before and now uses 24.7% of it (9.4 GWh).

**Donors on rule 2 or 3** (13 of 75; `outputs/results/scm_balance_proxies.csv`):

| Donor | Weight | Rule | Basis | Supply (GWh) |
|---|---:|---|---|---:|
| Lumijoki 141.01 | 0.217 | 2 | own 2020–2024 | 3.94 |
| Suomu 085.03 | 0.066 | 3 | 5.0 of 72.3 MW of Kemijärvi (085) | 6.62 |
| Inari 162.01 | 0.062 | 3 | 4.5 of 18.2 MW of Inergia (162) | 9.43 |
| Muhos 141.02 | 0 | 2 | own 2020–2024 | 34.20 |
| Tyrnävä 141.03 | 0 | 2 | own 2020–2024 | 10.32 |
| Liminka 141.04 | 0 | 2 | own 2020–2024 | 21.76 |
| Kempele 141.05 | 0 | 2 | own 2020–2024 | 93.48 |
| Hammaslahti 152.13 | 0 | 2 | own 2016–2019 (was 2016–2018) | 8.60 |
| Reposaari 019.03 | 0 | 3 | 3 of 407 MW of Pori Energia (019) | 4.99 |
| Seinäjoki 071.01 | 0 | 3 | 144 of 149 MW of Seinäjoen Energia (071) | 456.20 |
| Peräseinäjoki 071.02 | 0 | 3 | 5 of 149 MW (071) | 15.84 |
| Kemijärvi keskusta 085.01 | 0 | 3 | 58.9 of 72.3 MW (085; Turvelaitos, Seinälä, Ammattikoulu, KeVo) | 77.95 |
| Tammisaari 154.01 | 0 | 3 | 56 of 56 MW of Raseborg (154) | 117.79 |

Still missing: Kouvola keskusta / taajama (038.01 / 038.02), weight 0; their plants cannot be split
between the two networks. Caveats on rule-3 rows: Tammisaari's share is 100% because the 2010 plant list
shows no plants for Pohja or Karjaa, so its value equals the company total. Pori Energia's 2013–2015
total includes Harjavalta and Kristiinankaupunki, which are not in the 2010 plant list, so Reposaari is
slightly overstated. The Suomu value is 6.62 GWh, not 6.7: it now averages logs (as rule 1 does), not
supplies.

**Check of rule 3 on Lumijoki.** Rule 3 from the Oulun Seudun Sähkö total gives 1.38 GWh (0.7 of
74.9 MW, 0.9% of 147.7 GWh). Lumijoki's own 2020–2024 supply is 3.94 GWh, about three times as much.
The years differ, but capacity share is clearly a rough guide to output, and the error need not go in
the direction expected for peak boilers. The footnote says so and no longer claims an overstatement.

**Result (step 15 rerun only).** Log heat supply: synthetic 2.41 → **2.32** (2.44 with no proxy), donor
average 4.09 → 4.05, donors with data 64 → 73, coverage 100%. CHP: synthetic 0.066 (unchanged), donor
average 0.167 → 0.169 (68 → 73 donors). Density: synthetic 1.458 → **1.448**, donor average 1.79 → 1.77
(67 → 72 donors). Fixed-fee share and pre-period mean price unchanged. Main-spec weights, ATT (−1.00),
p-values and the covariates-as-predictors fit (62 donors, +5.30, p 0.23) unchanged.

## Kouvola (038.01 / 038.02): proxy attempt for log supply, not applied (2026-12-12)

Both networks have weight 0 and stay missing for the balance table's production covariates (they are
listed as "missing" in `outputs/results/scm_balance_proxies.csv`). Methods tried in order:

1. **Own rows in any year 2016–2024: none.** No Kouvola network has a production row in any year
   2010–2024; only the company row 038 ("Vari Oy, Kouvola", later "KSS Lämpö Oy, Kouvola", 440–520 GWh/yr).
2. **Plant names matched to areas: not possible.** In 2010–2015 the company priced four networks: Kouvola
   keskusta (038.01), Kouvola taajama (038.02), Kouvola (038.03, to 2012) and Kuusankoski (038.04, to
   2012). The 2010 plant list (Table 4) has six heat-only boilers. Three are "Kuusankoski, keskusta"
   (28 MW, so 038.04, not in the pool). The other three are Kiskokatu (48 MW), Kekkurintie (24 MW) and
   Keltakangas (4.8 MW). No name identifies keskusta or taajama, and any of them could belong to 038.03.
   In addition, 84–91% of 038's 2010–2015 supply was purchased heat, so own boiler capacity would split
   only a small part of the total.
3. **Range (reported, not applied).** Donor-pool log-supply average if the two networks together get a
   share f of 038's 2010–2015 total (mean log supply 6.158, about 473 GWh), split s / 1−s between them.
   Current average without them: 4.047 (73 donors).

| f \ split | 10/90 | 25/75 | 50/50 |
|---|---:|---:|---:|
| 1% (≈ 4.7 GWh) | 3.949 | 3.959 | 3.962 |
| 5% | 3.992 | 4.001 | 4.005 |
| 10% | 4.010 | 4.020 | 4.024 |
| 25% | 4.035 | 4.044 | 4.048 |
| 50% | 4.053 | 4.063 | 4.067 |
| 75% | 4.064 | 4.074 | 4.078 |
| 100% (≈ 473 GWh) | 4.072 | 4.081 | 4.085 |

At f = 0 the log is undefined, so the average has no lower bound. A floor: if both networks were the size
of the smallest pool donor (Lumijoki, 3.9 GWh), the average would be 3.976. Over 1–100% it moves from
3.95 to 4.09, against 4.05 now. The synthetic value (2.32) and the coverage (100%) cannot change because
both networks have weight 0.

## Electricity price in the back-of-the-envelope estimate (2026-12-12)

**Source.** Eurostat, "Electricity prices for non-household consumers – bi-annual data (from 2007
onwards)", dataset `nrg_pc_205`. Finland, consumption band ID (2,000–19,999 MWh/yr), excluding VAT and
other recoverable taxes and levies, EUR/kWh. Values supplied by Jakub (not downloaded by the pipeline):

| | S1 | S2 |
|---|---:|---:|
| 2016 | 0.0650 | 0.0667 |
| 2017 | 0.0638 | 0.0651 |
| 2018 | 0.0650 | 0.0679 |
| 2019 | 0.0674 | 0.0676 |
| 2020 | 0.0651 | 0.0721 |
| 2021 | 0.0637 | 0.0782 |

2016 average 65.9 €/MWh (65.85); 2016–2021 average 67.3 €/MWh; range 63.7–78.2.

**Decision (Jakub).** The observed price replaces the assumed €60/MWh scenario in `docs/ESTIMATION.md`:
65.9 for the 2016 column, 67.3 for the 2016–2021 average-share column. €90/MWh stays as a high-cost
scenario and the "heat free" ceiling stays. Band ID is a general industrial band, not Mäntsälä's heat-pump
contract; excluding VAT is right for a VAT-registered utility. The table is calculated by hand (no
pipeline step); cost gaps are no longer rounded before multiplying, which moves the €90 row's
average-share value from 9.6 to 9.5.

**Result** (€/MWh of Type III price, full pass-through): €90 row 5.7 (2016) / 9.5 (2016–2021 average);
observed price 8.2 / 13.5 (was 8.8 / 14.6 at €60); ceiling 15.2 / 25.3. The 2016 range is now 5.7–8.2,
still above the MDE (4.7 at p ≤ 0.10, 5.4 at p ≤ 0.05).

## Robustness rerun, leave-one-out p-values and checks for 5.4 / 6.2 (2026-12-12)

Steps 16 and 18 rerun on the main spec (75 clean / 120 full): every existing output byte-identical.
Step 18's leave-one-out now runs placebos for every drop (before: only the drops giving the min and max
ATT), so `scm_robustness_clean_loo.csv` gains `p_value`, `p_value_all` and `n_placebos_5x`. The summary
rows are unchanged.

| Leave-one-out drop | Clean: weight / pre-RMSPE / ATT / p | Full: weight / pre-RMSPE / ATT / p |
|---|---|---|
| Juankoski 034.01 | 0.369 / 0.85 / +2.93 / 0.42 | 0.358 / 0.58 / +8.34 / 0.11 |
| Lumijoki 141.01 | 0.217 / 0.83 / +0.69 / 0.74 | 0.228 / 0.64 / +7.56 / 0.12 |
| Kristiinankaupunki 019.02 | 0.214 / 3.15 / +3.64 / 0.31 | 0.209 / 2.59 / +5.47 / 0.15 |
| Ulvila 134 | 0.073 / 0.51 / −1.10 / 0.67 | 0.063 / 0.50 / −1.05 / 0.69 |
| Suomu 085.03 | 0.066 / 0.52 / −0.93 / 0.70 | 0.068 / 0.52 / −0.75 / 0.77 |
| Inari 162.01 | 0.062 / 0.51 / −0.86 / 0.72 | 0.064 / 0.51 / −0.86 / 0.80 |
| Forssa 152.05 | – | 0.011 / 0.49 / −1.00 / 0.79 |

**Full pool without Juankoski** (119 donors, pre-RMSPE 0.58, ATT +8.34). Donors with weight > 0.01, with
maximum hr_share 2016–2022: Imatra 011 0.314 (14.4%), Kristiinankaupunki 019.02 0.182 (0%), Inari
162.01 0.181 (0%), Lumijoki 141.01 0.136 (0.4%), Mynämäki 152.11 0.111 (12.7%), Suomu 085.03 0.073
(7.6%). Weight on donors above 10%: 0.425 (Imatra and Mynämäki).

**Tervakoski (161.12)** weight in the main fits: 6.4e-11 (clean), 6.4e-12 (full), i.e. zero.

**Price check for 6.2.** Mäntsälä's Type III total price: 103.16 (Jul 2015) → 96.85 (Jul 2017), −6.31
€/MWh. Synthetic (clean): 102.70 (Jul 2015) → 96.03 (Jan 2018), −6.67.

**Gas share for 5.4.** The synthetic's 2010–2015 average gas share is 0% in both pools (every donor with
positive weight has zero gas in every year 2010–2024, under any measurement rule); Mäntsälä's is 90.0%.

**Full pool without Lumijoki** (119 donors, pre-RMSPE 0.64, ATT +7.56). Donors with weight > 0.01, with
maximum hr_share 2016–2022: Mynämäki 152.11 0.275 (12.7%), Kristiinankaupunki 019.02 0.227 (0%), Imatra
011 0.194 (14.4%), Ulvila 134 0.147 (0%), Hammaslahti 152.13 0.073 (0%), Inari 162.01 0.066 (0%),
Juankoski 034.01 0.019 (7.5%). Weight on donors above 10%: 0.469 (Mynämäki and Imatra), as in the
fit without Juankoski (0.425).

## Gas-majority donors (2026-12-12)

Natural gas > 50% of fuel input, 2010–2015 average (`sh_gas` from step 19, own 2010–2015 production rows):
**13 of the 127** non-Mäntsälä networks in the Type III panel (19 have no 2010–2015 fuel data); **13 of the
120** in the full pool (14 without data) and **9 of the 75** in the clean pool (12 without data). Mäntsälä:
90%. These 9 / 13 are the donors of the demeaned gas-majority check in step 18 (Appendix D).
