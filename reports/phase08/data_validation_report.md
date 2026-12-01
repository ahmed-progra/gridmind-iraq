# Phase 08 — Data Validation & QA Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Code:** [`src/data_validation.py`](../../src/data_validation.py) ·
**Tests:** [`tests/test_data_validation.py`](../../tests/test_data_validation.py) ·
**Results:** [`validation_results.csv`](validation_results.csv) (one row per check) ·
[`data_quality_report.json`](data_quality_report.json) (summary and QA-flag counts per dataset)

```powershell
.venv\Scripts\python src\data_validation.py   # exit code 0 = all pass, 1 = something failed
```

## 1. Phase status

**Completed.** Every dataset this project outputs is now checked by one reusable
rule set: **441 checks over 9 datasets plus 8 cross-dataset checks, all passing**.
The validator found **two real defects**, both now fixed (§4). The test suite
(104 passed, 1 skipped) also shows that the validator *fails* on 13 kinds of
injected faults. This matters: a validator that never fails proves nothing.

## 2. What is validated

| Dataset | Rows | Checks | Provenance | Result |
|---|---:|---:|---|---|
| `clean_household_daily` | 259,350 | 28 | real (measured) | pass |
| `clean_consumption` | 1,995 | 19 | real | pass |
| `household_attributes` | 38 | 32 | real (survey) | pass *(after fix)* |
| `clean_weather` | 1,995 | 42 | real (modelled + station) | pass |
| `consumption_weather_daily` | 1,995 | 52 | real | pass |
| `engineered_dataset` | 1,995 | 97 | real, derived | pass |
| `forecasting_ready` | 1,904 | 90 | real, derived | pass *(after fix)* |
| `synthetic_sensor_data` | 87,840 | 43 | **synthetic** | pass |
| `ett_hourly` | 34,840 | 30 | real (China, CC BY-ND, local only) | pass |
| cross-dataset | — | 8 | — | pass |

`ett_hourly` is git-ignored because of its licence. On a machine that does not
have it, the validator reports it as **skipped**, not as passed.

## 3. The rules, and why each one exists

| Check (count) | Rule | What it catches |
|---|---|---|
| `columns` (18) | the exact expected columns: required present, nothing unexpected | a renamed or dropped column breaking PERSON 03's loader |
| `dtype` (10) | dates parse; numeric columns are numeric; text is text | `"12.5"` stored as text, broken dates |
| `range` (159) | each numeric column has a **physical/plausible range keyed by its unit suffix** (`_kwh`, `_c`, `_pct`, `_v`, `_hz` …) | wrong units (Wh vs kWh, Kelvin vs °C), sensor glitches, sign errors |
| `category` (8) | label columns only take listed values | typos, case changes (`ALARM` vs `alarm`) |
| `missing` (168) | no gaps, except declared ones: GHCNh station days with 0 reports; lag/rolling features only during the leading warm-up | silent NaNs that crash or bias a model |
| `duplicates` (9) | the key (`date`, `date+household`, `timestamp+asset`) is unique | double-loaded days inflating totals |
| `continuity` (19) | one row per day/hour **in order**, the declared first/last time, the right number of series (130 homes, 10 assets) | missing days, shuffled rows, truncated files |
| `provenance` (18) | synthetic data has `is_synthetic = 1` and lives under `data/synthetic/`; real data has no `is_synthetic = 1` row and lives elsewhere | synthetic rows being mistaken for real measurements |
| `leakage` (2) | no `qa_*` column in a model-input table | QA flags leaking into features |
| `relation` (21) | consistency inside a row or series, e.g. `tmin ≤ tmean ≤ tmax`, hot spot ≥ top oil, `anomaly_label = 1 ⇔ anomaly_type ≠ none`, `lag_1` = previous day's total, splits in time order, `eval_exclude` exactly on the 4 anomalous days | impossible combinations, look-ahead features |
| `rows` (1) | household attributes = 38 homes | a bad join |
| `cross` (8) | household sum = daily total (±0.01 kWh); the joined table = its two inputs; forecasting rows = engineered rows; forecasting dtypes = `forecasting_schema.json`; split boundaries and counts = `temporal_split_config.json` | outputs drifting apart, or out of step with their documented contract |
| geography (3 of the 8 cross checks) | the ERA5 grid cell, NASA POWER point and GHCNh station are each within 25 km of Erbil (36.19 N 44.01 E): 1.4 / 0.0 / 6.8 km | weather pulled for the wrong place |

**Every numeric column must match a unit rule, or the check `rule` fails.** A new
column cannot slip through without someone deciding its valid range.

The ranges are **physical or plausibility limits, not the observed min/max.**
For example, air temperature is allowed −30…60 °C (Iraq's record is 53.9 °C),
and a single home is allowed 0…500 kWh/day. Observed limits would fail on the first
hot summer; physical limits only fail on data that cannot be right.

## 4. Data quality findings (real results)

1. **Survey label typo — fixed.** `household_attributes.window_type` had the
   value `sigle` for 2 homes (Erbil IDs 119 and 120). It comes from the raw ESHED
   survey file, which is left as published. `cleaning_pipeline.py` now maps it to
   `single` and records the correction in `cleaning_log.json`
   (`label_corrections: 2`). The Phase 03 report carries a note. No energy reading changed.
2. **Schema type mismatch — fixed.** `forecasting_schema.json` declared
   `day_of_week` as `int32` (its type in memory), but anyone reading the CSV gets
   `int64`. `feature_engineering.py` now stores `day_of_week` and `month` as
   `int64`. The schema now matches the file, and the CSV bytes did not change.
3. **Report count corrected.** The Phase 05 report said "40 features";
   the code and the feature dictionary contain **39** (32 retained). Text fixed.
4. **Everything else held**, including:
   - 130 homes on every day;
   - household sum = daily total within 5×10⁻⁷ kWh;
   - ERA5 and GHCNh temperature and humidity orderings are always consistent;
   - GHCNh is missing only on the 9 days with zero station reports;
   - every synthetic row is labelled, and labels, types and severities agree;
   - both ETT series are complete hourly from 2016-07-01 to 2018-06-26 19:00.

## 5. Decisions

- **One file, rule tables, no framework.** pandas and fnmatch cover everything
  needed. A validation library (Great Expectations, pandera) would add a
  dependency and its own learning curve for ~250 lines of rules.
- **Pass/fail only, no "warning" level.** Known data issues (possible smoothing,
  zero readings, the anomalous last 4 days) are already *flagged in the data* by
  `qa_*` columns and `eval_exclude`. The validator checks that the flags are
  present and consistent; it does not re-judge them.
- **Contracts are checked against their JSON files.** The schema and split
  config are the documents PERSON 03 reads, so they must match the CSVs.

## 6. Remaining limits (honest)

- **Plausibility is not correctness.** A wrong value inside its physical range
  (e.g. a home reading 30 instead of 13 kWh) passes. The Phase 03 `qa_iqr3_high`
  and `qa_possibly_filled` flags cover part of that; the rest is EDA judgement.
- **Spans and row counts are fixed to the delivered files.** To validate a newer
  extract (e.g. data after 2025-06-17), update `span` in `DATASETS`.
- **Raw-data immutability is checked by `tests/test_raw_manifest.py`** (SHA-256),
  not by this validator.
- Metadata JSON files (`generation_metadata.json`, `cleaning_log.json`) are not
  validated, apart from the two contracts above.

## 7. Integration status

- **PERSON 03 (models, backend):**
  - run `python src/data_validation.py` after any rebuild; a non-zero exit code
    means: do not train or serve.
  - In the backend, `failures(validate("forecasting_ready", df))` returns `[]` for
    a valid frame. Any other result names the dataset, check, column, number of bad
    rows and the rule, ready to log or return as an API error.
- **PERSON 02 (frontend):**
  - category values are now guaranteed. Dashboard filters can hard-code
    `status ∈ {normal, warning, alarm}`, `severity ∈ {none, low, medium, high}` and
    `window_type ∈ {single, double}`.
  - Synthetic data is guaranteed to carry `is_synthetic = 1`, so the UI can always
    show a "synthetic" badge.

## 8. Next phase

**Phase 09 — Documentation & handoff:**
- a data dictionary for every output;
- a handoff guide for PERSON 02 and PERSON 03 (what to load, which columns, which caveats);
- a limitations page that the competition demo can cite.

*Updated in Phase 09: geographic consistency checks (the master prompt's Phase 08 list)
and `data_quality_report.json` added; total now 441 checks.*
