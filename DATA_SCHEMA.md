# GridMind Iraq — Data Schema & Contracts

How the delivered files are laid out, keyed and timed, and which machine-readable
contracts back them. Column-level detail: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).
Every rule below is enforced by `src/data_validation.py` (441 checks).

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
| `data/processed/forecasting/temporal_split_config.json` | split boundaries, scored days, the evaluation protocol |
| `reports/phase06/sensor_schema.json` | synthetic and ETT sensor columns, allowed values, limits |
| `data/data_dictionary.csv` | all 177 columns of all 9 datasets (description, unit, source, missing meaning) |
| `reports/phase08/data_quality_report.json` | latest validation summary and QA-flag counts per dataset |
| `data/output_manifest.csv` | SHA-256 of every output (line endings read as LF): the dataset version, written by `src/data_pipeline.py` |

The validator checks that the first two match the CSV exactly.

## 2. File format

- CSV, UTF-8, comma-separated, header row, LF line endings, no index column.
  Read with `pd.read_csv(path, encoding="utf-8-sig")`: this works whether or not
  a file starts with a byte-order mark. Raw source CSVs do; processed files do not.
- Missing values are empty fields. Booleans are `True`/`False` in the
  household file and `0`/`1` everywhere else.
- Numbers are stored at full float precision, not rounded. Round only for display.
- Git never rewrites CSV bytes (`.gitattributes`: `*.csv -text`).

## 3. Time conventions

| Rule | Detail |
|---|---|
| Time zone | **Asia/Baghdad (UTC+3, no daylight saving)** for every Iraqi series. Timestamps are written without an offset. |
| `date` | `YYYY-MM-DD`, one local calendar day. A daily meter value is the energy used during that day. |
| `timestamp` | `YYYY-MM-DD HH:MM:SS`, the **start** of the hour (`13:00:00` = 13:00–13:59). |
| GHCNh | published in UTC; shifted +3 h before being grouped into local days |
| ERA5-Land | requested with `timezone=Asia/Baghdad`, so its days are already local |
| ETT | local time in China, as published (no conversion; benchmark only) |
| Order | daily files: by `date` (household file: `date`, then `household_id`); sensor files: by `asset_id`, then `timestamp`. Within each series, rows are in time order with no gaps (validated) |

## 4. Target definition (WattWise)

| | |
|---|---|
| Target | `total_kwh`: the sum of `energy_kwh` over the 130 Erbil homes on day *t* |
| Unit | kWh per day (range 718–5,788 in the data) |
| Task | at the end of day *t−1*, forecast day *t* (horizon 1 day) |
| Allowed inputs | consumption up to *t−1*; the calendar of *t*; a weather **forecast** for *t* (`wx_*` same-day features) |
| Split | train 2020-04-01 → 2022-12-31 · validation 2023 · test 2024-01-01 → 2025-06-17 |
| Primary score | **all days of the split** (test: all 534): `forecasting_dataset.scoring_rows(df, split)` |
| Secondary scores | without the 4 anomalous final days (`eval_exclude == 1`): `scoring_rows(df, split, exclude_anomalous=True)` (test: 530 days); without the days `forecasting_dataset.sensitivity_mask(df)` flags (9 test days with many readings flagged as possible fills; `DATA_HANDOFF.md` §3, item 3) |
| Reference | `baseline_mean7` (validation MAE 383.4 kWh, WAPE 13.6%); weather-free reference model: ridge on the 28 inputs of `forecasting_dataset.weather_free_features()`, validation MAE 358.0 kWh (`src/reference_forecast.py`) |
| Metrics | `forecasting_dataset.evaluate(y, p, reference=...)`: MAE, RMSE, MAPE, WAPE, skill |

Name mapping to the team prototype: its `sample_energy_kwh` (raw
`erbil_sample_daily.csv`) is the same series as `total_kwh`, equal within 10⁻⁶ kWh.

## 5. Proposed output contracts

These are **proposals**, to be confirmed with PERSON 03. The field names follow
the prototype's `/v1/forecast` response so the two stay compatible.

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

## 6. Validating your own inputs

```python
import sys; sys.path.insert(0, "src")
from data_validation import validate, failures
problems = failures(validate("forecasting_ready", df))   # [] = valid
```

Each problem is a dict `{dataset, check, column, passed, n_bad, detail}`.
Note: spans and row counts are those of the delivered files. For a longer
extract, update `span` in `DATASETS`.
