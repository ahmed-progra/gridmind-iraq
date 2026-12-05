# Phase 05 — Feature Analysis Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Code:** [`src/feature_engineering.py`](../../src/feature_engineering.py) ·
**Analysis:** [`notebooks/04_feature_engineering.ipynb`](../../notebooks/04_feature_engineering.ipynb) (executed) ·
**Tests:** [`tests/test_features.py`](../../tests/test_features.py) ·
**Outputs:** [feature_dictionary.csv](feature_dictionary.csv), [feature_findings.json](feature_findings.json),
`data/processed/features/engineered_dataset.csv` (1,995 rows × 43 columns)

## 1. Phase status

**Completed.** 39 candidate features built, each checked for availability and
leakage, measured on validation data, and kept or dropped by a written rule.
All comparisons in this completion use development dates through 2023-12-31. Earlier exploratory work described the full archive, and an earlier audit evaluated a fitted reference and a naive baseline on the 534-day holdout. PERSON 03 owns any future final-period evaluation. [Split and prior exposure](../phase07/forecasting_data_report.md)

## 2. The forecasting task

At the **end of day t−1**, predict the total consumption (kWh) of the 130 Erbil
homes on **day t**. Row *t* of the engineered dataset holds the target and the
features of that forecast.

Provisional chronological split (to be finalised in Phase 07):

| Split | Dates | Days | Use here |
|---|---|---:|---|
| train | 2020-01-01 → 2022-12-31 | 1,096 (1,005 usable after the 91-day warm-up) | fitting |
| validation | 2023-01-01 → 2023-12-31 | 365 | measuring feature value |
| test | 2024-01-01 → 2025-06-17 | 534 | Reserved for final evaluation. Last 4 days marked `eval_exclude` (Phase 04 §5.2). |

## 3. The features

| Group | Features | Available at forecast time? |
|---|---|---|
| lag | `lag_1`, `lag_2`, `lag_3`, `lag_7`, `lag_14`, `lag_365` | yes |
| rolling | mean / std / min / max over 3, 7, 14, 28 days ending yesterday; `roll_mean_91` | yes |
| calendar | `day_of_week`, `is_friday`, `month`, annual and half-year sine/cosine | yes (known in advance) |
| weather_same_day | ERA5-Land Tmean, Tmax, Tmin, humidity, heating degree-days (base 18 °C), cooling degree-days (above 24 °C) of day *t* | **only with a weather forecast** |
| weather_past | yesterday's Tmean and heating degree-days, 7-day mean temperature | historical reanalysis of past days. Live use requires verifying reporting latency. |

**Not included, on purpose:**
- **Phase 03 `qa_*` flags** — they look at future days.
- **A year counter or trend term** — the level is not steady (Phase 04 §3.1); recent-level rolling means adapt instead.
- **Public holidays** were absent from the original 39 features. A later
  experiment checked four official Kurdistan government calendars and tested their
  common fixed-date holidays. See the [dates, sources and validation results](../phase12/forecast_experiments.md).

### How leakage is prevented and tested
- Every target-derived lag uses a positive shift. Rolling statistics consume
  `total_kwh.shift(1)`, so each window ends yesterday. These checks cover the
  project transformations. Some source meter readings show signs of publisher
  interpolation, as documented in the [forecasting handoff](../../DATA_HANDOFF.md).
- `test_truncation_does_not_change_past_features`: rebuilding the features on data
  cut at 2023-06-30 gives identical values for every earlier day. A feature that
  peeked at the future would change.
- `test_target_derived_features_ignore_the_target_day`: adding 10,000 kWh to one
  day's target changes none of that day's features.
- Same-day weather is *exogenous* (it does not come from the target) but needs a
  weather forecast in real use; in this historical analysis ERA5-Land actuals
  stand in for that forecast, which is the optimistic case.

## 4. Original Phase 05 selection experiment (validation year 2023)

The notebook evaluated 38 candidates together and tested `lag_365` separately
on matched training dates. Its 29-input no-weather variant includes `month`.
The released default subsequently dropped `month`, leaving 28 inputs. These
two no-weather fits have different scores. [Original notebook findings](feature_findings.json)

| Forecast | MAE (kWh) | RMSE | MAPE | WAPE |
|---|---:|---:|---:|---:|
| baseline: yesterday | 504.3 | 652.3 | 18.76% | 17.88% |
| baseline: same weekday last week | 554.0 | 707.3 | 20.75% | 19.64% |
| baseline: mean of last 7 days | 383.4 | 490.7 | 14.57% | 13.59% |
| ridge, all 38 core candidates | 357.1 | 455.3 | 14.07% | 12.66% |
| ridge, 29 non-weather + 3 past-weather inputs | 358.0 | 456.7 | 13.95% | 12.69% |
| ridge, 29 non-weather candidates | 357.2 | 457.2 | 13.92% | 12.66% |
| gradient boosting, all 38 core candidates | 429.2 | 532.9 | 17.68% | 15.22% |
| ridge, 32 retained inputs including 4 weather | 357.3 | 455.5 | 14.08% | 12.67% |

*MAE = average absolute error; RMSE weights large misses more; MAPE = average %
error (safe: the target never falls below 718 kWh); WAPE = total error ÷ total
consumption. These two models are measuring instruments for feature value, not the
final forecasting model, which PERSON 03 owns.*

On 2023 validation the 38-candidate ridge had 6.9% lower MAE than the seven-day
mean. The notebook's 38-versus-29 comparison changed the rounded MAE by 0.1 kWh.
For the **released** input lists, compare 32 versus 28. The 28-input ridge
scored **357.97 kWh** and the 32-input ridge with target-day reanalysis scored
**357.33 kWh**. The gain was 0.65 kWh/day, with a paired 95% block-bootstrap
interval of −4.27 to 5.48 kWh/day. These data do not resolve the direction of
the weather effect. The 38-candidate ridge also beat the particular boosting
configuration tested here. [Release comparison and uncertainty](../phase12/forecast_experiments.md)

### Group ablation — retrain without one group (validation MAE change)

| Group removed | ridge | boosting |
|---|---:|---:|
| lag | +3.61% | +4.22% |
| rolling | **+7.78%** | −1.42% |
| calendar | +3.08% | **+4.99%** |
| weather_same_day | +0.25% | +0.77% |
| weather_past | +0.17% | −1.44% |

Removing the rolling group raised ridge MAE the most. Removing the calendar
group raised boosting MAE the most. Removing past weather changed ridge MAE by
less than the selection threshold and reduced boosting MAE.

### `lag_365`
Trained on the same 2021–2022 rows: ridge MAE +0.77% with it, boosting −0.47%.
Neither passes the 1% threshold, and it costs a full year of history → **dropped**.

## 5. Selection rule and outcome

A feature is retained only if **(1)** removing its group raises validation MAE by
more than 0.5% for either model, **(2)** it has positive permutation importance
(shuffling it worsens MAE) for either model, and **(3)** it is not a near-copy
(|r| > 0.98) of a more important feature. Importance and correlations use
train/validation only.

**Retained (32):** `lag_1, lag_2, lag_3, lag_7, lag_14`; all 16 rolling
mean/std/min/max over 3, 7, 14 and 28 days; `roll_mean_91`; `day_of_week,
is_friday`, the four seasonal sine/cosine terms; `wx_tmean_c, wx_rh_mean_pct,
wx_hdd18, wx_cdd24`.

**Dropped (7):**

| Feature | Reason |
|---|---|
| `lag_365` | MAE change below 1% (ridge +0.77%, boosting −0.47%); costs a year of data |
| `month` | no positive importance (the sine/cosine terms carry the season) |
| `wx_tmax_c` | near-copy of `wx_tmean_c` (r 0.99) |
| `wx_tmin_c` | no positive importance |
| `wx_tmean_lag1`, `wx_hdd18_lag1`, `wx_tmean_roll7` | the past-weather group did not raise MAE by > 0.5% |

The 32-input set scored within 0.2 kWh of the 38-candidate fit on this validation
year. The target-day weather group passed the threshold through boosting
(+0.77% when removed). Its four retained members require a target-day weather forecast.

Each original feature has a formula, a reason it might matter, a forecast-time
availability check, and a selection decision. [Feature dictionary](feature_dictionary.csv)

### Additional candidate groups

The later readiness experiment scored lag 30, four 30-day summaries, six cycle lags
(6, 9, 12, 15, 18, 21 days), prior-day temperature change, prior-day wind and fixed-date
holidays. Each extends the 28-input reference separately. Six cycle lags produced
the largest improvement in 2023 (340.17 versus 357.97 kWh/day) and also improved
the retrospective 2022 score (366.56 versus 410.40). They are an experimental
candidate for PERSON 03. The other 2023 comparisons all had gain intervals that
included zero. [Results, calculations, and availability](../phase12/forecast_experiments.md)

## 6. Integration status

- **PERSON 03** can start with the published 28-input weather-free reference.
  The forecasting table also exposes the four optional weather inputs. The 34-input
  cycle challenger is reproducible separately and requires another review before promotion.
- **PERSON 02** can display [daily 2023 actuals, reference and baseline](../phase12/validation_predictions.csv).
  The [permutation-importance figure](figures/permutation_importance.png) describes the original 38-candidate fits.

## 7. Next phase

**Phase 06 — Sensor and equipment data:** GridGuard AI data from the real ETT
transformer series plus a documented synthetic sensor generator. Its assumed thresholds and thermal parameters are described in the [sensor documentation](../phase06/synthetic_data_documentation.md). Every synthetic row carries a provenance label.
