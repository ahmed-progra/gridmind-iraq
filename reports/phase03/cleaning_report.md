# Phase 03 — Cleaning & Preprocessing Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Code:** [`src/data_cleaning.py`](../../src/data_cleaning.py) ·
**Walk-through:** [`notebooks/02_data_cleaning.ipynb`](../../notebooks/02_data_cleaning.ipynb) (executed) ·
**Tests:** [`tests/test_cleaning.py`](../../tests/test_cleaning.py)

## 1. Phase status

**Completed.** The pipeline turns `data/raw/` into `data/processed/` in one command,
checks itself with built-in assertions, and is covered by 4 tests. No raw file was
touched; no household row was removed; no reading was changed.
*Later correction (Phase 08):* the validator found the survey label `sigle` in
`household_attributes.window_type` (2 homes, a typo in the raw ESHED file); it is
now mapped to `single` and counted in `cleaning_log.json`. No reading changed.

```powershell
.venv\Scripts\python -I src\data_cleaning.py
```

## 2. Outputs (`data/processed/`)

| File | Rows × cols | Contents |
|---|---|---|
| `electricity/clean_household_daily.csv` | 259,350 × 10 | every raw reading + 6 `qa_*` flags + `eshed_house` |
| `electricity/clean_consumption.csv` | 1,995 × 6 | **WattWise target** `total_kwh` (sum of 130 homes) + daily QA counts |
| `electricity/household_attributes.csv` | 38 × 13 | ESHED survey attributes attached to the matching Erbil homes |
| `weather/clean_weather.csv` | 1,995 × 17 | ERA5-Land, NASA POWER and airport (GHCNh) daily weather, local days |
| `consumption_weather_daily.csv` | 1,995 × 22 | target + weather, one row per day |
| `cleaning_log.json` | — | row counts, flag counts, join check |

Master-prompt names map as: `clean_consumption.csv` → `electricity/clean_consumption.csv`,
`clean_weather.csv` → `weather/clean_weather.csv`.

## 3. Decisions and why

| Topic | What the audit found | Decision | Why |
|---|---|---|---|
| Missing values | 0 in households, ERA5-Land, NASA POWER; 0.5% of days absent in GHCNh | nothing filled | Nothing is missing in the inputs we model with. Filling the airport series would invent "measurements". |
| Duplicates | 0 duplicate (date, home) keys, 0 duplicate rows | none removed; asserted on every run | The pipeline stops if a duplicate ever appears. |
| Zero readings | 471, specific to single homes (longest: home 38, 186 days in 2023) | kept; `qa_zero`, `qa_zero_run_7plus` (293 rows) | A zero is kept as recorded. Whether the home used nothing, was disconnected, or had a meter or processing fault cannot be told from the readings, so the flags assign no cause (corrected after Phase 11; this row first said "likely vacancy"). |
| Author-filled values | 240 rule matches + 2,975 off-grid values | kept; `qa_fill_rule_match`, `qa_off_0p002_grid`, `qa_possibly_filled` (3,212 rows) | We cannot know the true values, so we keep them and mark them for sensitivity checks. |
| High values | 497 above the home's Q3 + 3·IQR | kept; `qa_iqr3_high` | A high day can be real. |
| Embedded weather | not real daily weather | `weather_variant` dropped; station file not used | Phase 02 §3. |
| Units | kWh/day, °C, %, kWh/m²/day already consistent | names carry units (`_c`, `_pct`, `_kwh_m2_day`) | No conversion needed; units visible in every column name. |
| Time | households: local days; ERA5-Land requested in Asia/Baghdad; GHCNh is UTC | GHCNh shifted +3 h before daily aggregation | Iraq is UTC+3 all year; the coldest hour lands at 05:00 local, confirming it. |
| Joins | — | `validate="one_to_one"` + row-count asserts | Rows before/after the weather join: 1,995 / 1,995. |
| ESHED | same 38 homes | attributes attached via the audit's mapping, never added as homes | Avoids double counting. |

## 4. Results

**Nothing lost:** raw and clean households both hold 259,350 rows and
6,196,794.864 kWh in total. The daily totals equal the raw daily file (tolerance 10⁻⁶ kWh).

**Flags by year** (counts of household-days):

| Year | zero | zero run 7+ | fill-rule | off-grid | possibly filled | IQR high |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | 17 | 12 | 45 | 2,016 | 2,060 | 350 |
| 2021 | 68 | 38 | 48 | 69 | 117 | 53 |
| 2022 | 45 | 3 | 47 | 18 | 65 | 9 |
| 2023 | 197 | 186 | 37 | 104 | 140 | 14 |
| 2024 | 96 | 40 | 50 | 445 | 494 | 65 |
| 2025 | 48 | 14 | 13 | 323 | 336 | 6 |
| **Total** | **471** | **293** | **240** | **2,975** | **3,212** | **497** |

**Two cautions this table reveals:**
1. **2020 carries most flags.** 2,016 of the 2,975 off-grid values and 350 of the
   497 high values are in 2020.
2. **The IQR flag is confounded by the downward trend.** It compares each reading
   with the home's whole 5½-year history, so the high-consumption year 2020 looks
   "extreme" simply because later years are lower. Treat `qa_iqr3_high` as a
   rough marker; Phase 04 should judge outliers against a rolling window.

**Weather:** ERA5-Land and NASA POWER present on 100% of days; airport series on
99.5% (1,828 full days). Against full airport days: ERA5-Land bias −0.75 °C / MAE
1.03 °C; NASA POWER bias +0.11 °C / MAE 1.06 °C.

## 5. Leakage warning for model builders (PERSON 03)

All `qa_*` columns use information from **after** the day they describe (the
fill rule uses the following week; IQR uses the whole series). Use them to
*filter* or *weight* training days in a sensitivity analysis — never as features.
Safe inputs for forecasting are `total_kwh` history and weather columns, with
lags built in Phase 05.

## 6. Tests (`tests/test_cleaning.py`, all passing)

1. Each flag fires on a synthetic home built to trigger it, and flagging never
   changes a value.
2. The author-fill rule detects an exact same-weekday mean.
3. Every raw household reading appears unchanged in the processed file (outer
   join, no added or missing rows).
4. The joined daily table has 1,995 consecutive unique days, 130 homes each, and
   no gaps in the target or model weather.

## 7. Integration status

- **PERSON 03:** `consumption_weather_daily.csv` is a clean, gap-free daily table
  ready for feature engineering. The prototype's 5 raw CSVs are untouched.
- **PERSON 02:** units are in every column name; `qa_homes_*` counts can drive a
  daily data-quality indicator on the dashboard.

## 8. Next phase

**Phase 04 — Exploratory data analysis:** consumption over time (trend, the
2020–2024 decline, the winter peak, the Friday effect), temperature vs
consumption with ERA5-Land, a rolling-window outlier check, and household differences.
