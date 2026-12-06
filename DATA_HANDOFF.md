# GridMind Iraq — Data Handoff (PERSON 01 → PERSON 02 & PERSON 03)

What to load, what it means, how to label it, and what it cannot tell you.
Companion documents:
- [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md): every column;
- [`DATA_SCHEMA.md`](DATA_SCHEMA.md): paths, keys, time rules, contracts;
- [`DATA_SOURCES.md`](DATA_SOURCES.md): origin and licences.
- [Owner’s two-minute demo](reports/phase12/owner_guide.md) and [local verification record](reports/phase12/improvement_plan.md).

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
| Try other features | `engineered_dataset.csv` (all 39) or `consumption_weather_daily.csv` (raw daily inputs) | use consumption through *t−1*, the known target-date calendar, and only weather available at issue time |
| Household drill-down / segmentation | `clean_household_daily.csv` + `household_attributes.csv` | survey attributes exist for 38 of 130 homes only |
| GridGuard development | `synthetic_sensor_data.csv` | **synthetic**; `anomaly_label` is ground truth, `status` is only a threshold rule |
| External equipment comparison | `ett_hourly.csv` (local only, CC BY-ND) | real oil temperature + loads from China; no anomaly labels |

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

  The 32-input comparison uses realized ERA5-Land weather. Its 2023 improvement over the weather-free reference was 0.65 kWh/day (paired 95% interval −4.27 to 5.48). The default uses 28 inputs. Adding six lags at multiples of three days reduced validation MAE to 340.17 kWh versus 357.97 for the default. That challenger is available separately for PERSON 03. [Matched development comparisons](reports/phase12/forecast_experiments.md)
- **QA flags are never features.** They look at future days (the validator
  enforces this for the model-input tables).
- **Protocol:** `temporal_split_config.json`:
  Steps 2–5 describe future evaluation for PERSON 03. This completion compared models on development dates only. An earlier audit evaluated a fitted reference and a naive baseline on the holdout.
  1. select on validation (365 days);
  2. refit the chosen setup on train + validation;
  3. **primary score: all 534 test days** (2024-01-01 → 2025-06-17), scored
     once: `scoring_rows(df, "test")`;
  4. secondary scores: the 530 days without the 4 anomalous final days
     (`scoring_rows(df, "test", exclude_anomalous=True)`), and the 525 days
     without the 9 days `forecasting_dataset.sensitivity_mask(df)` flags
     (§3, item 4);
  5. also a monthly expanding-window test.
  Each secondary filter starts from all 534 days. Report `skill_vs_reference_pct` against `baseline_mean7` on identical dates.
- **Level shift:** the train mean (3,284 kWh) is 16.5% above validation
  (2,820 kWh). Models must follow the recent level.

### 1.3 Validation results

The current rebuild passed 502 checks over nine tables and their cross-file relationships, including the local ETT file. Use the release validator on complete delivered tables. [Results](reports/phase08/data_quality_report.json) · [Individual checks](reports/phase08/validation_results.csv) · [API](DATA_SCHEMA.md)

### 1.4 Expected input and output formats

- **Inputs:** CSV as delivered (`DATA_SCHEMA.md` §2–3). Dates are local
  Asia/Baghdad; hourly timestamps mark the start of the hour.
- **Proposed outputs.** Forecast and anomaly records share several field names with the team prototype. An adapter must map evidence IDs, handle nullable actuals and interval fields, and confirm types with PERSON 03. [Proposed contracts](DATA_SCHEMA.md)

### 1.5 Data behind each agent tool (master prompt §7)

| Agent tool | Data source | Key fields |
|---|---|---|
| `get_energy_consumption()` | `clean_consumption.csv` | `date`, `total_kwh`, `homes` |
| `get_historical_consumption()` | `clean_consumption.csv`; `clean_household_daily.csv` for one home | `date`, `household_id`, `energy_kwh` |
| `predict_energy_demand()` | model trained on `forecasting_ready_dataset.csv` | forecast record (`DATA_SCHEMA.md` §5). It predicts **consumption** of 130 homes, not grid demand |
| `get_equipment_readings()` | `synthetic_sensor_data.csv` | `timestamp`, `asset_id`, sensor columns, **`is_synthetic`** |
| `detect_anomaly()` | GridGuard model on the sensor file | anomaly record |
| `get_active_alerts()` | anomaly records + `status` | must say "synthetic" for synthetic assets |
| `analyze_correlated_events()` | household data and synthetic equipment records joined on date | **2024 overlap only**. The generator uses the Erbil consumption pattern as an input. An association in this join cannot independently validate an event or its cause. |
| `get_equipment_information()` | `reports/phase06/sensor_schema.json`, `generation_metadata.json` | rating 250 kVA (assumed), limits |
| `generate_energy_report()` | any of the above + `data/data_dictionary.csv` | units and descriptions for the text |
| `create_maintenance_ticket()` | no data dependency | — |

### 1.6 Reproduce a validation record

Run `.venv\Scripts\python.exe src\owner_demo.py` from the repository root. On 16 December 2023 it traces 130 source readings to 2,741.886 kWh, checks the cleaned rows, and emits the reference forecast record alongside an explicitly synthetic sensor reading. The daily demonstration fits 1,354 prior days through 15 December. It predicts 2,816.7 kWh versus a seven-day baseline of 2,483.0 kWh. Actual minus forecast is −74.8 kWh using the displayed values. Interval fields are null. The year-long chart uses a separate fixed training cutoff of 31 December 2022.

The reference test reproduces the daily record and perturbs target-day weather. [Reference tests](tests/test_reference_forecast.py) · [Owner guide](reports/phase12/owner_guide.md)

### 1.7 Prototype notes (read-only review of `ahmed-progra/gridmind-iraq`)

- **Weather.** Its released models (`selected` and `learned` in
  `data/forecast_config.json`) are ridge regressions **without weather**. Its
  code can add weather, but only from the `erbil-station` columns of
  `erbil.xlsx`. The Phase 02 audit rejected these: the authors attribute them to the Ministry of Agriculture, while the station identity remains unverified. 726
  of 735 daily profiles repeat across years, and minimum exceeds maximum on 455
  pressure rows. Historical weather comparisons can use ERA5-Land in `clean_weather.csv`. Live target-day inputs need an issued forecast.
- **Same test dates, different training cutoff.** Its holdout scores the same
  534 days as our proposed primary evaluation (2024-01-01 → 2025-06-17, including the 4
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
  month on labels up to 8 days before the month starts), or freeze both at the same date. Report the training
  cutoff next to every score. The reference forecast (§1.6) uses yet another
  rule: every day up to *t−1*, with no 8-day wait.
- Its 4 shared Erbil CSVs were never modified by this work (hash-checked).

## 2. For PERSON 02 — dashboard

### 2.1 Always show these labels

- Consumption: **"130 households in Erbil, daily (kWh)"**. Never "Iraq", "Erbil
  city" or "demand".
- Sensors: a visible **SYNTHETIC** badge on every chart and table built from
  `synthetic_sensor_data.csv` (`is_synthetic = 1`).
- Weather: an Open-Meteo link where ERA5-Land data are shown (licence condition).
  Full attribution text: `DATA_SOURCES.md` §4.

### 2.2 KPI and metric definitions

| KPI | Definition | Unit | Reference value and scope |
|---|---|---|---|
| Daily consumption | `total_kwh` of the day | kWh/day | 2024 mean 2,639 |
| Average per home | `total_kwh / homes` | kWh/home/day | 2024: 20.3 |
| 7-day average | mean of the last 7 days (= `baseline_mean7` of the next day) | kWh/day | — |
| Change vs last week | (7-day avg − previous 7-day avg) / previous × 100 | % | — |
| Change between full years | mean daily `total_kwh` of a full calendar year vs an earlier full year (2025 has only Jan–Jun, so it is not compared) | % | 2020 → 2024: −30.6% (3,803 → 2,639 kWh/day) |
| Winter/summer ratio | mean of Jan, Feb and Dec ÷ mean of Jun–Aug, same calendar year | ratio | 1.20 (2020) → 1.64 (2024) |
| Friday effect | Friday mean vs other days | % | ≈ +7% in 2020–2024, −0.4% in the partial 2025 period through 17 June |
| Forecast error | MAE = mean \|actual − forecast\|; WAPE = Σ\|error\| / Σ actual × 100 | kWh, % | on 2023: baseline MAE 383.4 (WAPE 13.6%); 28-input reference 358.0 (12.7%) |
| Forecast skill | 1 − MAE(model) / MAE(`baseline_mean7`) | % | > 0 means the model beats the simple rule |
| Anomalous hours (synthetic) | share of rows with `anomaly_label = 1` | % | 4.72% |
| Alarms / warnings (synthetic) | rows with `status = alarm` / `warning` | count | 163 / 1,842 in generator v1.1 (2024) |
| Overload hours (synthetic) | rows with `loading_pu > 1.0` | count | 1,806 asset-hours in generator v1.1 (2024) |

Compute every KPI from the files. Do not copy the reference values, which
describe the delivered period only. Use `forecasting_dataset.evaluate` for error
metrics, so the dashboard and the model reports agree.

### 2.3 Historical periods available

| Data | Period | Frequency |
|---|---|---|
| Household and total consumption | 2020-01-01 → 2025-06-17 (1,995 days) | daily |
| Weather (ERA5-Land, NASA POWER, GHCNh) | same | daily |
| Forecasting table | 2020-04-01 → 2025-06-17 (91 warm-up days already removed) | daily |
| Synthetic transformer sensors | 2024-01-01 00:00 → 2024-12-31 23:00, 10 assets | hourly |
| ETT benchmark (local only) | 2016-07-01 → 2018-06-26, 2 assets | hourly |

### 2.4 Forecast output structure

Use the forecast record in `DATA_SCHEMA.md` §5. Actual-vs-predicted charts should
plot `actual_kwh`, `forecast_kwh`, the interval (if present) **and
`baseline_kwh`**, so viewers can see whether the model adds value.

**Dashboard example.** Select the local calendar day 2023-12-16. Display actual 2,741.9 kWh, reference forecast 2,816.7 kWh, seven-day baseline 2,483.0 kWh, and the cutoff 2023-12-15. Label the sample “130 households in Erbil, daily (kWh)”. Hide the interval band when the bounds are null. For the year-long chart load `reports/phase12/validation_predictions.csv` and plot `date`, `actual_kwh`, `reference_ridge` and `baseline_mean7`. The annual chart uses a fixed fit through 2022.

### 2.5 Data quality indicators to display

| Indicator | Column / file | Meaning for the user |
|---|---|---|
| Homes with rows | `clean_consumption.homes` | 130 rows expected per day; a row can contain zero or an upstream fill |
| Possibly filled readings | `qa_homes_possibly_filled` (0–33 homes per day) | homes whose reading is **flagged** as a possible fill (off the 0.002 kWh meter grid, or matching the publisher's fill rule); suspected, not confirmed |
| Zero readings | `qa_homes_zero` | homes reading exactly 0 kWh that day; cause unknown (vacancy, disconnection and meter faults look the same in the data) |
| Unusually high homes | `qa_homes_iqr3_high` | homes above Q3 + 3×IQR of their **whole** 2020–2025 series. A rough whole-history marker, biased toward 2020 when use was highest (350 of 497 flags). Show it as a QA count, not as an outlier alarm; Phase 04 §5.3 judges outliers against a rolling window |
| Anomalous final days | `eval_exclude = 1` (2025-06-14 → 06-17) | unusual final readings, cause unconfirmed. Mark these days on charts and retain them in the future primary evaluation |
| Weather station coverage | `ghcnh_reports`, `qa_ghcnh_full_day` | Legacy flag means ≥18 reports. Repeat reports may share an hour. The separate [airport coverage table](reports/phase12/airport_temperature_coverage.csv) gives distinct observed and quality-code-1 hours. Daily extrema describe available observations. |
| Validation status | `reports/phase08/data_quality_report.json` → `overall_pass` | green/red data-health badge |

## 3. Known limitations

**Do not hide these in the demo.**

1. **Small, local sample.** The target is 130 homes in Erbil. It does not
   represent Iraq, other governorates, or grid-level demand.
2. **The meter-reading time is not published.** Each daily value is the difference between consecutive readings. We assume it covers that calendar day (00:00–24:00 local), and same-day weather is joined on that basis. If the publisher labelled differences with the later date, every weather join is shifted by one day. The reference forecast uses no weather, so its score is unaffected.
3. **Meters capture delivered electricity.** Supply interruptions and private generator use may help explain the summer pattern. The archive has no independent readings of unmet demand, generator output or hours of grid supply.
4. **Possible forward information from source-side fills.**
   - `qa_possibly_filled` flags 3,212 household-days (1.2%) as suspected fills:
     the value is off the 0.002 kWh meter grid, or matches the publisher's
     described fill rule.
   - These are **flags, not proven fills**. The values are kept unchanged. The
     authors' "~2% filled" claim could not be reproduced.
   - The readings show a recurring three-day pattern in 2020–2023. Its origin could involve metering, allocation, household behaviour or a combination.
   - The Phase 11 review found that about 13% of the flagged values (427 of 3,212) equal the mean of
     the day before and the day after. That is consistent with interpolation
     using the *next* day, in which case the following target day's `lag_1`
     carries a little future information.
   - **Measured size:** such neighbour-mean values make up 0.05% of yesterday's
     total in train, 0.40% in validation and 0.63% in test, on average. These shares measure flagged energy. They do not quantify the error caused by interpolation. On single days, though, they reach 22.5% of yesterday's total.
   - **Handling.** In 25 tested development cutoffs, perturbing future data left earlier engineered features unchanged. The source supplies no cell-level fill flags. For future evaluation, PERSON 03 can report the all-day score and a separate 525-day sensitivity that omits the nine dates with at least five flagged homes on the target or preceding day. [Feature tests](tests/test_features.py) · [Sensitivity protocol](reports/phase07/forecasting_data_report.md)
5. **Structural decline.** Consumption fell 30.6% between the full years 2020
   and 2024 (mean 3,803 → 2,639 kWh/day). 117 of 130 homes declined (median
   −26.1%). The test period differs from training. Long-horizon extrapolation
   is unsafe.
6. **The last four days are unusual** (14–17 June 2025). Comparing the final four-day mean with the preceding 14-day mean, 108 of 130 homes fell below 85% of their earlier level. The median ratio was 0.68. Incomplete readings are one explanation. The future primary evaluation includes these dates, with a separate 530-day sensitivity.
7. **Daily resolution only.** The delivered household source has no hourly consumption, so no hourly
   forecast is claimed.
8. **Weather in production needs a forecast.** The optional same-day weather features use retrospective reanalysis in this archive. The weather-free reference uses only past consumption and the target calendar.
9. **Sensor data are synthetic.**
   - The 250 kVA rating, load shape and noise are assumed.
   - The IEC 60076-7 constants were recalled, not checked against the standard.
   - Injection labels record the simulator’s schedule. Its frequency model combines a shared hourly signal with local measurement noise and asset-specific injected offsets. Site identities and service histories are unknown.
   - The detector protocol reserves later hours and unseen synthetic assets separately and excludes label-revealing fields. Field evaluation requires independent telemetry and event records. [Sensor split and feature contract](reports/phase06/sensor_schema.json)
10. **The real sensor benchmark (ETT) is from China**, with undocumented load
   units and a no-derivatives licence. Use it for method checks only.
11. **Survey attributes cover 38 homes** (ESHED). The meaning of the `*_response`
    0/1 coding is not documented by the publisher.
12. **Licences constrain publishing.** Iraq Energy Monitor forbids
    redistribution, IOM reserves all rights, COSIT and KRSO state no terms, and
    the reshaped ETT copy stays local. The restricted context files feed no delivered table. [Source and redistribution notes](DATA_SOURCES.md)
13. **Prior holdout exposure.** Exploratory analysis described all years. A previous audit evaluated a fitted reference and a naive baseline on the held-out period, and an older demo used one held-out date. This completion used development dates for performance comparisons and demos. Future model-owner results on the same dates must disclose their prior use.

## 4. To agree with the team

| Item | With | Proposal |
|---|---|---|
| Forecast and anomaly record fields | PERSON 03 | `DATA_SCHEMA.md` §5 |
| Stable paths | PERSON 03 | `DATA_SCHEMA.md` §1; changes only by agreement |
| Prototype comparison | PERSON 03 | same information cutoff per target day for both models (§1.7); historical reanalysis for retrospective comparisons, issued forecasts for operational weather |
| SYNTHETIC badge and data-health badge | PERSON 02 | §2.1, §2.5 |
| Dashboard check with the reference record | PERSON 02 | §1.6, §2.4 (target 2023-12-16) |
| Primary test score on all 534 days | PERSON 03 | §1.2 protocol |
| Local handoff and distribution | team | Use the [owner guide](reports/phase12/owner_guide.md). This revision is on the public `main` branch; teammate acceptance remains an owner decision. |
