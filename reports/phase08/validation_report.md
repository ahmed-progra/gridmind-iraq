# Phase 08 — Data validation and QA

The rebuilt release passed **502 of 502 checks**, with zero failures and zero skips. This run includes the local ETT benchmark. The 490 dataset checks cover nine tables, and 12 checks compare files and metadata. Each result records the dataset, check, column, outcome and failure count. [Result rows](validation_results.csv) · [Machine-readable summary](data_quality_report.json) · [Full-suite verification record](../phase12/improvement_plan.md)

```powershell
.venv\Scripts\python.exe src\data_validation.py
```

## 1. Coverage by dataset

| Dataset | Rows | Checks passed | Source |
|---|---:|---:|---|
| `clean_household_daily` | 259,350 | 39 | Household meter archive |
| `clean_consumption` | 1,995 | 23 | Daily sum of household readings |
| `household_attributes` | 38 | 43 | Household survey |
| `clean_weather` | 1,995 | 45 | Modelled weather and station observations |
| `consumption_weather_daily` | 1,995 | 59 | Local-day join |
| `engineered_dataset` | 1,995 | 102 | Derived features |
| `forecasting_ready` | 1,904 | 96 | Forecasting table |
| `synthetic_sensor_data` | 87,840 | 51 | Simulated transformer-hours |
| `ett_hourly` | 34,840 | 32 | Two measured transformer series from China, local only |
| Cross-file | — | 12 | Consistency across outputs and raw weather coordinates |

A missing required table fails validation. When the optional ETT file is absent, the validator reports it as skipped. An unreadable ETT file fails. The reshaped ETT table stays local under its recorded licence. [Validator](../../src/data_validation.py) · [Sources](../../DATA_SOURCES.md)

## 2. Rule families

| Check | Count | Examples |
|---|---:|---|
| Columns | 18 | Expected columns present and additional columns identified |
| Data types | 10 | Local calendar dates, hourly timestamps and correct text/numeric types |
| Ranges | 159 | Values within declared plausibility limits for their units |
| Categories | 8 | Allowed split, status, severity and survey values |
| Missing values | 168 | Expected station gaps, survey coverage and leading feature warm-up |
| Duplicates | 9 | Unique daily, household-day and asset-hour keys |
| Continuity | 19 | Expected series count, first and last dates, interval and ordering |
| Provenance | 18 | Real and simulated tables retain their location and flag conventions |
| Integer values | 41 | Integral counts, flags, calendar fields and identifiers |
| Leakage | 2 | Model input tables exclude quality flags |
| Relations | 37 | Lag and baseline consistency, split dates, weather bounds, status thresholds, synthetic load/current relationships, household QA flags against their definitions, anomaly descriptions against labels, one shared ambient series |
| Row count | 1 | Survey contains 38 households |
| Cross-file | 12 | Household sum, daily QA counts, weather join, forecast inputs, schema, split config, sensor metadata, and three geographic checks |

The three geographic checks place the ERA5 grid cell, NASA point and GHCNh station 1.4, 0.0 and 6.8 km from the Erbil study point. The sensor metadata check compares row and label totals, status counts and asset IDs with the generated CSV. A range check identifies implausible values. It cannot detect every plausible transcription error or confirm a simulation reflects field conditions.

## 3. Findings carried into the release

- The source survey spells the window category `sigle` for two homes. The cleaner maps it to `single` and logs the correction. Energy readings are preserved.
- The producer and forecast schema now agree on the saved integer types for calendar fields. The validator also compares the forecasting path, row count, columns and units with their contracts.
- The household archive has records for all 130 homes on every day. It includes 471 zero readings and 3,212 readings flagged as possible fills. The 183,540 empty household survey-ID cells belong to the 92 homes outside the matching survey. The airport has nine days with zero reports, producing 36 missing daily station values.
- Generator v1.1 has 4,145 labelled asset-hours. Of those, 3,864 have normal threshold status, 135 warning and 146 alarm. A label records what the simulator injected. A status reflects a rule applied to the rounded channels. [Generation metadata](../../data/synthetic/sensors/generation_metadata.json)

Earlier audit findings and measured flag counts are available in the [Phase 02 report](../phase02/data_audit_summary.md) and [release summary](data_quality_report.json).

## 4. Fault injection and use

The test suite injects 20 named faults, including a duplicate key, wrong units, an invalid date, a future-looking lag, a fractional flag, an inconsistent current and a lost synthetic flag. Additional cases exercise missing files, missing keys, corrupted contracts and an unreadable optional file. [Validator tests](../../tests/test_data_validation.py)

Use `failures(validate("forecasting_ready", df))` for a complete release frame. The expected periods, grid and row counts belong to these delivered tables. A backend accepting partial batches needs its own coverage policy. The whole-release validator compares separate tables and metadata, while the pipeline input stage checks raw file fingerprints. PERSON 02 can use `overall_pass` for data health and keep the synthetic label visible on equipment displays. [Schema and proposed API records](../../DATA_SCHEMA.md) · [Owner guide](../phase12/owner_guide.md)

## 5. Phase completion report (master prompt §12)

| Part | Summary |
|---|---|
| 1. Phase status | **Completed.** All four Phase 08 deliverables exist: the [validator](../../src/data_validation.py), the [pipeline tests](../../tests/test_data_pipeline.py), this report and the [quality summary](data_quality_report.json). The release passes 502 of 502 checks (2026-12-05). |
| 2. Work performed | Wrote rules in 13 families for nine tables (§1, §2), 12 cross-file checks including three geographic ones, a machine-readable summary, and tests that inject 20 named faults (§4). |
| 3. Files created or modified | `src/data_validation.py`, `tests/test_data_validation.py`, `tests/test_data_pipeline.py`, `tests/test_pipeline_fixtures.py`, `reports/phase08/validation_report.md`, `reports/phase08/validation_results.csv`, `reports/phase08/data_quality_report.json`. |
| 4. Real results | 490 dataset checks and 12 cross-file checks pass, with zero failures and zero skips. Every injected fault is caught. The three test files hold 33, 7 and 3 passing tests (2026-12-05). |
| 5. Data quality findings | See §3: a survey spelling error corrected and logged, 471 zero readings and 3,212 possible-fill flags kept and flagged, 36 missing station values from nine days without reports, and 4,145 injected sensor hours, of which 3,864 have normal threshold status. |
| 6. Technical decisions | The validator checks whole release tables: a missing required table fails, while the optional, licence-restricted ETT table is skipped when absent. Provenance rules keep real and simulated data apart. Leakage rules keep quality flags out of model inputs. Ranges are plausibility limits for each unit. |
| 7. Remaining problems | A range check cannot catch a plausible but wrong value. Validating partial incoming batches belongs to PERSON 03's backend. The checks cannot show that the simulator matches field conditions. |
| 8. Next phase | Phase 09 documents the data and hands it to PERSON 02 and PERSON 03. |
| 9. Integration status | PERSON 02 can use `overall_pass` as the data-health badge and must keep the synthetic label on equipment views. PERSON 03 can run `failures(validate(name, df))` on any complete release table. |
