# GridMind Iraq — Data Schema & Contracts

How the delivered files are laid out, keyed and timed, and which machine-readable
contracts back them. Column-level detail: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).
Release-table checks are recorded per table and cross-file relationship. [Validation evidence](reports/phase08/validation_results.csv) · [Owner guide](reports/phase12/owner_guide.md)

## 1. Stable file paths

These paths are the contract with PERSON 02 and PERSON 03. A path changes only by
agreement, and the validator's `DATASETS` table is updated in the same commit.

| Name (in code) | Path | Key | Time axis |
|---|---|---|---|
| `clean_household_daily` | `data/processed/electricity/clean_household_daily.csv` | `date + household_id` | daily, 2020-01-01 → 2025-06-17 |
| `clean_consumption` | `data/processed/electricity/clean_consumption.csv` | `date` | daily, same period |
| `household_attributes` | `data/processed/electricity/household_attributes.csv` | `household_id` | none (survey) |
| `clean_weather` | `data/processed/weather/clean_weather.csv` | `date` | daily, same period |
| `consumption_weather_daily` | `data/processed/consumption_weather_daily.csv` | `date` | daily, same period |
| `engineered_dataset` | `data/processed/features/engineered_dataset.csv` | `date` | daily, same period |
| `forecasting_ready` | `data/processed/forecasting/forecasting_ready_dataset.csv` | `date` | daily, 2020-04-01 → 2025-06-17 |
| `synthetic_sensor_data` | `data/synthetic/sensors/synthetic_sensor_data.csv` | `timestamp + asset_id` | hourly, 2024 (10 assets) |
| `ett_hourly` *(local only)* | `data/processed/equipment/ett_hourly.csv` | `timestamp + asset_id` | hourly, 2016-07-01 → 2018-06-26 19:00 (2 assets) |

Machine-readable contracts:

| File | Describes |
|---|---|
| `data/processed/forecasting/forecasting_schema.json` | every column of `forecasting_ready`: role, dtype, unit, availability at forecast time |
| `data/processed/forecasting/temporal_split_config.json` | split boundaries, eligible days and the proposed final evaluation protocol |
| `reports/phase06/sensor_schema.json` | synthetic and ETT sensor columns, allowed values, limits |
| `data/data_dictionary.csv` | all 177 columns of all 9 datasets (description, unit, source, missing meaning) |
| `reports/phase08/data_quality_report.json` | latest validation summary and QA-flag counts per dataset |
| `data/output_manifest.csv` | SHA-256 of every output (line endings read as LF): the dataset version, written by `src/data_pipeline.py` |

The validator checks the forecasting CSV’s path, row count, column order, dtypes and unit assignments, and checks split boundaries and counts. Generation metadata also supplies each simulated asset’s assumed rating, power factor and sampled mean loading. [Sensor metadata](data/synthetic/sensors/generation_metadata.json)

## 2. File format

- CSV, UTF-8, comma-separated, header row and no index column. Readers must accept LF and CRLF. Windows rebuilds can write CRLF. Output fingerprints normalize CRLF to LF.
  Read with `pd.read_csv(path, encoding="utf-8-sig")`: this works whether or not
  a file starts with a byte-order mark. The reader accepts either encoding.
- Missing values are empty fields. Household-level `qa_*` flags use `True`/`False`. `qa_ghcnh_full_day` uses the same representation in the weather and joined daily CSVs. It means at least 18 nonmissing temperature reports that day. The forecast table’s `eval_exclude` and the equipment provenance and anomaly flags use integers `0`/`1`. Daily aggregate `qa_homes_*` fields count homes. [Distinct-hour coverage audit](reports/phase12/airport_temperature_coverage.csv)
- The daily target retains the delivered precision. The illustrative forecast JSON rounds kWh to one decimal. Sensor channels use the generator’s documented precision.
- Git never rewrites CSV bytes (`.gitattributes`: `*.csv -text`).

## 3. Time conventions

| Rule | Detail |
|---|---|
| Time zone | **Asia/Baghdad (UTC+3, no daylight saving)** for every Iraqi series. Timestamps are written without an offset. |
| `date` | `YYYY-MM-DD`, one local calendar day. A daily meter value is assumed to be the energy used during that day (00:00–24:00 local). The publisher says only that each value is "the difference between the readings of consecutive days"; it gives no reading time and does not say which of the two dates the difference carries. Same-day weather joins rest on this assumption. |
| `timestamp` | `YYYY-MM-DD HH:MM:SS`, the **start** of the hour (`13:00:00` = 13:00–13:59). |
| GHCNh | published in UTC; shifted +3 h before being grouped into local days |
| ERA5-Land | requested with `timezone=Asia/Baghdad`, so its days are already local |
| ETT | local time in China, as published (no conversion; benchmark only) |
| Order | daily files: by `date` (household file: `date`, then `household_id`); sensor files: by `asset_id`, then `timestamp`. Within each series, rows are in time order with no gaps (validated) |

For JSON exchange, preserve Iraqi daily dates as calendar strings. Attach `+03:00` to an Iraqi local hourly timestamp. ETT uses its own Chinese local time.

## 4. Target definition (WattWise)

| | |
|---|---|
| Target | `total_kwh`: the sum of `energy_kwh` over the 130 Erbil homes on day *t* |
| Unit | kWh per day (range 718–5,788 in the data) |
| Task | at the end of day *t−1*, forecast day *t* (horizon 1 day) |
| Allowed inputs | consumption up to *t−1*; the calendar of *t*; a weather **forecast** for *t* (`wx_*` same-day features) |
| Split | train 2020-04-01 → 2022-12-31 · validation 2023 · test 2024-01-01 → 2025-06-17 |
| Reserved final evaluation | **all days of the split** (test: all 534): `forecasting_dataset.scoring_rows(df, split)` |
| Future sensitivity comparisons | Each starts from all 534 days. One retains **530** using `scoring_rows(df, split, exclude_anomalous=True)`. The other retains **525** by omitting the nine days flagged by `forecasting_dataset.sensitivity_mask(df)`. |
| Reference | `baseline_mean7` (validation MAE 383.4 kWh, WAPE 13.6%); weather-free reference model: ridge on the 28 inputs of `forecasting_dataset.weather_free_features()`, validation MAE 358.0 kWh (`src/reference_forecast.py`) |
| Metrics | `forecasting_dataset.evaluate(y, p, reference=...)`: MAE, RMSE, MAPE, WAPE, skill |

Name mapping to the team prototype: its `sample_energy_kwh` (raw
`erbil_sample_daily.csv`) is the same series as `total_kwh`, equal within 10⁻⁶ kWh.

The delivered same-day weather columns are ERA5-Land reanalysis. Prediction at issue time requires an issued weather forecast. This completion used development dates for all forecast performance comparisons. An earlier audit evaluated a fitted reference and a naive baseline on the final period. [Evaluation protocol and matched benchmarks](reports/phase07/forecasting_data_report.md)

## 5. Proposed output contracts

These **proposals** share several forecast field names with the prototype’s `/v1/forecast` response. Before connecting a consumer, PERSON 03 must confirm evidence identifier mappings, null handling for missing actuals and intervals, and the additional baseline and coverage fields. The examples below describe the local handoff format.

**Forecast record** (one per target day; JSON object or CSV row):

| Field | Type | Meaning |
|---|---|---|
| `cutoff` | date | last day of data used (= `target` − 1 day) |
| `target` | date | the day being forecast |
| `forecast_kwh` | float | point forecast of `total_kwh` |
| `lower_kwh`, `upper_kwh` | float or null | interval bounds, if the model gives one |
| `nominal_coverage` | float or null | e.g. 0.90 for a 90% interval |
| `baseline_kwh` | float | `baseline_mean7` for the same day (always shown next to the forecast) |
| `actual_kwh` | float or null | `total_kwh` once known; null for future days |
| `model` | string | model name and version |
| `evidence_ids` | list of strings | datasets used, e.g. `["clean_consumption", "clean_weather"]` |

**Anomaly record** (GridGuard, one per asset-hour scored):

| Field | Type | Meaning |
|---|---|---|
| `timestamp`, `asset_id` | as in the sensor file | which reading |
| `anomaly_score` | float, 0–1 | model output |
| `is_anomaly` | 0/1 | model decision at the chosen threshold |
| `predicted_type` | string or null | one of the `anomaly_type` values, if the model classifies |
| `contributing_signals` | list of strings | e.g. `["oil_temp_c", "loading_pu"]`, for the explanation |
| `is_synthetic` | 0/1 | **copied from the input row; never dropped** |

## 6. Validating complete release tables

```python
import sys; sys.path.insert(0, "src")
from data_validation import validate, failures
problems = failures(validate("forecasting_ready", df))   # [] = valid
```

Each problem is a dict `{dataset, check, column, passed, n_bad, detail}`.
Spans and row counts refer to the delivered files. A backend ingesting partial batches needs a separate coverage policy. The [sensor schema](reports/phase06/sensor_schema.json) lists detector inputs, label exclusions, time partitions and the separately reserved assets.
