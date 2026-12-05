# Phase 02 — Data Audit Summary

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Source of every number:** [`notebooks/01_data_audit.ipynb`](../../notebooks/01_data_audit.ipynb)
(executed end to end; nothing in `data/raw/` was changed).
**Machine-readable outputs:** [data_quality_report.json](data_quality_report.json) ·
[dataset_schema.json](dataset_schema.json) ·
[eshed_to_erbil_mapping.csv](eshed_to_erbil_mapping.csv) · `figures/`

## 1. Phase status

**Completed.** All four master-prompt deliverables exist and were produced by
running the notebook. Phase 00/01 questions are answered below; two working
assumptions turned out to be wrong and are corrected here.

## 2. Erbil households — the forecasting data

| Check | Result |
|---|---|
| Size and shape | 259,350 rows = 130 homes × 1,995 days (2020-01-01 → 2025-06-17), exactly 130 rows every day |
| Missing values, duplicates | 0 missing cells, 0 duplicate rows, 0 duplicate (date, home) keys, 0 missing dates |
| Absent IDs | 19 of 1–149: 27, 36, 39, 49, 50, 55, 62, 64, 70, 80, 81, 99, 100, 102, 104, 105, 106, 131, 135 |
| Daily total file | equals the sum of the 130 homes on every date (max difference 3 × 10⁻¹² kWh — floating-point noise) |

**Zero readings — home-specific, cause unknown.** 471 zeros in 32 homes, forming
103 runs: 56 single days, and long runs of 12, 14, 14, 20, 33 and **186 days**. On
no day were more than 2 homes at zero, so the zeros are specific to single homes,
not area-wide outages.

*The 186-day run.*
- Home 38 (not one of the 38 ESHED survey homes) reads exactly 0 kWh on every
  day from **2023-05-22 to 2023-11-23**: 186 consecutive days.
- Outside the run it averages 19.5 kWh/day. On the three days before the run it
  reads 7.1, 0.0 and 0.2 kWh. Afterwards it resumes at 2.4 kWh, then 6–18
  kWh/day the following week.
- The run lies in the 2023 validation year. On those days the home adds nothing
  to the daily total, instead of roughly 19.5 kWh (≈0.7% of the 2023 mean of
  2,820 kWh/day).

**The cause is unknown.** An unoccupied house, a disconnected supply, a faulty or
replaced meter, or a gap in the publisher's processing would all produce the
same run of zeros. The publisher documents nothing about it, and **the readings
alone cannot establish that the house was vacant**, so this audit does not
claim it. *Decision for Phase 03:* keep the zeros unchanged; flag every zero
(`qa_zero`) and every run of 7+ zero days (`qa_zero_run_7plus`) without
assigning a cause.

*Corrected after Phase 11:* this paragraph first called these runs vacancies.
That was an assumption, not a finding.

**"Odd decimals" — CORRECTED: a meter-resolution effect, not smoothing.**
Phase 00 suspected that the 25.2% of readings that are not whole multiples of
0.01 kWh were multi-day readings spread across days. The audit rejects this:
none of them sit in runs of equal values, and **98.85% of all readings lie on a
0.002 kWh grid** (99.8–99.96% in 2021–2023). The data simply has 2 Wh resolution.
The target is therefore not artificially smoothed.

**Author-filled values — CORRECTED: the stated "~2%" cannot be located.** The
description says gaps were filled with the mean of the same weekday in the
previous and following week. Only **240 rows (0.09%)** match that rule
(±0.005 kWh, excluding trivially flat cases), spread evenly over the years.
The best remaining candidates are the **2,975 readings (1.15%) that are off the
0.002 kWh grid** — 4.2% of 2020 values, under 1.5% in later years. *Decision:*
flag both groups as `possibly_filled`; PERSON 03's lag-8 sensitivity check stays
recommended because filled values may carry next-week information.

**Unusually high values.** 497 rows (0.19%) in 74 homes exceed their own
Q3 + 3·IQR; the highest reading is 178.46 kWh/day (one row). Flagged, not removed.

**Behaviour of the daily total.**
- **Winter peak:** monthly mean 3,870 kWh/day in January vs 2,510 in July. Unmetered private
  generators carrying summer cooling are one possible explanation; the data
  contain no generator or supply-hours records to test it (Phase 04).
- **Weekly pattern:** Friday (Iraq's weekend) is highest at 3,281 vs ~3,040–3,110 on other days.
- **Long-term decline:** yearly mean 3,803 (2020) → 3,380 → 2,956 → 2,820 → 2,639 (2024).
  2025 (2,957) covers only January–June, which is winter-heavy, so it is not comparable.
  The decline (−31% in four years) is real in the data; its cause (tariffs, the
  Runaki 24-hour programme, solar, occupancy) is not known. Phase 04 must examine
  it — a model trained on 2020 alone would over-predict.

**ESHED-38 — confirmed duplicates.** Each of the 38 ESHED houses matches exactly
one Erbil home (all different, IDs 107–149), agreeing within 0.005 kWh on
65.7–85.1% of shared days, while the second-best home never matches more than
16 days. Mapping saved in `eshed_to_erbil_mapping.csv`, so ESHED's survey
attributes can be attached to those 38 homes without double counting.

## 3. Weather

| Source | Days in window | Missing | Mean-temperature error vs Erbil airport (1,828 days) |
|---|---:|---:|---|
| ERA5-Land (Open-Meteo) | 1,995 | 0 | bias −0.75 °C, MAE 1.03 °C, r 0.995 |
| NASA POWER | 1,995 | 0 | bias +0.11 °C, MAE 1.06 °C, r 0.992 |
| GHCNh airport (measured) | 1,986 with reports | 0.11% of hourly temps | reference; 1,828 days have ≥ 18 hourly reports |

- GHCNh times are UTC: after shifting to UTC+3, the coldest hour is 05:00 and the
  warmest 14:00 local — confirming the conversion. ERA5-Land daily maximum is
  0.58 °C below the airport on average (MAE 0.85 °C).
- Both model sources are close to the measured reference. ERA5-Land runs
  slightly cool, which fits its 434 m grid point being near the airport's 409 m.
  *Decision:* keep ERA5-Land as primary (local days, more variables), NASA POWER
  as fallback, GHCNh for validation.
- **Embedded "station" weather — confirmed unusable.** Only 735 distinct daily
  profiles; 99.6% of rows share their profile with another day. Level correlation
  with the airport is high (0.90–0.97) only because any annual cycle follows the
  seasons; **day-to-day changes do not correlate at all (−0.02 to 0.13)**, which
  real weather from the same city would. Minimum exceeds maximum on 455 pressure,
  20 temperature, 6 humidity, 10 wind and 4 gust rows.

**Consecutive missing periods (added 2026-12-05, from `clean_weather.csv`).**
Households and ERA5-Land have none: all 1,995 dates are present, with 130
household rows on every date and no missing ERA5 cell. GHCNh has no report on
9 days, in three runs: 2021-02-20 (1 day), **2023-11-26 → 2023-12-02 (7 days,
inside the 2023 validation year)** and 2025-03-21 (1 day). Days with fewer
than 18 reports total 167; the longest thin runs are 2023-11-25 → 12-03
(9 days) and 2025-03-19 → 04-08 (21 days). The reference forecast uses no
weather, so these gaps do not touch its score; the weather challenger reads
ERA5-Land, which has no gaps.

## 4. Equipment

**ETT (4 files):** 17,420 hourly / 69,680 15-minute rows each, no missing
timestamps, no duplicates, no missing cells. Oil temperature −4.2 … 58.9 °C (154
hourly readings below 0 °C in ETTh1 — plausible in a Chinese winter). Load
channels contain many negative values (e.g. 14,274 in ETTh1): their meaning and
units are undocumented, so they are treated as relative load signals, not kW.

**Transformer oil samples:** 8 samples, 5 fault classes (T3 ×3, T2 ×2, T1, PD,
arcing). Every sample exceeds at least one IEEE C57.104-2019 typical value
(rows 1 and 8 exceed four). **Rows 1 and 8 are near-duplicates** (log-distance
0.95 vs a median of 3.92 between pairs). Confirms: a showcase, not a training set.

## 5. Statistics and benchmarks

No duplicate keys in any statistics table (governorate load/supply, plant
generation, distribution balances, sector indicators, EIA trends, IOM survey).
Missing-cell shares of 12–20% come from columns that are empty by design
(`metric_2`, `note`, `quality_flag`). The EIA-930 ERCOT daily sheet covers
2015-07-01 → 2026-11-30 (4,171 days; 4 missing demand values, 6 missing forecasts).

**ESHED household profiles (added 2026-12-05; missed by the original audit).**
38 rows × 11 columns (10 integer, 1 text), 0.005 MB, no missing cells, no
duplicate rows. The only text column, `window_type`, holds `single` 31,
`double` 5 and the misspelling `sigle` 2; cleaning maps `sigle` to `single`
(found by the Phase 08 validator).

**Scope of the context statistics.** The audit checks keys and missing cells
for these tables only. They feed no delivered table (DATA_HANDOFF.md), so
memory use, descriptive statistics and dataset_schema entries were not
produced for them. The Phase 00 promise of "annual national and governorate
statistics with units" for PERSON 02 is therefore **not** delivered as a table.
Their sources and licences are in DATA_SOURCES.md.

## 6. Quality scores

Method: each component is a measured share (completeness, uniqueness, validity
rules, consistency of expected timestamps, trust = share of records not flagged
suspect, provenance), averaged × 100. Provenance is a judged rubric, not a
measurement. The JSON lists every component definition, each dataset's
component set (`components_used`) and the validity rules. Corrected
2026-12-05: station validity now covers all five min/max pairs (471 rows
violate one), GHCNh validity counts present values only, and the oil samples'
provenance is 0.75 because the authors describe them as prepared samples.

| Dataset | Score | Main deduction |
|---|---:|---|
| Erbil households | 95.8 | provenance 0.75 (no data article; fill rule not reproducible) |
| ERA5-Land / NASA POWER | 100 / 100 | — (scores measure data integrity, not accuracy; accuracy is §3) |
| GHCNh airport | 91.6 | 8.4% of days with < 18 hourly reports; 9 days with no report (gap runs in §3) |
| ETT (each file) | 95.0 | provenance 0.75 (undocumented load channels) |
| Transformer oil samples | 87.5 | provenance 0.75 ("samples prepared for training"; measured vs prepared not stated); only 8 rows |
| **Embedded station weather** | **44.2** | trust 0.005, provenance 0, validity 0.765 (min > max on 471 days in at least one of five pairs) |

A high score means "internally clean", not "fit for purpose": the 8 oil samples
score 87.5 and still cannot train a model.

## 7. Decisions carried into Phase 03 (cleaning)

1. Keep all household rows; add flags `zero_run_7plus` (cause not assigned), `possibly_filled`
   (rule match or off-grid), `iqr3_high`. Remove nothing.
2. Drop the embedded station columns and `weather_variant` from processed data.
3. Weather inputs: ERA5-Land (primary), NASA POWER (fallback), GHCNh (validation only).
4. Attach ESHED attributes to the 38 mapped homes via `eshed_to_erbil_mapping.csv`.
5. Treat 2025 as a partial year in any yearly comparison.

## 8. Integration status

- **PERSON 03:** the target (daily total of 130 homes) is clean and complete. Two
  facts for modelling: a ~31% downward trend from 2020 to 2024, and a winter
  (not summer) peak. `dataset_schema.json` documents columns, units and keys.
- **PERSON 02:** units and descriptions for every core dataset are in
  `dataset_schema.json`; quality scores can feed a data-quality panel.

## 9. Next phase

**Phase 03 — cleaning and preprocessing:** a reproducible `data_cleaning.py`
producing `data/processed/` files with the flags above, the weather join on local
dates (row counts checked before and after), and `cleaning_report.md`.
