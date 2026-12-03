# GridMind Iraq — Final Data Report (PERSON 01)

**Role:** PERSON 01 — data engineering, data science, forecasting data preparation
**Date:** 2026-12-01 · **Repository state:** every phase committed locally, nothing pushed

## Summary

PERSON 01 built the data layer of GridMind Iraq. Twelve phases (00–11) took the
work from scattered files of unknown reliability to a **hash-locked, audited,
cleaned, leakage-checked, validated and documented data foundation**, rebuilt
by one command in about 15 seconds. It feeds:
- **WattWise AI:** next-day forecast of the daily electricity consumption of
  130 Erbil homes;
- **GridGuard AI:** transformer anomaly detection on clearly labelled
  synthetic sensors, plus a real benchmark;
- **the team's dashboard and GridCopilot agent:** KPIs, data-quality
  indicators and machine-readable metadata.

The work found and documented every serious data problem instead of hiding it.
In this final review it also found and quantified a subtle leak inherited from
the data publisher.

## 1. Data foundation

| Source | Nature | Role | Licence |
|---|---|---|---|
| Erbi-Red 2 (Mendeley, DOI 10.17632/hppjx6bmw3.1): 130 homes × 1,995 days, 2020-01-01 → 2025-06-17 | real, measured smart meters | WattWise target and features | CC BY 4.0 |
| ESHED-38 (Mendeley): the same 38 homes as Erbil IDs 107–149 | real survey | household attributes only (never as extra homes) | CC BY 4.0 |
| ERA5-Land via Open-Meteo | modelled reanalysis | primary weather | CC BY 4.0, attribution link |
| NOAA GHCNh, Erbil International Airport | measured station | weather ground truth; real ambient temperature for the synthetic sensors | CC0 |
| NASA POWER | modelled | fallback weather | CC BY 4.0 |
| ETDataset ETTh1/2 (China) | real, measured transformers | GridGuard reality check | CC BY-ND 4.0 (reshaped copy kept local) |
| GridMind synthetic sensors (seed 42) | **synthetic** | GridGuard development and benchmark | ours |

36 candidate sources were researched and checked (`reports/phase01/`). The rejected
ones and the reasons are documented, among them the Erbil "station" weather
embedded in the household file: unknown origin, and 726 of 735 daily profiles
repeat across years. Full provenance: [`DATA_SOURCES.md`](../../DATA_SOURCES.md).

## 2. What the data says

- **Consumption is falling:** −30.6% between the full years 2020 and 2024
  (3,803 → 2,639 kWh/day); 117 of 130 homes declined. The cause is not in the
  data, and we do not claim one.
- **Winter, not summer, is the peak** (January 3,870 vs July 2,510 kWh/day). The
  winter/summer ratio grew from 1.20 to 1.64. Hotter summer days mean *less*
  metered use, consistent with cooling running on private generators that grid
  meters never see.
- **Friday**, Iraq's weekend day, is about 7% above other days in 2020–2024, but
  not in 2025.
- **Temperature** explains much of the seasonal cycle (r = −0.63), but adds almost
  nothing on top of recent consumption: 0.6 kWh of MAE (28 weather-free inputs
  358.0 vs 357.3 with weather).
- **Data quality:**
  - a 3-day meter-reading cycle in 2020–2023;
  - 1.2% of household-days flagged as possible fills (suspected, not proven);
  - the 4 final days are anomalous (108 of 130 homes drop ~32% at once).

## 3. What was built

| Output | Numbers |
|---|---|
| Hash-locked raw snapshot | 75 files with SHA-256 fingerprints and provenance labels; raw data never edited |
| Cleaning | problems become `qa_*` flags, nothing is deleted; one survey typo fixed; every join asserts its row count |
| Forecasting-ready table | 1,904 days × 39 columns: 32 leakage-safe features, 3 baselines, chronological split (train 1,005 / validation 365 / test 534 days), evaluation mask |
| Synthetic sensors | 87,840 hourly rows, 10 transformers, 150 injected anomaly events (4.72% of hours), every row `is_synthetic = 1`; fixed thresholds miss 93% of anomalous hours |
| Validation | 441 rules (units, ranges, categories, keys, continuity, provenance, leakage, cross-file and geographic consistency), all passing |
| Pipeline | `python src/data_pipeline.py`: 8 steps, ~15 s, stops at the first problem, records a SHA-256 version of all 17 outputs |
| Documentation | data dictionary of 177 columns (generated and tested), sources, schema and contracts, handoff guides, pipeline guide |
| Tests | 120 passing (+1 that runs when the prototype's data folder is given) |

Reference scores on the 2023 validation year:
- best simple rule (mean of the last 7 days): **MAE 383.4 kWh, WAPE 13.6%**;
- ridge on the 28 weather-free inputs (the recommended default):
  **MAE 358.0 kWh**, 6.6% better;
- the same with the 4 same-day weather features: MAE 357.3 kWh, 6.8% better.

The primary test evaluation covers all 534 test days. `src/reference_forecast.py`
gives one exact, tested forecast (2024-01-01: 3,269.0 kWh) for end-to-end checks.

Day-to-day noise from the reading cycle limits how far any model can go.

## 4. Final review (Phase 11)

| # | Area | Verdict | Evidence | Remaining risk |
|---|---|---|---|---|
| 1 | Source credibility | **Sound** | peer-archived datasets with DOIs; licences checked; weather sources compared against the airport station (ERA5 MAE 1.03 °C) | Erbi-Red 2 has no data article; the publisher's fill method is undocumented |
| 2 | Data quality | **Sound, flagged** | 441 rules pass; QA flags quantify every known issue | plausibility ≠ correctness inside physical ranges |
| 3 | Completeness | **Complete for its scope** | 130 homes on all 1,995 days; weather complete (GHCNh: 9 days without reports, declared) | no hourly consumption; no real Iraqi transformer telemetry |
| 4 | Cleaning logic | **Sound** | flag, don't delete; raw readings unchanged; joins asserted; totals equal the raw daily file | — |
| 5 | Feature methodology | **Sound** | shift-then-roll; selection on validation only; ridge result reproduced exactly (357.3) | weather features need a forecast in production |
| 6 | Synthetic transparency | **Sound** | separate folder, `is_synthetic` enforced, assumptions labelled ASSUMED or "recalled, not verified" | IEC 60076-7 constants not checked against the standard text |
| 7 | Forecasting readiness | **Ready** | table, split config, schema, shared metrics, baselines, sensitivity protocol | the level shift between splits (−14%) |
| 8 | Leakage prevention | **Sound, one inherited residual** | perturbation test: 0 change in any past feature; QA flags excluded | publisher interpolations: see §5 |
| 9 | Reproducibility | **Proven** | fresh clone + fresh environment rebuilds all 17 outputs byte-identically; notebooks re-execute identically | — |
| 10 | Integration readiness | **Ready, to confirm** | stable paths, `load()`, validator API, proposed output records aligned with the prototype | contracts not yet confirmed by PERSON 03 |
| 11 | Documentation | **Complete** | 25 Markdown documents, 0 broken links; generated dictionary tested against the data | — |
| 12 | Limitations | **Reported** | 12 items in [`DATA_HANDOFF.md`](../../DATA_HANDOFF.md) §3 | — |

### What the review verified, independently of earlier phases

1. **Fresh-clone reproducibility.** I cloned the repository, built a new
   environment from `requirements.txt` and ran the tests and the pipeline:
   - tests passed both before and after the build;
   - all 441 rules passed;
   - git found every rebuilt output byte-identical to the committed one.
2. **Leakage, by a new method.** At 25 random cut-off days, all future
   consumption and weather were scrambled. No feature on or before the cut-off
   changed (maximum change: 0).
3. **Analysis reproducibility.** The Phase 05 ridge configuration, fitted on
   the delivered table, gives validation MAE 357.33 (reported: 357.3).
4. **Notebooks.** All four re-execute. The two that write report files rewrote
   them byte-identically.
5. **Repository hygiene:**
   - 0 broken links;
   - no secrets;
   - largest file 17.8 MB;
   - the 4 Erbil files shared with the team prototype still match its pinned hashes.

## 5. Issues found in the final review, and what was done

| Issue | Action |
|---|---|
| **Inherited forward information.** 14% of the readings flagged as possible fills equal the mean of the day before and the day after, so the next target day's `lag_1` contains a little of the future. Measured: 0.05% / 0.40% / 0.63% of yesterday's total (train / validation / test), at most ~9 kWh/day on average against an MAE near 380 kWh, but up to 22.5% on single days | quantified; added `forecasting_dataset.sensitivity_mask` (flags 9 test days) and a with/without protocol in `temporal_split_config.json`. The days stay in the test set, because removing them after looking would be cherry-picking |
| Phase 07 report quoted the all-features ridge score (357.1, +6.9%) for the 32-feature table | corrected to 357.3, +6.8% |
| Two notebooks used a pandas accessor deprecated in pandas 3, and their warning output stored a local user path | code fixed; notebooks re-executed; outputs identical; no personal path remains |
| Two deliverable names differed from the master prompt | renamed to `tests/test_data_pipeline.py` and `reports/phase08/validation_report.md` |
| Raw files from sources that forbid or do not grant redistribution were tracked in git | before the public push, the 30 files were removed from every commit and kept local only (checklist §4) |

## 6. Known limitations (summary)

The full list is in [`DATA_HANDOFF.md`](../../DATA_HANDOFF.md) §3.
- 130 homes in one city, not Iraq. Metered consumption, not true demand.
- Daily resolution only.
- A structural decline that makes the test period differ from training.
- The sensor data are synthetic, with assumed parameters.
- The real sensor benchmark is from China.
- The test period was seen in exploratory analysis, though never in modelling
  decisions.

## 7. Future improvements

| Priority | Improvement | Why |
|---|---|---|
| 1 | Real Iraqi transformer telemetry (a pilot with a KRG or federal distribution company: oil temperature, load, voltage, plus maintenance logs as labels) | replaces synthetic data for GridGuard; real labels |
| 2 | Raw meter logs, or hourly smart-meter data, from the Erbi-Red 2 authors or the utility | removes the reading-cycle noise and the inherited interpolation leak; enables hourly forecasting |
| 3 | Supply-hours data (KRG Runaki programme, generator use) | explains "metered ≠ needed" and the decline |
| 4 | Archived weather *forecasts* (Open-Meteo historical forecast API) | makes same-day weather features honest in backtests |
| 5 | More homes and governorates, especially federal Iraq | moves beyond one city |
| 6 | Scheduled ingestion, drift monitoring and alerting on the 441 rules | turns the batch pipeline into a live service |
| 7 | A licence-clean public subset (with `DATA_SOURCES.md` attributions) | allows an open repository and judging |
| 8 | Data versioning beyond hashes (DVC or object storage) once data outgrows git | today's 107 MB fits git; tomorrow's may not |

## 8. Phase 11 completion report

- **Status:** Completed. All four deliverables exist and every figure in them was
  checked against files or re-computed.
- **Files created:** `reports/phase11/final_data_report.md`,
  `competition_data_presentation.md`, `technical_qa.md`,
  `final_project_data_checklist.md`.
- **Files modified:**
  - `src/forecasting_dataset.py` (sensitivity mask);
  - `tests/test_forecasting_dataset.py`, `tests/test_data_dictionary.py`;
  - notebooks 01 and 03;
  - `DATA_HANDOFF.md`, `DATA_SCHEMA.md`, `README.md`;
  - Phase 07 and Phase 10 reports;
  - `temporal_split_config.json` and `output_manifest.csv` (rebuilt by the pipeline).
- **Files renamed:** `test_pipeline.py` → `tests/test_data_pipeline.py`;
  `data_validation_report.md` → `reports/phase08/validation_report.md`.
- **Real results:** as in §4–5. Pipeline 441/441 rules; 120 tests pass.
- **Remaining problems:**
  - PERSON 03 to confirm the output contracts;
  - three sources (Erbi-Red 2, ESHED-38, NASA POWER) without recorded download dates.
- **Next:** hand over to PERSON 02 and PERSON 03 and rehearse the presentation
  (`competition_data_presentation.md`).
- **Integration status:** PERSON 03 and PERSON 02 can use every output today
  ([`DATA_HANDOFF.md`](../../DATA_HANDOFF.md)).
