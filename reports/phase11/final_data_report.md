# GridMind Iraq — PERSON 01 final data report

PERSON 01 prepared a reproducible data pipeline for next-day consumption forecasts across 130 Erbil households, a separately labelled transformer simulator, and handoff files for the dashboard and model owners. The full local release passed 502 data checks. On 365 validation days in 2023, the 28-input weather-free reference reduced mean absolute error by 6.63% versus the previous-seven-day mean. [Validation evidence](../phase08/data_quality_report.json) · [Forecast comparisons](../phase12/forecast_experiments.md) · [Owner’s two-minute demo](../phase12/owner_guide.md)

## 1. Source evidence

| Source | Nature and use | Scope or licence |
|---|---|---|
| Erbi-Red 2 v1 | Published meter archive, 130 homes × 1,995 days from 2020-01-01 to 2025-06-17 | Erbil household sample, CC BY 4.0 |
| ESHED-38 v2 | Survey attributes for 38 homes matched within the same sample | CC BY 4.0 |
| ERA5-Land via Open-Meteo and NASA POWER | Modelled daily weather, respectively the primary and fallback series | Recorded attribution requirements in the source register |
| NOAA GHCNh | Measured airport observations for comparison and ambient input to the simulator | Nine days without a temperature report. Simulated hourly ambient temperature includes gap fills. |
| ETDataset ETTh1/2 | Two measured Chinese transformer series with oil temperature and load channels | No fault labels. The reshaped copy stays local under CC BY-ND 4.0. |
| GridMind simulator v1.1 | Experimental transformer channels with injected event labels | Seed 42. Assumed ratings, hourly load profile and thermal parameters. |

The source review holds 41 candidate records: 36 researched and independently re-checked, plus 5 held datasets added on 2026-12-05 and checked against the held files. Both archived household workbooks match the size and SHA-256 supplied by Mendeley’s versioned file API. The extracted CSVs have their own fingerprints. Original download dates remain unknown for Erbi-Red 2, ESHED-38 and NASA POWER. The authors attribute the embedded station weather to the Ministry of Agriculture. Its station identity remains unresolved, and 726 of 735 daily profiles repeat across years. The forecasting table uses independent weather sources. [Publisher fingerprints](../phase12/publisher_workbooks.json) · [Source register and attribution](../../DATA_SOURCES.md)

## 2. What the meter records show

- Mean metered consumption fell 30.6% between the full calendar years 2020 and 2024, from 3,803 to 2,639 kWh/day. Of 130 homes, 117 declined. The cause remains unknown.
- January averaged 3,870 kWh/day and July 2,510 across available dates. The winter/summer ratio rose from 1.20 in 2020 to 1.64 in 2024, with a dip in 2022. Generator use or supply interruptions could affect the meter totals. The archive contains no independent measurements of either.
- Friday averaged about 7% above the other days in each full year through 2024. The difference was −0.4% in the partial 2025 period ending 17 June.
- Daily consumption relative to its calendar-year mean correlated with ERA5 mean temperature (Pearson −0.625). The correlation for raw totals was −0.544. Season and long-term changes influence both summaries.
- The three-day pattern had an 11–15% swing relative to the local level in 2020–2023. Its source is unresolved. In the final four days, 108 homes averaged below 85% of their preceding 14-day mean. The median ratio was 0.68.

These are descriptive findings about the sample. [Exploratory findings and definitions](../phase04/eda_findings.json)

## 3. Forecast results and limits

| Forecast | 2023 MAE, kWh | WAPE |
|---|---:|---:|
| Expanding mean of all earlier days | 751.41 | 26.64% |
| Previous seven-day mean | 383.41 | 13.59% |
| Weather-free reference, 28 inputs | 357.97 | 12.69% |
| Reference plus four realized target-day weather inputs | 357.33 | 12.67% |
| Experimental reference plus six cycle lags | 340.17 | 12.06% |

All rows cover the same 365 dates. The reference gained 25.44 kWh/day over the seven-day mean (paired 95% interval 4.69 to 46.34). The cycle-lag challenger gained a further 17.80 kWh/day (6.38 to 28.85). The weather gain was 0.65 kWh/day (−4.27 to 5.48), using reanalysis as a stand-in for an issued forecast. These are paired error comparisons from development data. The annual fits use history through 2022-12-31. The single-day demo uses history through 2023-12-15 and forecasts 2,816.7 kWh for the next day, when the 130 source rows total 2,741.886 kWh. [Metrics](../phase12/validation_metrics.csv) · [Paired intervals](../phase12/paired_mae_intervals.csv) · [Daily records](../phase12/validation_predictions.csv)

Earlier exploratory work inspected the full timeline, an earlier audit evaluated a fitted reference and a naive baseline on the holdout, and an older demo used one holdout date. This completion used development dates for forecast comparisons and demonstrations. PERSON 03 owns any future primary evaluation on all **534 days**. Each separate sensitivity comparison starts from those 534 days. Omitting the four unusual final days leaves **530**, and omitting nine possible-fill exposure days leaves **525**. [Protocol and prior exposure](../phase07/forecasting_data_report.md)

## 4. Data quality and reproducibility

| Deliverable | Evidence |
|---|---|
| Raw provenance | The two raw manifests record 75 fingerprints. The pipeline checks required inputs and verifies manifest-listed files when present. |
| Cleaning and integration | The pipeline preserves each household energy value, verifies daily totals, corrects two instances of a survey spelling error and joins weather on local dates. The source has 3,212 possible-fill flags and 471 zero readings. |
| Feature availability | The released 1,904 × 39 table has 32 retained features, three baseline columns, date, target, split and evaluation flag. Consumption lags end at the previous day. The optional four same-day weather fields require a forecast at issuance. |
| Feature leakage checks | A seeded test perturbs future inputs at 25 development cutoffs and checks exact equality of all earlier features. Potential information inherited from upstream fills remains. |
| Sensor simulation | Ten simulated assets × 8,784 hours = 87,840 rows, including 150 events of seven types, covering 4,145 asset-hours (4.72%). Of those labelled hours, 3,864 received normal threshold status. Across all rows, the thresholds produced 1,842 warnings and 163 alarms. |
| Validation | All 502 rules passed across nine tables, including 12 cross-file checks. Unit tests independently inject bad data and verify failures. |
| Build and dictionary | Eight pipeline stages produce 17 fingerprinted outputs, including the generated 177-entry dictionary. The [local completion record](../phase12/improvement_plan.md) gives the full-suite and clean-build evidence for this revision. |

About 13% (427 of 3,212) of the source readings flagged as possible fills equal the average of their immediate neighbours. If this reflects forward interpolation, a lag can contain some information from its target day. Such flagged energy averages 0.05%, 0.40% and 0.63% of yesterday’s total in train, validation and test, respectively, and reaches 22.5% on individual days. The shares measure energy exposure. The resulting forecast error or bias is unknown. The authors separately describe a same-weekday fill rule using the preceding and following weeks. [Handoff and sensitivity definition](../../DATA_HANDOFF.md)

The airport’s legacy flag records at least 18 temperature reports. Of 1,995 days, 1,828 passed that threshold and 1,808 had at least 18 distinct local hours with a quality-code-1 temperature. Repeated observations in an hour affect the former count. [Daily station coverage](../phase12/airport_temperature_coverage.csv)

## 5. Handoff and remaining work

PERSON 02 can load chart-ready predictions, display the baseline, attach the sample label and keep the synthetic badge on all equipment views. PERSON 03 can use the chronological forecast contract and the sensor protocol’s separate later-time and unseen-asset partitions. The proposed JSON fields require consumer agreement. Machine-readable schemas, sample commands and expected outputs are linked in the [handoff](../../DATA_HANDOFF.md), [schema guide](../../DATA_SCHEMA.md) and [owner guide](../phase12/owner_guide.md).

Raw meter logs could resolve the three-day pattern and source-side fills. Recorded supply hours and generator use could clarify the seasonal pattern and decline. An archive of issued weather forecasts would allow an operational weather comparison. A pilot with measured transformer channels and maintenance outcomes would support field evaluation. ETT and simulator results describe their own series, with the Erbil pattern itself used as an input to the simulator. Teammate acceptance, field deployment and distribution require separate owner actions. [Final checklist](final_project_data_checklist.md) · [Judges’ questions](technical_qa.md)

## 6. Phase completion report (master prompt §12)

| Part | Summary |
|---|---|
| 1. Phase status | **Completed locally.** The four Phase 11 deliverables exist: this report, the [competition presentation](competition_data_presentation.md), the [judges' Q&A](technical_qa.md) and the [checklist](final_project_data_checklist.md). Teammate acceptance is an owner action outside this phase; the work is on public `main` with hosted CI green (update of 2026-12-06). |
| 2. Work performed | Checked every claim against its evidence, wrote the judges' questions and answers, checked the master prompt's success criteria and prepared the presentation. The PERSON 01 completion added an 11-slide PowerPoint and a two-minute owner demo. |
| 3. Files created or modified | `reports/phase11/final_data_report.md`, `reports/phase11/competition_data_presentation.md`, `reports/phase11/technical_qa.md`, `reports/phase11/final_project_data_checklist.md`; from the completion: `reports/phase12/gridmind_person01.pptx`, `reports/phase12/owner_guide.md`, `src/owner_demo.py`. |
| 4. Real results | Pipeline: 502 of 502 checks and 17 reproducible outputs. Tests: 185 passed and 1 skipped in the working tree; 148 passed and 38 skipped in a clean clone, where git-excluded raw files are absent (2026-12-05). The 2023 forecast results are in §3. |
| 5. Data quality findings | §2 and §4: an unexplained 30.6% decline, a three-day pattern of unknown origin, possible fills (13% equal the mean of their neighbours), repeated weather profiles in the authors' station data, and gaps in airport coverage. |
| 6. Technical decisions | Report forecast results only on development dates and keep the 534-day period for the model owner. Label the simulator and the ETT series as non-field and non-Iraqi data. Present the weather-free model as a reference for PERSON 03 to beat. |
| 7. Remaining problems | The reserved period is not blind because of earlier exposure. One test needs the team prototype's data folder, so it is skipped unless `GRIDMIND_DATA` points to it (it passes when set; update of 2026-12-06). A blind estimate needs data collected after 17 June 2025. |
| 8. Next phase | Done 2026-12-06: committed, pushed and merged to `main`, hosted CI green. Next, PERSON 02 and PERSON 03 go through the handoff items. |
| 9. Integration status | See §5: PERSON 02 can build the dashboard views and PERSON 03 the models and backend from the documented contracts. |
