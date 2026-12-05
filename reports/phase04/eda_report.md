# Phase 04 — Exploratory Data Analysis Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Source of every number:** [`notebooks/03_eda.ipynb`](../../notebooks/03_eda.ipynb) (executed) ·
[eda_findings.json](eda_findings.json) · [statistical_summary.csv](statistical_summary.csv) ·
charts in [eda_charts/](eda_charts/)

**Data:** the Phase 03 processed files — total daily consumption of 130 Erbil homes
(1,995 days, 2020-01-01 → 2025-06-17) and ERA5-Land daily weather.
**"Relative consumption"** = a day's total divided by its calendar-year mean; it
removes the long-term decline so weather and weekday effects can be compared
across years. Correlation never proves causation.

## 1. Phase status

**Completed.** Notebook, report, 10 charts and the statistical summary exist and
come from one executed run. Three findings are new data-quality issues (§5) that
change how Phase 05 and Phase 07 should work.

## 2. Key findings at a glance

| Question | Answer | Chart |
|---|---|---|
| Has consumption changed over time? | Yes — down ~27% (January–June 2020 → 2025); trend −258 kWh/day per year; but **not steady**: winter 2024/25 rebounded | 01 |
| Is the decline driven by a few homes? | No — 117 of 130 homes used less in 2024 than 2020 (median −26%); the top 20 homes account for 42% of the drop | 02 |
| When is consumption highest? | **Winter.** January 3,870 vs July 2,510 kWh/day; the winter/summer ratio grew from 1.20 (2020) to 1.64 (2024) | 03 |
| Does the weekday matter? | **Friday +5.6%** vs the yearly mean, about +7% vs other days every full year 2020–2024; **gone in 2025** | 04 |
| How does temperature relate? | Strongly **negative**: r = −0.63 (relative consumption vs mean temperature); +28% at 4–6 °C, −25% at 36–38 °C | 05 |
| What past days predict tomorrow? | Lag 1: r 0.70, lag 7: 0.66, lag 365: 0.44 — plus a **3-day cycle** (lags 3, 6, 9 higher) | 07 |

## 3. Findings in detail

### 3.1 Long-term change (charts 01, 02)

| Year | 2020 | 2021 | 2022 | 2023 | 2024 | 2025* |
|---|---:|---:|---:|---:|---:|---:|
| Mean kWh/day (all days) | 3,803 | 3,380 | 2,956 | 2,820 | 2,639 | 2,957 |
| Mean kWh/day (Jan–Jun only) | 4,044 | 3,909 | 3,133 | 3,319 | 2,674 | 2,957 |

\*2025 has January–June only; compare it with the Jan–Jun row.

- The decline is **broad**: 117 of 130 homes fell, half of them by more than 26%
  (middle half between −42% and −17%). It is not a few homes leaving.
- It is **not a straight line**: Jan–Jun 2023 was above 2022, and Jan–Jun 2025 is
  above 2024 after a strong winter. A model that assumes a fixed downward slope
  would be wrong in 2025.
- **Cause unknown.** Candidates — tariff changes, the KRG Runaki 24-hour supply
  programme, rooftop solar, efficiency, occupancy — are not in the data. We
  report the pattern without claiming a cause.

### 3.2 Seasons (chart 03)

Monthly mean (all years): Jan 3,870 · Feb 3,835 · Mar 3,448 · Apr 3,118 · May 3,079 ·
Jun 2,681 · **Jul 2,510 (lowest)** · Aug 2,582 · Sep 2,638 · Oct 2,679 · Nov 2,997 · Dec 3,564.

Metered household consumption in Erbil **peaks in winter**, the opposite of the
Gulf benchmarks. One possible reason, suggested by an independent preprint on the
same homes (Phase 01 §3), is that private generators carry some summer cooling
that the grid meters do not record. The data contain no generator or supply-hours
records to test it. The winter/summer ratio grew overall, with a dip in 2022
(winter/summer 1.20 → 1.52 → 1.47 → 1.55 → 1.64).

### 3.3 Weekdays (chart 04)

Relative to the yearly mean: Mon −0.5% · Tue −1.4% · Wed −1.7% · Thu −0.2% ·
**Fri +5.6%** · Sat +0.2% · Sun −2.0%. Friday — Iraq's weekend day, when families
are at home — is 7.0–7.5% above other days in every full year, but **−0.4% in
January–June 2025**. Something changed in 2025 (behaviour, supply, or how the
data were produced); we cannot tell which.

### 3.4 Temperature (charts 05, 11)

- Relative consumption vs ERA5-Land mean temperature: Pearson −0.63, Spearman −0.64.
  Raw totals give −0.54 (weaker because the trend adds noise).
- The relation is **monotonic and roughly linear from ~5 °C to ~38 °C**, flattening
  below ~6 °C. Heating degree-days (base 18 °C) correlate +0.59; cooling
  degree-days (above 24 °C) correlate −0.32 — **hotter summer days mean *less*
  metered use**, consistent with generator substitution.
- Within a single season the link is weak (r −0.17 winter to −0.41 autumn): most
  of the temperature signal is the seasonal cycle itself.
- A small unexplained bump at 26–28 °C (−3.8% vs −10% around it) — possibly a
  calendar effect such as spring holidays; not investigated further.

Across all 1,995 days, raw daily total consumption has Pearson correlation +0.484 with ERA5 mean relative humidity, −0.176 with ERA5 dew point, and −0.375 with NASA solar irradiance. These are descriptive full-series associations, influenced by season and trend. None measures a standalone forecast gain. Chart 10 shows coverage and quality flags; the missing counts are in the statistical summary.

### 3.5 Distributions (chart 06)

Daily totals are close to symmetric (skew 0.26; 718–5,788 kWh/day). Homes differ
a lot: mean use from 5.4 to 44.2 kWh/day (median 22.7); the top 10% of homes use
16.4% of the energy. Household-day readings are right-skewed (skew 1.14).

### 3.6 Household characteristics (38 ESHED homes, descriptive only)

Spearman correlation with a home's mean use: rooms +0.47, occupancy +0.38,
windows +0.38, AC reported +0.24. Larger, fuller homes use more — expected, but
38 homes cannot support stronger claims.

## 4. Implications for forecasting (input to Phase 05)

| Evidence | Feature recommendation |
|---|---|
| lag 1 r 0.70, lag 2 0.69, lag 7 0.66, lag 14 0.64 | lags 1, 2, 3, 7, 14 |
| 3-day cycle in 2020–2023 (§5.1) | smooth with rolling means (3, 7, 14, 28 days) instead of relying on single days |
| non-steady level, trend breaks | recent-level features (rolling 28/91-day mean) rather than a fixed yearly trend |
| lag 365 r 0.44 | optional; costs a full year of training history |
| strong, roughly linear temperature effect | ERA5-Land Tmean/Tmax/Tmin + heating degree-days; cooling degree-days optional |
| Friday effect (until 2024) | weekday indicators (Friday at minimum); watch 2025 |
| winter peak | month or seasonal (Fourier) terms |

All lags and rolling windows must be built **only from past days** (shifted before
rolling) — the EDA's centred windows are descriptive only.

## 5. New data-quality findings

### 5.1 A 3-day meter-reading cycle (2020–2023)
Autocorrelation peaks at lags 3, 6 and 9 (0.76, 0.74, 0.75 vs ~0.68 around them)
and day-to-day changes swing back and forth (lag-1 autocorrelation of changes −0.49,
also −0.49 for the median single home). Relative to its local 15-day level,
the records show a recurring three-day pattern. Its position relative to a fixed calendar drifts. The swing is 11–15% in 2020–2023 and 2–4% in 2024–2025. The readings alone cannot establish how much arose from metering, allocation, or household behaviour. The validation experiments compare lagged readings separated by multiples of three days.

### 5.2 The last four days are anomalous
14–17 June 2025: 1,892 / 1,878 / 1,718 / 1,763 kWh vs 2,554 on average over the
previous 14 days. 108 of 130 homes drop (median ratio 0.68), while the same
window in 2024 *rose* 8.6%. Most likely incomplete final readings.
**Evaluation protocol:** retain all four dates in the 534-day primary evaluation. The four-day exclusion defines a secondary sensitivity comparison only.

### 5.3 Outlier flags revisited (chart 08)
Judged against each home's own centred 91-day window, unusual high readings are
spread across years (2020: 28 · 2021: 64 · 2022: 31 · 2023: 74 · 2024: 95 ·
2025: 25), unlike the whole-history IQR flag (350 in 2020). The 2020 pile-up was
an artefact of the decline. For the daily total, 19 days sit more than 4 robust
standard deviations from their 29-day neighbourhood — 4 of them the anomalous
final days.

## 6. Statistical summary

[statistical_summary.csv](statistical_summary.csv) gives count, mean, standard
deviation, percentiles (5/25/50/75/95), skew and missing values for the target,
relative consumption, household readings and every weather variable. Highlights:
target mean 3,106 kWh/day (sd 852); ERA5-Land Tmean −1.6 … 39.1 °C, Tmax up to
46.8 °C; the airport series misses 9 days.

## 7. Integration status

- **PERSON 03:** §4 is the evidence base for features; §5.2 defines a sensitivity comparison;
  §5.1 sets realistic expectations for day-level accuracy.
- **PERSON 02:** charts 01, 03, 04 and 05 are presentation-ready (titles, units,
  labels). The winter peak (§3.2, §3.4) is the clearest insight for judges;
  present the generator explanation as an untested possibility.

## 8. Next phase

**Phase 05 — Feature engineering:** calendar, lag, rolling and weather features
built strictly from past data, each documented with its leakage check, then
feature selection inside chronological folds.
