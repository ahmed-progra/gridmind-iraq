# Phase 01 — Dataset Research Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Dates:** 2026-11-30 → 2026-12-01
**Companions:** [dataset_comparison.csv](dataset_comparison.csv) (scores + decisions),
[dataset_sources.json](dataset_sources.json) (every candidate with all 18 attributes,
evidence quotes, the URLs fetched, and the independent verifier's verdict).

## 1. Phase status

**Completed. Downloads made 2026-12-01 (all except Katser, which needs a Kaggle
account; §8.1).** 36 candidate sources and 154 supporting facts were researched
and independently re-checked. Five more records, for section-4 datasets that
were held but never scored, were added on 2026-12-05 after the PERSON 01 audit
(Babylon DGA, EIA international, COSIT, IOM DTM, geoBoundaries); they were
checked against the held files, not re-fetched. `dataset_sources.json` therefore holds **41 candidate records**.

## 2. Method

Four research lanes ran in parallel: (1) provenance of the data we hold plus
Iraqi and Kurdistan official sources, (2) consumption and load benchmarks,
(3) transformer and equipment data plus operating ranges from standards,
(4) weather. Each lane's output then went to a separate **adversarial verifier**
that re-opened every URL itself and marked each claim *verified*,
*partially verified*, *unverified* or *refuted*.

| | Verified | Partially verified | Unverified | Refuted |
|---|---:|---:|---:|---:|
| 36 researched candidates | 26 | 8 | 2 | 0 |
| 5 held datasets added 2026-12-05 | 0 | 5 | 0 | 0 |
| **41 candidates in total** | **26** | **13** | **2** | **0** |
| 154 facts | 141 | 10 | 3 | 0 |

**One verifier correction was itself wrong.** The verifier claimed the Erbi-Red 2
date range (2020-01-01 → 2025-06-17) is only 1,630 days. Its sum left out 2023.
The correct count is 366 + 365 + 365 + 365 + 366 + 168 = **1,995 days**, which
matches the dataset description and the 1,995 consecutive dates in our file.
This is recorded in `dataset_sources.json` (`lead_review_note`).

Scoring used the master prompt's weights (relevance 25%, temporal resolution
15%, historical coverage 15%, completeness 10%, useful features 10%, source
reliability and licence 10%, technical quality 10%, integration 5%), each
criterion scored 1–5 and scaled to 0–100. **Scores inform; a licence that
forbids our use overrides any score.**

## 3. What we learned about the data we already hold

A subsequent file-level check matched both original workbooks to the publisher API. [Verification evidence](../phase12/publisher_workbooks.json)

**Erbi-Red 2** (our forecasting data) — verified on DataCite and Mendeley:
- CC BY 4.0, one version only, published 2026-11-23 (one week before this check).
  No peer-reviewed data article describes it.
- Daily kWh is "the difference between the readings of consecutive days" of
  cumulative smart-meter readings supplied by the **Ministry of Electricity**.
- "About 2% of the daily values were missing", filled "with the mean of the
  values on the same weekday in the previous and following week". Whether these
  cells are flagged is not stated. **Filling from the following week uses future
  information** — Phase 02 must find these values before lag features are built.
- Weather came from Ministry of Agriculture sensors near the houses, every 15
  minutes. But no station or location is given, and the values repeat across
  years (our finding, independently echoed below). **Do not use them.**

**ESHED-38** — version 1 had 39 houses (2026-04-10), version 2 has 38
(2026-05-20); the dropped house is not explained. Same authors, CC BY 4.0.

**An independent preprint** (arXiv 2611.14535, not peer-reviewed) that benchmarks
ESHED-38 reports two things that matter for WattWise:
1. 68% of the weather dates are copies of one annual sequence — confirming our
   Phase 00 finding.
2. Metered demand in these Erbil homes **peaks in winter and falls as
   temperature rises**; it suggests that much summer cooling may run on unmetered private
   generators. So grid-metered Erbil consumption is *not* the cooling-driven
   curve seen in the Gulf; if the preprint is right, summer meter readings
   also understate real use. The archive has no generator records to test this.

**Transformer DGA paper** — Crossref confirms IJIES vol. 19 no. 1, pp. 645–664
(online 2026-01-31); the journal states CC BY-SA 4.0. Whether the 8 samples are
measured or prepared is not stated beyond "samples prepared for training".

**Iraq Energy Monitor** (source of our governorate and plant tables) is run by
one private individual. Its terms: "Free datasets may not be scraped in bulk,
redistributed, resold, or republished as your own without prior written
permission." Our two extracts were obtained through its API → **keep them local
only**, and cite the Ministry of Electricity reports instead.

**Ministry of Electricity annual reports** (2010–2025) have direct PDF links on
`storage.moelc.gov.iq` (2025: <https://storage.moelc.gov.iq/2026/09/09/2026_09_09_12522686316_7636861263562432.pdf>).
Arabic, annual, federal governorates only (no Kurdistan), footer "All rights reserved".

**Kurdistan Region:** no open daily or monthly data on Erbil generation, supply
hours or demand exists online — only press statements. The KRG Ministry of
Electricity and KRSO websites block automated access (HTTP 403). The Runaki
24-hour supply programme may cause a structural break in Erbil household
consumption in 2024–2025 (rollout date not verified) — worth checking in Phase 02.

## 4. Selected datasets

| Role | Dataset | Score | Why | Status |
|---|---|---:|---|---|
| **Primary consumption** | Erbi-Red 2 (130 Erbil homes, daily) | 85 | The only measured household-level daily Erbil data; utility meters; CC BY 4.0 | held |
| Secondary (attributes only) | ESHED-38 survey attributes | 81 | Household characteristics for 38 of the same homes; never added as extra homes | held |
| External benchmark | EIA-930 ERCOT hourly demand | 76 | Public domain, hot climate, comes with the operator's own day-ahead forecast — a professional baseline judges can check | held |
| External benchmark | SEWA Sharjah 2020–2021 | 74 | Hot-arid Gulf demand with real weather and daily sheets, CC BY 4.0 — tests our pipeline where weather is trustworthy | held |
| **Primary weather** | ERA5-Land via Open-Meteo (`models=era5_land`, `timezone=Asia/Baghdad`) | 96 | 0.1° (~11 km) daily Tmax / Tmin / Tmean / humidity / dew point in local days, CC BY 4.0 | held |
| Fallback weather + solar | NASA POWER | 94 | Held, complete, CC BY 4.0; coarse ~55 km cell averaged at 333 m vs ~430 m for Erbil | held |
| Weather ground truth | NOAA GHCNh, Erbil International (IZI0000ORER) | 88 | Real hourly observations 2020–2026, CC0 — measures how far reanalysis is from reality | held |
| **Primary equipment series** | ETDataset (ETT) | 83 | The best open real transformer series: oil temperature + 6 load channels, 2 years, 15-min | held |
| Secondary equipment | Katser "Power Transformers FDD & RUL" | 76 | Largest labelled DGA time series (3,000 series), CC0 | not downloaded (Kaggle sign-in) |
| Showcase only | Babylon 8 DGA samples | 51 | Iraqi source, but 8 rows cannot train or evaluate a model | held |
| Context | EIA international, Iraq electricity (annual, 1980–2025) | 69 | Public domain national series | held |
| Context | Ministry of Electricity annual reports | 67 | Primary official federal source; all rights reserved, excludes Kurdistan | manual |
| Context | Ember (Iraq, yearly) | 66 | Cleanest licence (CC BY 4.0) | held |
| Context (local only) | COSIT workbooks (2015–2024) | 51 | Official, but excludes Kurdistan and states no terms | held |
| Map layer | geoBoundaries Iraq ADM1 (18 governorates) | 59 | CC0 polygons for a dashboard map | held |
| Context (local only) | IOM DTM Return Index, electricity-shortage ratings (2019–2024) | 47 | Perception survey, not kWh; all rights reserved | held |

Two high-relevance sources are **restricted**, not selected:
the Kaggle *Distributed Transformer Monitoring* set (closest match to the
GridGuard schema, but "Data files © Original Authors") and Iraq Energy Monitor
(terms above). Either becomes usable only with written permission.

Rejected with reasons in the CSV: Pecan Street (licence), IEA Data Browser
(licence conflict), Meteostat (unverified), GHCN-Daily (no Erbil station),
paywalled IEEE DataPort sets, and others.

## 5. Why international data does not represent Iraq

- **Opposite seasonality.** Gulf and Texas demand peaks with summer cooling;
  metered Erbil household demand peaks in winter, possibly because private
  generators carry summer cooling the meters do not record (a preprint's
  suggestion, untested here).
- **Supply cuts and generators.** No benchmark dataset has scheduled rationing
  or neighbourhood generators; Iraqi data does.
- **Scale.** Benchmarks are system- or emirate-level; ours is 130 homes.

So benchmarks are used only to show the **method** generalises (same pipeline,
same metrics) — never to fill Iraqi gaps or claim Iraqi accuracy.

## 6. Licence consequences for publishing (important before any push)

| Data in our repo | Can it go in a public repo? |
|---|---|
| Erbi-Red 2, ESHED-38, NASA POWER (CC BY 4.0) | Yes, with attribution |
| Transformer samples (CC BY-SA 4.0) | Yes, with attribution, same licence |
| geoBoundaries (CC0), EIA (U.S. public domain) | Yes |
| Iraq Energy Monitor extracts (`governorate_load_supply.csv`, `plant_generation.csv`) | **No** — terms forbid redistribution without written permission |
| IOM DTM survey files | **Unclear** — only an "all rights reserved" footer was found; treat as no |
| COSIT workbooks and extracts, KRSO table | **Unclear** — no licence found |
| ETT (once downloaded) | Original files yes; **modified copies no** (CC BY-ND) |

Recommendation: keep the repo **private**, or push a public version that
excludes the "No/Unclear" files.

## 7. Operating ranges captured for the synthetic sensor generator (Phase 06)

All from open secondary sources quoting the (paywalled) standards — check against
the standards themselves before hard-coding:

| Quantity | Value | Source status |
|---|---|---|
| IEC 60076-7 normal cyclic loading | top-oil 105 °C, hot-spot 120 °C | verified (Alliander docs) |
| IEC 60076-7 emergency | long-time 115 / 140 °C; short-time 115 / 160 °C | verified (numbers read from table) |
| IEC rated hot-spot | 98 °C (Kraft paper), 110 °C (upgraded paper); ageing doubles per +6 °C | verified |
| IEC normal ambient | −25 … +40 °C, hottest-month average ≤ 30 °C | verified — **Iraqi summers exceed this**, so derating applies |
| IEEE C57.91 long-time emergency | hot-spot 140 °C, top-oil 110 °C | verified (MDPI paper) |
| IEEE C57.104-2019 typical gas values (90th pct, O2/N2 ≤ 0.2) | H2 80, CH4 90, C2H6 90, C2H4 50, C2H2 1, CO 900, CO2 9000 ppm (age unknown) | verified (MDPI reproduction) |
| IEC 60599:2015 typical ranges | H2 50–150, CH4 30–130, C2H6 20–90, C2H4 60–280, C2H2 2–20, CO 400–600, CO2 3,800–14,000 ppm | verified (MDPI reproduction) |
| LV voltage | 230/400 V ±10% (IEC 60038) | Wikipedia only |
| Real Iraqi LV ranges | 200–240 V, 48–52 Hz, PF 0.5–0.9 "acceptable" (DPU-ALDOSKI authors, Duhok) | verified |
| Iraq nominal voltages, grid-code tolerances, frequency band | — | **not verified** (Grid Code only on Scribd) |

## 8. Download and usage instructions (approved and run 2026-12-01)

| # | File(s) | Source | Size | Use |
|---|---|---|---|---|
| 1 | Erbil daily weather 2020-01-01 → 2025-06-17 (JSON) | `https://archive-api.open-meteo.com/v1/archive?latitude=36.19&longitude=44.01&start_date=2020-01-01&end_date=2025-06-17&daily=temperature_2m_max,temperature_2m_min,temperature_2m_mean,relative_humidity_2m_mean,relative_humidity_2m_max,relative_humidity_2m_min,dew_point_2m_mean&timezone=Asia%2FBaghdad&models=era5_land` | ~0.2 MB | primary weather features |
| 2 | GHCNh Erbil yearly files 2020–2025 (PSV) | NOAA NCEI / AWS NODD, station IZI0000ORER | ~33 MB (≈5.5 MB per year) | reanalysis bias check |
| 3 | ETTh1, ETTh2, ETTm1, ETTm2 (CSV) | <https://github.com/zhouhaoyi/ETDataset> | not stated (≈17,520 / 70,080 rows per file) | GridGuard real sensor series |
| 4 | Power Transformers FDD & RUL | Kaggle `yuriykatser/power-transformers-fdd-and-rul` (needs a Kaggle account) | 33–84 MB (endpoints disagree) | labelled DGA trends |
| 5 | SEWA daily/hourly demand 2020–2021 (4 xlsx) | Mendeley `4rjc87zrd3/2` | not stated | external benchmark |
| 6 | EIA-930 ERCOT hourly demand + day-ahead forecast | <https://www.eia.gov/electricity/930-content/about.html> | depends on range | external benchmark |
| 7 | Ember Iraq yearly (CSV) | <https://ember-energy.org/countries-and-regions/iraq/> | small | national context |

Each download goes into `data/raw/<domain>/` through the snapshot manifest
(new rows, SHA-256, access date, licence), so provenance stays complete.
Attribution lines required: Open-Meteo link on any page showing its data; NASA
POWER project + data reference with access date; dataset DOIs for CC BY data.

### 8.1 Downloads completed (2026-12-01)

You approved all seven. `scripts/download_external.py` fetched 14 files
(151 MB = 144 MiB, summed from the manifest's byte counts) and recorded each in `data/raw/download_manifest.csv`
(URL, SHA-256, size, licence, access time). The 76 MB EIA workbook and the
16 MB Ember file sit in `data/raw/source_files/` (out of git, locked by hash).

| File(s) | Checked content |
|---|---|
| ERA5-Land Erbil (JSON) | 1,995 days, 2020-01-01 → 2025-06-17, no nulls; grid point 36.20 N 44.00 E, 434 m; Tmean −1.6 … 39.1 °C, highest Tmax 46.8 °C |
| GHCNh Erbil 2020–2025 (6 PSV) | 2024 file: 8,293 hourly reports, all 366 days, temperature −4 … 46 °C with 0% missing; 329 columns incl. quality codes |
| ETTh1/h2, ETTm1/m2 | 17,420 hourly / 69,680 15-min rows each, 2016-07-01 → 2018-06-26, no nulls (≈5 days short of the README's "2 years") |
| SEWA 2020–2021 (xlsx) | SHA-256 equals the publisher's; daily and hourly load sheets per year |
| EIA-930 ERCOT (xlsx) | hourly *and* daily sheets with demand **and** the operator's demand forecast |
| Ember yearly (CSV) | 104,169 rows, of which 425 for Iraq, 2000–2024 |

**Not downloaded:** the Katser DGA set — Kaggle requires a signed-in account.
Download it manually from
<https://www.kaggle.com/datasets/yuriykatser/power-transformers-fdd-and-rul>
if wanted; it will then be added to the manifest.

## 9. Not verified (stated honestly)

Iraq grid voltages / frequency band / grid-code tolerances; the actual contents
of the Costa Rica DGA set and the health-index set (no files opened);
station gap rates for GHCNh (measured later: `reports/phase02/data_audit_summary.md` §3 and `reports/phase12/airport_temperature_coverage.csv`); whether WMO Resolution 40 applies to GHCNh; the
origin of Erbi-Red 2's weather columns; KRSO table contents; Meteostat's providers.
(ETT contents and Ember's Iraq years were measured after download, §8.1.) Full list per lane in `dataset_sources.json`
(`lane_summaries.*.could_not_verify`).

## 10. Integration status

- **PERSON 03:** forecasting stays on Erbi-Red 2 (unchanged files). New for
  their models: (a) Erbil metered consumption peaks in winter, and summer use may be
  understated if private generators carry cooling, so temperature effects will look "wrong-signed" — that is the data, not a bug;
  (b) author-filled values may leak future information; (c) ERA5-Land is the
  recommended weather input once downloaded.
- **PERSON 02:** dashboard sources must show attribution (Open-Meteo link, NASA
  POWER, dataset DOIs). Iraq Energy Monitor figures may be shown only as
  citations of the Ministry reports, not as redistributed tables.

## 11. Next phase

**Phase 02 — Data audit** (`01_data_audit.ipynb`): locate the ~2% author-filled
values and the odd-decimal readings; zero runs and missing IDs; the
ESHED ↔ Erbil household mapping; a possible Runaki structural break; NASA POWER
vs ERA5-Land vs GHCNh comparison once downloads are approved.
