# Phase 07 — Forecasting Data Readiness Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Code:** [`src/forecasting_dataset.py`](../../src/forecasting_dataset.py) ·
**Tests:** [`tests/test_forecasting_dataset.py`](../../tests/test_forecasting_dataset.py)
**Deliverables (in `data/processed/forecasting/`):**
`forecasting_ready_dataset.csv` (1,904 rows × 39 columns) ·
`temporal_split_config.json` · `forecasting_schema.json`

```powershell
.venv\Scripts\python src\forecasting_dataset.py
```

## 1. Phase status

**Completed.** The WattWise forecasting data is ready for PERSON 03: one table,
one split definition, one schema, one shared scoring module, all tested. The
test period was not used for any decision in this phase.

## 2. The forecasting task (defined from the actual data)

| Question | Answer |
|---|---|
| What is predicted? | **Electricity consumption** (metered energy used), not demand or supply capacity |
| Target column | `total_kwh` — sum of the 130 households' daily readings |
| Unit | kWh per day |
| Geography | 130 households in Erbil, Kurdistan Region of Iraq (not the city, not Iraq) |
| Frequency | daily — the source has no hourly data, so **no hourly forecasting is claimed** |
| Horizon | 1 day: at the end of day *t−1*, forecast day *t* |
| Issued with | consumption up to day *t−1*, the calendar of day *t*, and (optionally) a weather forecast for day *t* |

Daily is the right resolution: the meters provide cumulative daily readings, and
a next-day total is what a distribution planner or the GridCopilot agent can
act on ("tomorrow will be ~12% above this week's average").

## 3. The dataset

`forecasting_ready_dataset.csv` — one row per target day, 2020-04-01 → 2025-06-17:

| Columns | Count | Notes |
|---|---:|---|
| `date`, `total_kwh` | 2 | key and target |
| retained features | 32 | the Phase 05 selection (lags, rolling, calendar, 4 optional weather) |
| `baseline_lag1`, `baseline_lag7`, `baseline_mean7` | 3 | ready-made reference forecasts |
| `split`, `eval_exclude` | 2 | chronological split and evaluation mask |

- **No missing values, no gaps:** the first 91 days of 2020 are dropped because
  the 91-day rolling level needs that much history (tested).
- **No leakage:** every feature uses days ≤ *t−1* (Phase 05 truncation tests);
  Phase 03 `qa_*` flags are absent (tested).
- **Weather is optional.** The 4 weather features need a weather forecast in real
  use; Phase 05 showed they change the error by about 0.1 kWh.

## 4. Temporal split

| Split | Dates | Days in primary score | Days in secondary check | Mean target | Use |
|---|---|---:|---:|---:|---|
| train | 2020-04-01 → 2022-12-31 | 1,005 | 1,005 | 3,284 kWh | fitting |
| validation | 2023-01-01 → 2023-12-31 | 365 | 365 | 2,820 kWh | model comparison and tuning |
| test | 2024-01-01 → 2025-06-17 | **534** (all days) | 530 (without the 4 anomalous final days) | 2,739 kWh | **one final score** on all 534 days, plus the 530-day check |

*Corrected after Phase 11:* this table first listed 530 test days as the only
scored days. The primary test score covers all 534 days; the 530-day figure is
the secondary check.

- **Chronological, never shuffled.** A random split would let the model learn from
  days *after* the ones it predicts.
- **Level shift between splits:** the mean falls 14% from train to validation.
  Models must follow the recent level (the rolling-mean features do).
- **Four days excluded from scoring:** 2025-06-14 → 06-17, where 108 of 130 homes
  drop ~32% at once (Phase 04 §5.2), most likely incomplete final readings.
  *Changed after Phase 07:* they are now flagged only. The primary test score
  covers all 534 days, and a secondary score drops these 4 (`DATA_HANDOFF.md` §1.2).
- **Same years as the team prototype** (tune ≤ 2022, calibrate 2023, hold out
  2024 → mid-2025). The prototype's holdout includes the four anomalous days, as
  our primary score now does. *Corrected after Phase 11:* the same dates do
  **not** by themselves make results comparable. The prototype's production
  model refits every month on labels up to 8 days before the month starts,
  while our protocol fits once through 2023-12-31. A fair comparison needs the
  same information cutoff for each target day (`DATA_HANDOFF.md` §1.7).
- **Households:** the target is the aggregate of all homes, so only future-period
  evaluation applies; an "unseen household" test is not meaningful here.

**Recommended protocol** (also in `temporal_split_config.json`): select on
validation; refit the chosen setup on train + validation; score once on test;
also report an expanding-window test that refits monthly using only earlier data,
which is how the system would run in practice.

**Honesty note.** Model-related decisions — feature selection and baselines — used
train and validation only. However, the Phase 02 audit and Phase 04 EDA described
*all* years, including 2024–2025, and the four-day exclusion comes from that
review. The test period is therefore unseen by any model choice, but not unseen by
the analysts; we report this rather than claim a perfectly blind test.

## 5. Baselines

A model is only useful if it beats simple rules on the same days and horizon.

| Baseline (validation 2023, 365 days) | MAE | RMSE | MAPE | WAPE | Skill vs mean-of-7 |
|---|---:|---:|---:|---:|---:|
| yesterday (`baseline_lag1`) | 504.3 | 652.3 | 18.76% | 17.88% | −31.5% |
| same weekday last week (`baseline_lag7`) | 554.0 | 707.3 | 20.75% | 19.64% | −44.5% |
| **mean of the last 7 days (`baseline_mean7`)** | **383.4** | **490.7** | **14.57%** | **13.59%** | 0% |

`baseline_mean7` is the reference every model must beat. For context, the
Phase 05 ridge model on this table's 32 features reaches MAE 357.3 on the same days
(skill +6.8%; 357.1 with all 39 features, re-checked in Phase 11).
A historical-average baseline was rejected: with a 27% decline, the all-time
average is biased high.

## 6. Metrics (all in `forecasting_dataset.py`, tested on a hand-checked example)

| Metric | What it tells you | Why it is valid here |
|---|---|---|
| MAE (kWh) | average size of the error, in kWh | always |
| RMSE (kWh) | like MAE but punishes large misses more | always |
| MAPE (%) | average error as a % of the actual day | target never near 0 (minimum 718 kWh); the function refuses zeros |
| WAPE (%) | total error ÷ total consumption | robust summary for the dashboard |
| skill vs reference (%) | 1 − MAE / MAE(baseline_mean7) | shows whether the model beats the simple rule |

Use `scoring_rows(df, split)` to pick the rows to score. *Changed after Phase 07:*
it now returns every day of the split (the primary test score covers all 534 days);
`exclude_anomalous=True` applies the four-day exclusion for the secondary score
(`DATA_HANDOFF.md` §1.2).

## 7. Integration status

- **PERSON 03:** load `forecasting_ready_dataset.csv`, train on `split == "train"`,
  compare on validation with `evaluate(..., reference=baseline_mean7)`, score test
  once. Expected order of magnitude on 2023: ~12–13% WAPE; a part of day-level
  error is meter-reading noise (Phase 04 §5.1).
- **PERSON 02:** actual-vs-predicted charts should show `baseline_mean7` too, and
  label the forecast "130 Erbil households, daily".

## 8. Next phase

**Phase 08 — Data validation & QA:** reusable validation rules (required columns,
types, ranges, duplicates, temporal continuity, units, synthetic flags) over every
output dataset, gathered in `data_validation.py` with a validation report.
