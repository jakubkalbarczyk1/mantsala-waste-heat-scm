# Raw data: not included, download it yourself

The pipeline reads 19 Excel files published by **Finnish Energy (Energiateollisuus ry)**.
Finnish Energy holds the copyright (© Energiateollisuus ry) and publishes no open license,
so the files are **not redistributed here**. They are free to download. Put them in this
folder under the exact names below, then check them:

```
cd data/raw && shasum -a 256 -c SHA256SUMS      # Linux: sha256sum -c SHA256SUMS
```

Every line should say `OK`. Finnish Energy sometimes re-issues files with corrections (the
names often carry an `updated_YYYYMMDD` suffix). If a checksum fails, the file differs from
the version used in the paper, and results may differ slightly.

## Prices: `prices/` (4 files)

Semiannual (1 Jan / 1 Jul) district heating prices, tax-inclusive, €/MWh, by network and
building type. Source page: <https://energia.fi/tilastot/kaukolampotilastot/kaukolammon-hinta/>
(downloaded 2026-09-23).

| File | Years |
|---|---|
| `Kaukolammon-hinnat-1999-2015_paivitetty-20260420.xlsx` | 1999–2015 |
| `Kaukolammon-hinnat-2016-2019_paivitetty-20260420.xlsx` | 2016–2019 |
| `Kaukolammon-hinnat-2020-2024_paivitetty-20260420.xlsx` | 2020–2024 |
| `KL_hintataulukko_012025-072026.xlsx` | 2025–Jul 2026 |

## Annual district heating statistics: `production/` (15 files)

Annual statistics by company and network ("Vuositaulukot"; Tables 1, 3, 5 and 6). Source page:
<https://energia.fi/en/statistics/district-heating-statistics/>. Older years are under
`energia.fi/wp-content/uploads/` (downloaded 2026-09-23 and 2026-10-29).

| File | Year | Note |
|---|---|---|
| `Vuositaulukot10.xls` | 2010 | Finnish |
| `vuositaulukot11_eng.xls` | 2011 | Internet Archive, see below |
| `vuositaulukot12_eng.xls` | 2012 | Internet Archive, see below |
| `vuositaulukot13_eng.xls` | 2013 | Internet Archive, see below |
| `vuositaulukot14_netti.xls` | 2014 | Finnish |
| `Vuositaulukot15_netti_eng.xls` | 2015 | |
| `Vuositaulukot16_netti_eng.xls` | 2016 | |
| `Vuositaulukot17_netti_ENG.xlsx` | 2017 | |
| `Vuositaulukot_18_eng_korjattu_20201013.xlsx` | 2018 | |
| `Vuositaulukot_19_ENG_updated_20220708.xlsx` | 2019 | |
| `Vuositaulukot_20_ENG_Paivitetty_20220531.xlsx` | 2020 | |
| `Vuositaulukot_21_ENG_updated_30012023.xlsx` | 2021 | |
| `Vuositaulukot_22_ENG.xlsx` | 2022 | |
| `Vuositaulukot_23_ENG_updated20241212.xlsx` | 2023 | |
| `DH_Vuositaulukot_24_ENG_updated_20260612.xlsx` | 2024 | |

**2011–2013** are no longer on energia.fi. The publisher's original files are in the Internet
Archive copy of the old site (snapshots of 2016-08-24/25), at
`web.archive.org/web/2016082*/energia.fi/sites/default/files/dokumentit/tilastot-ja-julkaisut/vuositaulukot1{1,2,3}_eng.xls`.

Parsing decisions and known quirks of these files are documented in [`DATA_NOTES.md`](../../DATA_NOTES.md).
