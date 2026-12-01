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
**The test period (2024 → mid-2025) was not used at all.**

## 2. The forecasting task

At the **end of day t−1**, predict the total consumption (kWh) of the 130 Erbil
homes on **day t**. Row *t* of the engineered dataset holds the target and the
features of that forecast.

Provisional chronological split (to be finalised in Phase 07):

| Split | Dates | Days | Use here |
|---|---|---:|---|
| train | 2020-01-01 → 2022-12-31 | 1,096 (1,005 usable after the 91-day warm-up) | fitting |
| validation | 2023-01-01 → 2023-12-31 | 365 | measuring feature value |
| test | 2024-01-01 → 2025-06-17 | 534 | **untouched**; last 4 days marked `eval_exclude` (Phase 04 §5.2) |

## 3. The features

| Group | Features | Available at forecast time? |
|---|---|---|
| lag | `lag_1`, `lag_2`, `lag_3`, `lag_7`, `lag_14`, `lag_365` | yes |
| rolling | mean / std / min / max over 3, 7, 14, 28 days ending yesterday; `roll_mean_91` | yes |
| calendar | `day_of_week`, `is_friday`, `month`, annual and half-year sine/cosine | yes (known in advance) |
| weather_same_day | ERA5-Land Tmean, Tmax, Tmin, humidity, heating degree-days (base 18 °C), cooling degree-days (above 24 °C) of day *t* | **only with a weather forecast** |
| weather_past | yesterday's Tmean and heating degree-days, 7-day mean temperature | yes (observed) |

**Not included, on purpose:**
- **Phase 03 `qa_*` flags** — they look at future days.
- **A year counter or trend term** — the level is not steady (Phase 04 §3.1); recent-level rolling means adapt instead.
- **Public holidays** — no verified Iraqi/Kurdistan holiday calendar is in the
  data yet; inventing dates would add noise, not signal.

### How leakage is prevented and tested
- Every target-derived feature is computed from `total_kwh.shift(1)` (yesterday
  and earlier) **before** any rolling window.
- `test_truncation_does_not_change_past_features`: rebuilding the features on data
  cut at 2023-06-30 gives identical values for every earlier day. A feature that
  peeked at the future would change.
- `test_target_derived_features_ignore_the_target_day`: adding 10,000 kWh to one
  day's target changes none of that day's features.
- Same-day weather is *exogenous* (it does not come from the target) but needs a
  weather forecast in real use; in this historical analysis ERA5-Land actuals
  stand in for that forecast, which is the optimistic case.

## 4. Results (validation year 2023)

| Forecast | MAE (kWh) | RMSE | MAPE | WAPE |
|---|---:|---:|---:|---:|
| baseline: yesterday | 504.3 | 652.3 | 18.76% | 17.88% |
| baseline: same weekday last week | 554.0 | 707.3 | 20.75% | 19.64% |
| baseline: mean of last 7 days | 383.4 | 490.7 | 14.57% | 13.59% |
| **ridge, all features** | **357.1** | **455.3** | **14.07%** | **12.66%** |
| ridge, past weather only | 358.0 | 456.7 | 13.95% | 12.69% |
| ridge, no weather | 357.2 | 457.2 | 13.92% | 12.66% |
| gradient boosting, all features | 429.2 | 532.9 | 17.68% | 15.22% |
| ridge, **retained set** | 357.3 | 455.5 | 14.08% | 12.67% |

*MAE = average absolute error; RMSE weights large misses more; MAPE = average %
error (safe: the target never falls below 718 kWh); WAPE = total error ÷ total
consumption. These two models are measuring instruments for feature value, not the
final forecasting model, which PERSON 03 owns.*

**What this shows**
1. **The features add real value, but modestly.** The best simple rule (mean of
   the last 7 days) is hard to beat: the ridge model improves its MAE by 6.9%.
   Yesterday alone is a poor forecast (ridge's error is 29% lower) because of the
   3-day meter-reading noise (Phase 04 §5.1); averaging smooths it.
2. **Weather barely helps a next-day forecast.** Removing all weather changes the
   ridge MAE by 0.1 kWh. Temperature is strongly linked to consumption (Phase 04,
   r −0.63), but that link is *seasonal*: the recent rolling means already carry
   the current temperature level, and tomorrow's temperature rarely differs much
   from today's. **Good news for deployment:** the optimistic "perfect weather
   forecast" assumption costs almost nothing, and a system without a live
   weather feed loses very little accuracy.
3. **The linear model beats boosting** (357 vs 429 kWh). With about 1,000 training
   days and a moving level, the simpler model generalises better.

### Group ablation — retrain without one group (validation MAE change)

| Group removed | ridge | boosting |
|---|---:|---:|
| lag | +3.61% | +4.22% |
| rolling | **+7.78%** | −1.42% |
| calendar | +3.08% | **+4.99%** |
| weather_same_day | +0.25% | +0.77% |
| weather_past | +0.17% | −1.44% |

Rolling means matter most for the linear model; calendar terms (Friday, season)
matter most for boosting. Past-weather features help neither.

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

**Dropped (8):**

| Feature | Reason |
|---|---|
| `lag_365` | MAE change below 1% (ridge +0.77%, boosting −0.47%); costs a year of data |
| `month` | no positive importance (the sine/cosine terms carry the season) |
| `wx_tmax_c` | near-copy of `wx_tmean_c` (r 0.99) |
| `wx_tmin_c` | no positive importance |
| `wx_tmean_lag1`, `wx_hdd18_lag1`, `wx_tmean_roll7` | the past-weather group did not raise MAE by > 0.5% |

The retained set scores the same as all features (ridge 357.3 vs 357.1 kWh):
the dropped features carried no extra information. The four retained weather
features pass the rule narrowly — through boosting (+0.77% when removed) — and
need a weather forecast in real use; treat them as optional.

Full per-feature reasoning, correlations and importances: [feature_dictionary.csv](feature_dictionary.csv).

## 6. Integration status

- **PERSON 03:** `engineered_dataset.csv` has the target, all 39 features, `split`
  and `eval_exclude`. Start from the 32 retained features; a ridge model is a
  strong, explainable starting point. Realistic expectation on 2023: about 12–13%
  WAPE, much of the remaining day-level error being meter-reading noise.
- **PERSON 02:** the permutation-importance chart (`figures/permutation_importance.png`)
  and §4's "weather barely matters day-ahead" result explain the model to judges.

## 7. Next phase

**Phase 06 — Sensor and equipment data:** GridGuard AI data from the real ETT
transformer series plus a documented synthetic sensor generator, calibrated with
the operating ranges captured in Phase 01 §7, with every synthetic row labelled.
