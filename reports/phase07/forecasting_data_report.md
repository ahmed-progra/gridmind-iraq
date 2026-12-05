# Phase 07 — Forecasting data readiness

The target is tomorrow’s total metered electricity consumption in kWh for 130 households in Erbil, Kurdistan Region of Iraq. Each forecast is issued at the end of the previous local day. The source records consumption daily. It does not measure citywide demand, supply capacity, unmet demand or hourly variation.

## 1. Files and feature availability

The [forecasting table](../../data/processed/forecasting/forecasting_ready_dataset.csv) contains 1,904 consecutive daily rows from 1 April 2020 through 17 June 2025. Each row has a date, target, 32 features, three baseline forecasts, split and `eval_exclude` flag (39 columns). The first 91 source days provide history for the longest rolling mean. All delivered forecast rows are complete. [Column contract](../../data/processed/forecasting/forecasting_schema.json) · [Dataset builder and scoring helpers](../../src/forecasting_dataset.py) · [Contract tests](../../tests/test_forecasting_dataset.py)

The 28 weather-free features use consumption through yesterday and the calendar for the target date. The four optional `wx_*` columns contain realized target-day ERA5-Land reanalysis. Their benchmark uses hindsight weather. An operational model would need the weather forecast available at issuance. Quality flags can use later readings and are excluded from the model inputs. Source-side filling may still carry information across days. [Feature availability and source limitations](../../DATA_HANDOFF.md) · [Weather attribution](../../DATA_SOURCES.md)

## 2. Chronological split and reserved evaluation

| Split | Inclusive dates | Rows | Mean daily target | Role |
|---|---|---:|---:|---|
| Train | 2020-04-01 to 2022-12-31 | 1,005 | 3,284 kWh | Fit the 2023 comparison models |
| Validation | 2023-01-01 to 2023-12-31 | 365 | 2,820 kWh | Compare the fixed-fit reference and challengers |
| Test | 2024-01-01 to 2025-06-17 | 534 | 2,739 kWh | Reserved for the model owner’s future evaluation |

The mean fell 14.1% from train to validation. An earlier audit evaluated a fitted reference and a naive baseline on the holdout, a prior demonstration used one holdout day, and exploratory analysis inspected all years. This completion used development dates for all forecast comparisons and demonstrations. A genuinely blind estimate would require subsequently collected data.

PERSON 03 can freeze a model choice, refit on train plus validation and use the following predeclared comparisons. The counts below describe eligible days. This completion produced no forecast scores for any of these groups. [Split configuration](../../data/processed/forecasting/temporal_split_config.json)

| Future evaluation | Eligible days | Selection |
|---|---:|---|
| Primary | **534** | All final-period days from `scoring_rows(df, "test")` |
| Final-readings sensitivity | **530** | Omit only the four days flagged by `eval_exclude` (14–17 June 2025). The median home’s four-day mean was about 32% below its previous 14-day mean. The cause is unconfirmed. |
| Possible-fill sensitivity | **525** | From the same 534 days, omit only the nine days selected by `sensitivity_mask`. At least five homes had a possible-fill flag on the target day or the preceding day. |

Each sensitivity starts with all 534 days. The protocol also proposes a separate monthly expanding-window comparison. For comparisons with the team prototype, match training dates, label availability and refit cadence for each forecast date. The prototype’s monthly refit uses an eight-day label delay. [Prototype comparison](../../DATA_HANDOFF.md)

## 3. Development benchmarks

All 2023 results below use the same 365 dates. Model parameters were fitted through 31 December 2022. Each baseline uses only readings available before its target day. The expanding historical mean uses every prior day from 1 January 2020, including warm-up history. Only the first three baseline columns are in the delivered table. The experiment script computes the historical baseline and the cycle-lag challenger separately. [Metrics and training cutoffs](../phase12/validation_metrics.csv) · [Daily predictions](../phase12/validation_predictions.csv)

| 2023 forecast | MAE, kWh | RMSE, kWh | MAPE | WAPE | MAE skill vs seven-day mean |
|---|---:|---:|---:|---:|---:|
| Yesterday | 504.29 | 652.26 | 18.76% | 17.88% | −31.53% |
| Same weekday last week | 554.03 | 707.29 | 20.75% | 19.64% | −44.50% |
| Previous seven-day mean | **383.41** | 490.71 | 14.57% | 13.59% | 0% |
| Expanding historical mean | **751.41** | 910.29 | 33.68% | 26.64% | −95.98% |
| Weather-free reference, 28 inputs | **357.97** | 457.67 | 13.95% | 12.69% | +6.63% |
| Reference plus four realized weather inputs | 357.33 | 455.47 | 14.08% | 12.67% | +6.80% |
| Weather-free reference plus six cycle lags | **340.17** | 441.28 | 13.23% | 12.06% | +11.28% |

The reference reduced mean absolute error by 25.44 kWh per day versus the seven-day mean (paired 95% interval 4.69 to 46.34). Adding lags at 6, 9, 12, 15, 18 and 21 days reduced it by a further 17.80 kWh (6.38 to 28.85). This challenger also improved on the reference in the retrospective 2022 comparison (366.56 versus 410.40 kWh). Its gains may depend on the recurring three-day pattern in these records. The four weather inputs improved 2023 MAE by 0.65 kWh (−4.27 to 5.48). The intervals use a paired 14-day block bootstrap on the development dates and describe differences in average error. [Experiment design and other candidates](../phase12/forecast_experiments.md) · [Paired intervals](../phase12/paired_mae_intervals.csv)

## 4. Metrics and handoff

MAE is average absolute error in kWh. RMSE gives larger misses more weight. MAPE averages absolute percentage errors and needs nonzero actuals. WAPE is 100 × total absolute error divided by total actual consumption. Skill is 100 × (1 − model MAE / seven-day baseline MAE), on identical dates. Use `evaluate(..., reference=baseline_mean7)` to reproduce the definitions.

PERSON 02 can display actuals, the reference and the seven-day baseline using the [2023 validation chart](../phase12/validation_actual_vs_predicted.png). PERSON 03 owns model choice and any future final-period evaluation. The [owner guide](../phase12/owner_guide.md) traces a single validation day with a daily refit through the previous day. That cutoff differs from the one used for the annual chart.

To rebuild the table and reproduce the development benchmarks from the repository root:

```powershell
.venv\Scripts\python.exe src\forecasting_dataset.py
.venv\Scripts\python.exe src\forecast_experiments.py
```

## 5. Phase completion report (master prompt §12)

| Part | Summary |
|---|---|
| 1. Phase status | **Completed.** The four Phase 07 deliverables exist: the forecasting table, its schema, the split configuration and this report. The validator passes 96 checks on the table, and `tests/test_forecasting_dataset.py` has 11 passing tests (2026-12-05). |
| 2. Work performed | Built a consecutive daily table with 32 features, three baselines, a split column and an evaluation flag (§1). Fixed a chronological split and three predeclared future comparisons (§2). Compared baselines, the weather-free reference and challengers on identical 2023 dates (§3). |
| 3. Files created or modified | `src/forecasting_dataset.py`, `tests/test_forecasting_dataset.py`, `data/processed/forecasting/forecasting_ready_dataset.csv`, `data/processed/forecasting/forecasting_schema.json`, `data/processed/forecasting/temporal_split_config.json`, `reports/phase07/forecasting_data_report.md`. The development benchmarks were added in the PERSON 01 completion: `src/reference_forecast.py`, `src/forecast_experiments.py`, `tests/test_reference_forecast.py`, `tests/test_forecast_experiments.py` and their outputs in `reports/phase12/` (metrics, daily predictions, 2022 comparison, paired intervals and chart). |
| 4. Real results | 1,904 rows × 39 columns with no missing values, split 1,005 / 365 / 534 into train, validation and test. 2023 MAE: 383.41 kWh for the seven-day mean, 357.97 for the weather-free reference (6.63% lower) and 340.17 for the cycle-lag challenger. No forecast was scored on the 534 reserved days in this completion. |
| 5. Data quality findings | The mean fell 14.1% from train to validation. Possible source-side fills can carry a little next-day information into lags. The four final days are unusual (`eval_exclude`). The `wx_*` fields are realized reanalysis, not issued forecasts. |
| 6. Technical decisions | A chronological split mirrors a forecast issued at the end of the previous day. The weather-free model is the reference because issued weather forecasts were not archived. Every comparison uses identical dates, and the intervals use a paired 14-day block bootstrap because daily errors are autocorrelated. Each sensitivity starts from all 534 days and drops only the days selected by the rule written in the split configuration. |
| 7. Remaining problems | Earlier exploratory work and an earlier audit saw the reserved period, so it is not a blind test. Upstream fills cannot be undone. The proposed forecast record leaves `lower_kwh` and `upper_kwh` empty; per-day uncertainty belongs to PERSON 03. |
| 8. Next phase | Phase 08 validates every table. Within the project, PERSON 03 freezes a model, refits on train plus validation and evaluates once on the 534 days. |
| 9. Integration status | PERSON 03 can select rows with `scoring_rows` and score with `evaluate` from `src/forecasting_dataset.py`. PERSON 02 can chart actuals, the reference and the seven-day baseline from the 2023 validation files. |
