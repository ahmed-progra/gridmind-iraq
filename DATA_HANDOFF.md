# GridMind Iraq — Data Handoff (PERSON 01 → PERSON 02 & PERSON 03)

What to load, what it means, how to label it, and what it cannot tell you.
Companion documents:
- [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md): every column;
- [`DATA_SCHEMA.md`](DATA_SCHEMA.md): paths, keys, time rules, contracts;
- [`DATA_SOURCES.md`](DATA_SOURCES.md): origin and licences.

## 0. Quick start

```powershell
.venv\Scripts\python src\data_pipeline.py        # rebuild + validate everything; must exit 0 before you train, serve or chart
```

```python
import sys; sys.path.insert(0, "src")
from data_pipeline import load
from forecasting_dataset import scoring_rows, evaluate, TARGET
df = load("forecasting_ready")                     # dates parsed
val = scoring_rows(df, "validation")
print(evaluate(val[TARGET], val.baseline_mean7))   # MAE 383.4 kWh, WAPE 13.59 %
```

## 1. For PERSON 03 — models, backend, agent

### 1.1 Which file for which job

| Job | Load | Notes |
|---|---|---|
| Train / compare WattWise models | `forecasting_ready_dataset.csv` | 32 features (28 of them weather-free), 3 baselines, `split`, `eval_exclude`; no gaps, no NaN |
| Try other features | `engineered_dataset.csv` (all 39) or `consumption_weather_daily.csv` (raw daily inputs) | keep the rule: day *t* features use days ≤ *t−1* only |
| Household drill-down / segmentation | `clean_household_daily.csv` + `household_attributes.csv` | survey attributes exist for 38 of 130 homes only |
| GridGuard development | `synthetic_sensor_data.csv` | **synthetic**; `anomaly_label` is ground truth, `status` is only a threshold rule |
| GridGuard reality check | `ett_hourly.csv` (local only, CC BY-ND) | real oil temperature + loads from China; no anomaly labels |

### 1.2 Target, features, splits

- **Target:** `total_kwh` = daily kWh of 130 Erbil homes; forecast day *t* at the
  end of day *t−1*. Full definition: `DATA_SCHEMA.md` §4.
- **Feature schema:** `forecasting_schema.json` gives role, unit, and
  `available_at_forecast` for each column.
- **Weather-free by default.** The 4 `wx_*` same-day features need a weather
  **forecast** in production. Without them, 28 inputs remain
  (`forecasting_dataset.weather_free_features()`). A ridge model on these 28,
  fitted on train and scored on the 2023 validation year (365 days), gives:

  | Inputs | MAE | RMSE | MAPE | WAPE | Skill vs `baseline_mean7` |
  |---|---:|---:|---:|---:|---:|
  | **28 weather-free** | **358.0 kWh** | 457.7 | 13.95% | 12.69% | **+6.6%** |
  | 32 (with same-day weather) | 357.3 kWh | 455.5 | 14.08% | 12.67% | +6.8% |
  | `baseline_mean7` (mean of the last 7 days) | 383.4 kWh | 490.7 | 14.57% | 13.59% | 0% |

  Weather buys 0.6 kWh of MAE and costs a dependency on a weather forecast, so
  the 28-input set is the recommended default.
- **QA flags are never features.** They look at future days (the validator
  enforces this for the model-input tables).
- **Protocol:** `temporal_split_config.json`:
  1. select on validation (365 days);
  2. refit the chosen setup on train + validation;
  3. **primary score: all 534 test days** (2024-01-01 → 2025-06-17), scored
     once: `scoring_rows(df, "test")`;
  4. secondary scores: the 530 days without the 4 anomalous final days
     (`scoring_rows(df, "test", exclude_anomalous=True)`), and the 525 days
     without the 9 days `forecasting_dataset.sensitivity_mask(df)` flags
     (§3, item 3);
  5. also a monthly expanding-window test.
  Always report `skill_vs_reference_pct` against `baseline_mean7`.
- **Level shift:** the train mean (3,284 kWh) is 14% above validation
  (2,820 kWh). Models must follow the recent level.

### 1.3 Validation results

441 checks, 0 failed: `reports/phase08/data_quality_report.json` (summary) and
`validation_results.csv` (each check). Use the validator in the backend on any
incoming frame (`DATA_SCHEMA.md` §6).

### 1.4 Expected input and output formats

- **Inputs:** CSV as delivered (`DATA_SCHEMA.md` §2–3). Dates are local
  Asia/Baghdad; hourly timestamps mark the start of the hour.
- **Outputs (proposed):** the forecast and anomaly records in `DATA_SCHEMA.md`
  §5. Forecast field names match the prototype's `/v1/forecast` (`cutoff`,
  `target`, `forecast_kwh`, `lower_kwh`, `upper_kwh`, `model`, `evidence_ids`),
  plus `baseline_kwh` and `actual_kwh`.

### 1.5 Data behind each agent tool (master prompt §7)

| Agent tool | Data source | Key fields |
|---|---|---|
| `get_energy_consumption()` | `clean_consumption.csv` | `date`, `total_kwh`, `homes` |
| `get_historical_consumption()` | `clean_consumption.csv`; `clean_household_daily.csv` for one home | `date`, `household_id`, `energy_kwh` |
| `predict_energy_demand()` | model trained on `forecasting_ready_dataset.csv` | forecast record (`DATA_SCHEMA.md` §5). It predicts **consumption** of 130 homes, not grid demand |
| `get_equipment_readings()` | `synthetic_sensor_data.csv` | `timestamp`, `asset_id`, sensor columns, **`is_synthetic`** |
| `detect_anomaly()` | GridGuard model on the sensor file | anomaly record |
| `get_active_alerts()` | anomaly records + `status` | must say "synthetic" for synthetic assets |
| `analyze_correlated_events()` | forecast + anomaly records joined on date | sensors cover 2024, consumption 2020–mid-2025: overlap is **2024 only** |
| `get_equipment_information()` | `reports/phase06/sensor_schema.json`, `generation_metadata.json` | rating 250 kVA (assumed), limits |
| `generate_energy_report()` | any of the above + `data/data_dictionary.csv` | units and descriptions for the text |
| `create_maintenance_ticket()` | no data dependency | — |

### 1.6 Reference forecast: one record to check end to end

`src/reference_forecast.py` is a transparent yardstick, not the final WattWise
model. It runs ridge on the 28 weather-free inputs. For a target day it fits on
every earlier day of the forecasting table and nothing from that day onward.
Run it from the repository root:

```powershell
.venv\Scripts\python src\reference_forecast.py --target 2024-01-01
```

Expected output, exactly:

```json
{
 "cutoff": "2023-12-31",
 "target": "2024-01-01",
 "forecast_kwh": 3269.0,
 "lower_kwh": null,
 "upper_kwh": null,
 "nominal_coverage": null,
 "baseline_kwh": 3393.8,
 "actual_kwh": 2836.8,
 "model": "reference ridge, 28 weather-free inputs (src/reference_forecast.py)",
 "evidence_ids": [
  "forecasting_ready"
 ]
}
```

- **How it was produced:** the model learned from the 1,370 days from
  2020-04-01 to 2023-12-31 (train + validation). This is exactly the
  information available at the end of 2023-12-31.
- **Errors (actual − forecast):** the model −432.2 kWh, the 7-day baseline
  −557.0 kWh. Both over-forecast this day; the model less so.
- **Guaranteed by tests:** `tests/test_reference_forecast.py` reproduces this
  exact record. It also adds 25 to every weather value of 2024-01-01 and shows
  the forecast does not change, while the 32-feature table's `wx_tmean_c` does.
- **For PERSON 02:** load this record into the dashboard and check the figures
  in §2.4.

### 1.7 Prototype notes (read-only review of `ahmed-progra/gridmind-iraq`)

- **Weather.** Its released models (`selected` and `learned` in
  `data/forecast_config.json`) are ridge regressions **without weather**. Its
  code can add weather, but only from the `erbil-station` columns of
  `erbil.xlsx`. The Phase 02 audit rejected these: their origin is unknown, 726
  of 735 daily profiles repeat across years, and minimum exceeds maximum on 455
  pressure rows. **If weather is ever enabled,** use `clean_weather.csv`
  (ERA5-Land) instead.
- **Same test dates, different training cutoff.** Its holdout scores the same
  534 days as our primary score (2024-01-01 → 2025-06-17, including the 4
  anomalous final days). But the two models learn from different information:

  | | Prototype (`monthly_refit`, its production arm) | Prototype (`frozen_2022`) | Our protocol |
  |---|---|---|---|
  | Training labels end | 8 days before the 1st of the target's month (a label counts only once it is 8 days old) | 2022-12-31 | 2023-12-31 (fit once on train + validation) |
  | Example: target 2024-01-01 | 2023-12-24 | 2022-12-31 | 2023-12-31 |
  | Example: target 2025-06-17 | 2025-05-24 | 2022-12-31 | 2023-12-31 |
  | Training starts | 2020-02-05 | 2020-02-05 | 2020-04-01 |

  **Matching dates alone does not make the comparison fair.** By mid-2025 the
  monthly refit has seen about 17 more months of data than a model fitted once
  at the end of 2023. That alone can decide which one scores better.

  For a fair comparison, give both models the same information cutoff for
  every target day. Either run our model with the prototype's rule (refit each
  month on labels up to 8 days before the month starts, as in our
  expanding-window test), or freeze both at the same date. Report the training
  cutoff next to every score. The reference forecast (§1.6) uses yet another
  rule: every day up to *t−1*, with no 8-day wait.
- Its 5 shared CSVs were never modified by this work (hash-checked).

## 2. For PERSON 02 — dashboard

### 2.1 Always show these labels

- Consumption: **"130 households in Erbil, daily (kWh)"**. Never "Iraq", "Erbil
  city" or "demand".
- Sensors: a visible **SYNTHETIC** badge on every chart and table built from
  `synthetic_sensor_data.csv` (`is_synthetic = 1`).
- Weather: an Open-Meteo link where ERA5-Land data are shown (licence condition).
  Full attribution text: `DATA_SOURCES.md` §4.

### 2.2 KPI and metric definitions

| KPI | Definition | Unit | Reference value (real data) |
|---|---|---|---|
| Daily consumption | `total_kwh` of the day | kWh/day | 2024 mean 2,639 |
| Average per home | `total_kwh / homes` | kWh/home/day | 2024: 20.3 |
| 7-day average | mean of the last 7 days (= `baseline_mean7` of the next day) | kWh/day | — |
| Change vs last week | (7-day avg − previous 7-day avg) / previous × 100 | % | — |
| Change between full years | mean daily `total_kwh` of a full calendar year vs an earlier full year (2025 has only Jan–Jun, so it is not compared) | % | 2020 → 2024: −30.6% (3,803 → 2,639 kWh/day) |
| Winter/summer ratio | mean of Jan, Feb and Dec ÷ mean of Jun–Aug, same calendar year | ratio | 1.20 (2020) → 1.64 (2024) |
| Friday effect | Friday mean vs other days | % | ≈ +7% in 2020–2024, ≈ 0 in 2025 |
| Forecast error | MAE = mean \|actual − forecast\|; WAPE = Σ\|error\| / Σ actual × 100 | kWh, % | on 2023: baseline MAE 383.4 (WAPE 13.6%); 28-input reference 358.0 (12.7%) |
| Forecast skill | 1 − MAE(model) / MAE(`baseline_mean7`) | % | > 0 means the model beats the simple rule |
| Anomalous hours (synthetic) | share of rows with `anomaly_label = 1` | % | 4.72% |
| Alarms / warnings (synthetic) | rows with `status = alarm` / `warning` | count | 163 / 1,844 in 2024 |
| Overload hours (synthetic) | rows with `loading_pu > 1.0` | count | — |

Compute every KPI from the files. Do not copy the reference values, which
describe the delivered period only. Use `forecasting_dataset.evaluate` for error
metrics, so the dashboard and the model reports agree.

### 2.3 Historical periods available

| Data | Period | Frequency |
|---|---|---|
| Household and total consumption | 2020-01-01 → 2025-06-17 (1,995 days) | daily |
| Weather (ERA5-Land, NASA POWER, GHCNh) | same | daily |
| Forecasting table | 2020-04-01 → 2025-06-17 (first 91 days are warm-up) | daily |
| Synthetic transformer sensors | 2024-01-01 00:00 → 2024-12-31 23:00, 10 assets | hourly |
| ETT benchmark (local only) | 2016-07-01 → 2018-06-26, 2 assets | hourly |

### 2.4 Forecast output structure

Use the forecast record in `DATA_SCHEMA.md` §5. Actual-vs-predicted charts should
plot `actual_kwh`, `forecast_kwh`, the interval (if present) **and
`baseline_kwh`**, so viewers can see whether the model adds value.

**Verification record.** Load the record from §1.6 (target 2024-01-01). The
dashboard is correct when it shows, for **1 January 2024**:

| Shown value | Expected |
|---|---|
| Actual | 2,836.8 kWh |
| Forecast (reference model) | 3,269.0 kWh |
| Baseline (mean of last 7 days) | 3,393.8 kWh |
| Error, actual − forecast | −432.2 kWh |
| Forecast issued with data up to | 31 December 2023 |
| Interval | none (no band drawn) |
| Label | "130 households in Erbil, daily (kWh)" |

The actual and baseline must also match `forecasting_ready_dataset.csv`
(`total_kwh` 2836.803, `baseline_mean7` 3393.846 on 2024-01-01).

### 2.5 Data quality indicators to display

| Indicator | Column / file | Meaning for the user |
|---|---|---|
| Homes reporting | `clean_consumption.homes` | always 130; anything else means incomplete data |
| Possibly filled readings | `qa_homes_possibly_filled` (0–33 homes per day) | homes whose reading is **flagged** as a possible fill (off the 0.002 kWh meter grid, or matching the publisher's fill rule); suspected, not confirmed |
| Zero readings | `qa_homes_zero` | homes reading exactly 0 kWh that day; cause unknown (vacancy, disconnection and meter faults look the same in the data) |
| Unusually high homes | `qa_homes_iqr3_high` | outlier readings in the day's total |
| Anomalous final days | `eval_exclude = 1` (2025-06-14 → 06-17) | likely incomplete final readings; mark them on charts (they count in the primary test score) |
| Weather station coverage | `ghcnh_reports`, `qa_ghcnh_full_day` | < 18 reports: station max/min unreliable |
| Validation status | `reports/phase08/data_quality_report.json` → `overall_pass` | green/red data-health badge |

## 3. Known limitations

**Do not hide these in the demo.**

1. **Small, local sample.** The target is 130 homes in Erbil. It does not
   represent Iraq, other governorates, or grid-level demand.
2. **Metered ≠ needed.** Summer use is low because cooling partly runs on
   private generators and supply is rationed. The data show grid consumption,
   not true demand.
3. **Readings flagged as possible fills, with a small residual leak.**
   - `qa_possibly_filled` flags 3,212 household-days (1.2%) as suspected fills:
     the value is off the 0.002 kWh meter grid, or matches the publisher's
     described fill rule.
   - These are **flags, not proven fills**. The values are kept unchanged. The
     authors' "~2% filled" claim could not be reproduced.
   - Meters followed a 3-day reading cycle in 2020–2023, so some day-to-day
     noise is reading artefact.
   - The Phase 11 review found that 14% of the flagged values equal the mean of
     the day before and the day after. That is consistent with interpolation
     using the *next* day, in which case the following target day's `lag_1`
     carries a little future information.
   - **Measured size:** such neighbour-mean values make up 0.05% of yesterday's
     total in train, 0.40% in validation and 0.63% in test, on average. That is
     at most ~9 kWh/day of forward information on average, against an MAE near
     380 kWh. On single days, though, they reach 22.5% of yesterday's total.
   - **Handling:** our own features add no leakage (verified by perturbation;
     see `reports/phase11/final_data_report.md`). This inherited effect cannot
     be undone without the raw meter logs, so report test scores with and
     without the 9 test days `sensitivity_mask` flags. They stay in the
     primary score (all 534 days). They were not removed
     from the test set: dropping test days after looking at them would be
     cherry-picking.
4. **Structural decline.** Consumption fell 30.6% between the full years 2020
   and 2024 (mean 3,803 → 2,639 kWh/day). 117 of 130 homes declined (median
   −26.1%). The test period differs from training. Long-horizon extrapolation
   is unsafe.
5. **The last 4 days are anomalous** (2025-06-14 → 06-17: 108 of 130 homes drop
   ~32% at once). They are flagged with `eval_exclude`, included in the primary
   test score, and dropped in the secondary one.
6. **Daily resolution only.** No hourly consumption exists, so no hourly
   forecast is claimed.
7. **Weather in production needs a forecast.** Same-day weather features were
   measured after the fact. They add almost nothing anyway (28 weather-free
   inputs: MAE 358.0 vs 357.3 with weather), so the default is weather-free.
8. **Sensor data are synthetic.**
   - The 250 kVA rating, load shape and noise are assumed.
   - The IEC 60076-7 constants were recalled, not checked against the standard.
   - Labels are perfect by construction; real fault labels are rare and noisy.
   - Good scores on this data do not prove field performance.
9. **The real sensor benchmark (ETT) is from China**, with undocumented load
   units and a no-derivatives licence. Use it for method checks only.
10. **Survey attributes cover 38 homes** (ESHED). The meaning of the `*_response`
    0/1 coding is not documented by the publisher.
11. **Licences constrain publishing.** Iraq Energy Monitor forbids
    redistribution, IOM reserves all rights, COSIT and KRSO state no terms, and
    ETT forbids sharing modified copies. The public repository contains none of
    these files: they are git-ignored, removed from its history, and kept only on
    the machine that snapshotted them. None feeds a delivered output.
12. **Test period not analyst-blind.** EDA looked at all years, including
    2024–2025. No model choice used the test period.

## 4. To agree with the team

| Item | With | Proposal |
|---|---|---|
| Forecast and anomaly record fields | PERSON 03 | `DATA_SCHEMA.md` §5 |
| Stable paths | PERSON 03 | `DATA_SCHEMA.md` §1; changes only by agreement |
| Prototype comparison | PERSON 03 | same information cutoff per target day for both models (§1.7); if the prototype ever enables weather, `clean_weather.csv` instead of `erbil-station` |
| SYNTHETIC badge and data-health badge | PERSON 02 | §2.1, §2.5 |
| Dashboard check with the reference record | PERSON 02 | §1.6, §2.4 (target 2024-01-01) |
| Primary test score on all 534 days | PERSON 03 | §1.2 protocol |
| Repository visibility | team | done: public, with the licence-restricted files kept out (§3, item 11) |
