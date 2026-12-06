# Next-day forecasting experiments

**2023 validation.** Across all 365 days, the published 28-input weather-free ridge missed the total for 130 Erbil households by **357.97 kWh/day** on average. The previous seven-day mean missed by **383.41 kWh/day**. Adding six lags at multiples of three days reduced the error to **340.17 kWh/day**. This is an experimental challenger for PERSON 03. This completion scored development dates only. A recovered historical audit evaluated baselines and an earlier reference ridge on the reserved period. Those results were excluded from this work; that period cannot be described as a pristine independent test.

## Comparing like with like

At the end of day *t−1*, predict metered household energy on day *t*. Each model fits once before its validation year. As readings arrive, lagged inputs for the next day update, while model coefficients stay fixed. The seven-day mean and the other three baselines run on precisely the same target dates.

| Fold | Model fitting dates | Fit days | Scoring dates | Role |
|---|---|---:|---|---|
| 2022 | Apr 1, 2020–Dec 31, 2021 | 640 | Jan 1–Dec 31, 2022 (365 days) | Retrospective stability check |
| 2023 | Apr 1, 2020–Dec 31, 2022 | 1,005 | Jan 1–Dec 31, 2023 (365 days) | Development validation |

The initial 91 days supply historical inputs. All ridge runs use the published procedure. The scaler uses only the outer training period, then ridge selects its penalty by five chronological inner splits over 30 log-spaced values from 0.01 to 1,000, with R² as the inner score. The outer validation year enters neither scaling nor fitting. The historic procedure shares the outer scaler across the inner splits. The 28 inputs were originally selected using 2023, and the three-day pattern was explored before these comparisons. Both folds therefore provide development evidence. Neither estimates performance of a final independently chosen model on unseen data. The daily demo refits through the previous day and has a different fitting schedule.

## Results

Lower MAE indicates smaller typical misses. Each added group is tested against the same 28-input reference. The gain column compares each candidate with the reference, except for the reference itself, which is compared with the seven-day mean.

| Forecast | 2022 MAE (kWh) | 2023 MAE (kWh) | 2023 MAE gain, kWh/day (95% interval) |
|---|---:|---:|---|
| Yesterday | 582.91 | 504.29 | — |
| Same weekday last week | 636.11 | 554.03 | — |
| Previous seven-day mean | 431.42 | 383.41 | — |
| Expanding historical mean | 729.09 | 751.41 | — |
| **Weather-free reference** | **410.40** | **357.97** | **25.44 (4.69 to 46.34)** vs seven-day mean |
| Four target-day weather inputs | 412.09 | 357.33 | 0.65 (−4.27 to 5.48) |
| **Six additional three-day-cycle lags** | **366.56** | **340.17** | **17.80 (6.38 to 28.85)** |
| Lag 30 | 406.42 | 357.73 | 0.24 (−0.58 to 1.09) |
| Four 30-day rolling summaries | 410.02 | 357.66 | 0.31 (−0.82 to 1.41) |
| Yesterday's temperature change | 406.84 | 358.79 | −0.82 (−6.04 to 4.51) |
| Yesterday's airport wind | 410.52 | 357.12 | 0.85 (−0.41 to 2.10) |
| Fixed-date regional holidays | 411.39 | 357.97 | 0.00 (−0.05 to 0.05) |

The reference reduced 2023 MAE by 6.63% against the seven-day mean. The six extra lags improved MAE in both years. Their 2022 gain over the reference was 43.84 kWh/day (95% interval 30.05 to 56.99). These lags may exploit how this particular meter sample was read or processed. PERSON 03 should check them on another meter series before assuming the result transfers. The small weather differences change sign across years. Fixed holidays occur on only 12 target dates each year, limiting the conclusions about individual holidays.

## Where the reference misses most (2023 validation only)

Mean absolute error per month and per weekday, from the same 365 validation predictions; no refit and no reserved date. Full table: [validation_error_by_period.csv](validation_error_by_period.csv). The script checks that the day-weighted parts reproduce the overall MAE.

| Month | Days | Reference MAE (kWh) | Seven-day mean MAE (kWh) | Reference gain |
|---|---|---|---|---|
| Jan | 31 | 416.45 | 449.36 | 32.91 |
| Feb | 28 | 430.89 | 465.20 | 34.31 |
| Mar | 31 | 398.11 | 404.88 | 6.76 |
| Apr | 30 | 316.77 | 385.16 | 68.39 |
| May | 31 | 349.12 | 355.79 | 6.67 |
| Jun | 30 | 429.38 | 485.72 | 56.34 |
| Jul | 31 | 382.73 | 371.39 | −11.34 |
| Aug | 31 | 214.76 | 213.07 | −1.70 |
| Sep | 30 | 264.24 | 292.79 | 28.55 |
| Oct | 31 | 309.60 | 369.02 | 59.43 |
| Nov | 30 | 311.56 | 318.86 | 7.29 |
| Dec | 31 | 475.54 | 495.95 | 20.40 |

Errors are largest in winter (December–February) and June, and smallest in August–September. The reference beats the seven-day mean in 10 of 12 months; in July and August the two are within about 11 kWh/day. By weekday it is better on six days and worse on Tuesday (395.0 vs 361.9 kWh), which may relate to the three-day reading pattern. These are 2023 descriptions only, with 28–53 days per group, not evidence that the pattern holds in other years.

### How the interval was calculated

For each day calculate the comparator's absolute error minus the candidate's absolute error. Positive numbers favor the candidate. Sample consecutive 14-day blocks from this paired daily series with replacement, allowing the block to wrap at year end. Concatenate and trim to 365 days. Repeat 10,000 times with seed 42 and report the 2.5th and 97.5th percentiles of the resampled average. The two-week blocks retain short-run dependence including weekly and three-day patterns. These approximate intervals describe the difference in mean error for each comparison. They do not give a range for tomorrow's consumption. They are conditional on the fitted models and the chosen block length, with no correction for exploring multiple challengers.

## What each new input measures

| Input | Calculation at target day t | Why test it and how it could be available |
|---|---|---|
| Historical mean baseline | Average all meter totals from Jan 1, 2020 through *t−1*, including warm-up days | Tests whether the current level still resembles the archive's average. The pronounced level change makes it a weak baseline here. |
| Three-day-cycle lags | Keep the reference's lag 3 and append *y[t−6]*, *y[t−9]*, *y[t−12]*, *y[t−15]*, *y[t−18]*, *y[t−21]* | Provides earlier readings at the same phase of the observed three-day pattern. All six readings precede issuance. |
| Lag 30 | *y[t−30]* | Samples conditions about a month earlier. |
| 30-day rolling mean, SD, min, max | Four separate summaries of *y[t−30]* through *y[t−1]* inclusive. SD uses *n−1*. | The mean measures the level, SD measures variability, and the extremes bound recent metered use. They overlap the retained 28-day summaries. |
| Temperature change | ERA5-Land mean temperature on *t−1* minus *t−2* (°C) | Captures recent warming or cooling. Historical reanalysis is a proxy for a timely observation. Real-time availability and revision history have not been established. |
| Airport wind | Prior local day's mean sustained speed (m/s), from Erbil airport GHCNh reports | Wind could change heating or cooling needs. Retain nonnegative reports with quality code 1. Average reports within each local hour (UTC+3), then average the hours equally. Require 18 distinct usable hours. If the prior day has insufficient coverage, substitute the expanding median of earlier valid daily means. The fallback affected 26 dates in 2022 and 50 in 2023. A live feed would need equivalent reporting latency and coverage. [NOAA GHCNh](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly) |
| KRG fixed-date holiday | 1 on Jan 1, Mar 5/11/14/21–23, Apr 9, May 1, Jul 14, Oct 3 and Dec 25. Otherwise 0. | The annual KRG National Holidays lists support these 12 recurring dates in all four years. Household routines could change on holidays. This limited indicator omits lunar dates, one-off closure announcements and annually shifting observances. A zero means outside this specific list. [2020](https://gov.krd/calendar-2020/) · [2021](https://gov.krd/calendar-2021/) · [2022](https://gov.krd/calendar-2022/) · [2023](https://gov.krd/calendar-2023/) |
| Four optional retained weather inputs | Target-day ERA5-Land mean °C, mean relative humidity %, max(0,18−mean °C), max(0,mean °C−24) | Uses realized weather as an optimistic stand-in for the forecast that would have to be available on *t−1*. Production accuracy with an issued weather forecast is unknown. |

## Reproduce and use

From the repository root in the pinned Python environment, run the following commands. The script reads the development portion of the joined daily file and the four 2020–2023 airport files under `data/raw/weather/`. Missing files require restoring the checked-in inputs. An invalid or incomplete date grid raises an error before fitting.

```powershell
.venv\Scripts\python src\forecast_experiments.py
.venv\Scripts\python -m pytest -q tests\test_forecast_experiments.py
```

- [Metrics and input names](validation_metrics.csv) includes training dates, ridge penalties, MAE, RMSE, MAPE, WAPE, sample size and percent skill against the seven-day mean.
- [Paired intervals](paired_mae_intervals.csv) gives signed gains, endpoints and resampling settings for each fold.
- [2023 daily series](validation_predictions.csv) and [2022 comparison series](comparison_predictions_2022.csv) contain actuals and predictions in kWh. Use `date` as the local target date.
- [2023 actual vs predicted chart](validation_actual_vs_predicted.png) shows the published weather-free reference and seven-day baseline for PERSON 02. The released forecasting table retains its original 32 selected features and three baseline columns. PERSON 03 owns model selection and final testing.
