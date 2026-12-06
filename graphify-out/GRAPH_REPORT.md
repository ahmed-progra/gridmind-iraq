# Graph Report - F and A  (2026-12-06)

## Corpus Check
- 71 files · ~165,503 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 621 nodes · 868 edges · 41 communities (38 shown, 3 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 48 edges (avg confidence: 0.74)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5ec15eaf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- snapshot_raw_data.py
- test_raw_manifest.py
- 2. Raw snapshot — `data/raw/` (61 files, 108.1 MB)
- Phase 01 — Dataset Research Report
- cleaning_pipeline.py
- Phase 00 — Initial Technical Report
- Phase 02 — Data Audit Summary
- Phase 03 — Cleaning & Preprocessing Report
- add_household_flags
- GridMind Iraq — Data Layer (PERSON 01)
- download_external.py
- Phase 05 — Feature Analysis Report
- build_features
- generate_sensor_data.py
- Phase 06 — Synthetic Sensor Data Documentation
- Phase 06 — Sensor & Equipment Data Research
- Phase 07 — Forecasting Data Readiness Report
- data_validation.py
- Phase 00 — Initial Technical Report
- Phase 08 — Data Validation & QA Report
- GridMind Iraq — Data Dictionary
- Phase 09 — Data Documentation & Handoff Report
- GridMind Iraq — Data Schema & Contracts
- Audit addendum: what is still open
- GridMind Iraq — Data Pipeline Documentation
- Phase 08 — Data Validation & QA Report
- Phase 09 — Data Documentation & Handoff Report
- GridMind Iraq — Final Project Data Checklist (PERSON 01)
- GridMind Iraq — Technical Q&A for the Judges (data layer)
- Phase 10 — Final Data Pipeline Report
- test_forecasting_dataset.py
- GridMind Iraq — PERSON 01 final data report
- Next-day forecasting experiments
- PERSON 01 local completion record
- GridMind Iraq — Data Sources & Provenance
- Phase 07 — Forecasting data readiness
- Phase 08 — Data validation and QA
- Demonstrating the PERSON 01 data layer
- airport_coverage.py
- checkpoint.md
- verify.py

## God Nodes (most connected - your core abstractions)
1. `generate()` - 15 edges
2. `Phase 01 — Dataset Research Report` - 12 edges
3. `build_features()` - 11 edges
4. `GridMind Iraq — Data Layer (PERSON 01)` - 11 edges
5. `Phase 00 — Initial Technical Report` - 11 edges
6. `cross()` - 10 edges
7. `GridMind Iraq — Data Dictionary` - 10 edges
8. `GridMind Iraq — Data Pipeline Documentation` - 10 edges
9. `Phase 02 — Data Audit Summary` - 10 edges
10. `Phase 06 — Synthetic Sensor Data Documentation` - 10 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `station()`  [INFERRED]
  scripts/airport_coverage.py → src/catalog.py
- `test_fill_rule_detects_same_weekday_mean()` --calls--> `add_household_flags()`  [INFERRED]
  tests/test_cleaning.py → src/data_cleaning.py
- `test_flags_on_synthetic_home()` --calls--> `add_household_flags()`  [INFERRED]
  tests/test_cleaning.py → src/data_cleaning.py
- `test_missing_or_duplicate_calendar_day_is_rejected()` --calls--> `build_features()`  [INFERRED]
  tests/test_features.py → src/feature_engineering.py
- `test_no_quality_flags_and_known_splits()` --calls--> `build_features()`  [INFERRED]
  tests/test_features.py → src/feature_engineering.py

## Import Cycles
- None detected.

## Communities (41 total, 3 thin omitted)

### Community 0 - "snapshot_raw_data.py"
Cohesion: 0.43
Nodes (7): csv_shape(), main(), Path, r"""Snapshot GridMind Iraq raw data into data/raw/ and write a SHA-256 manifest., (data rows, columns) for a CSV file; blanks for any other file type., sha256(), snapshot()

### Community 1 - "test_raw_manifest.py"
Cohesion: 0.47
Nodes (5): Path, Raw data must never change.  1. Every file in data/raw/raw_manifest.csv and do, sha256(), test_matches_prototype_pins(), test_raw_file_unchanged()

### Community 2 - "2. Raw snapshot — `data/raw/` (61 files, 108.1 MB)"
Cohesion: 0.08
Nodes (28): build(), evaluate(), mae(), mape(), _metric_pair(), DataFrame, Series, r"""GridMind Iraq - Phase 07 forecasting-ready dataset, split config, schema and (+20 more)

### Community 3 - "Phase 01 — Dataset Research Report"
Cohesion: 0.14
Nodes (13): 10. Integration status, 11. Next phase, 1. Phase status, 2. Method, 3. What we learned about the data we already hold, 4. Selected datasets, 5. Why international data does not represent Iraq, 6. Licence consequences for publishing (important before any push) (+5 more)

### Community 4 - "cleaning_pipeline.py"
Cohesion: 0.16
Nodes (17): add_household_flags(), clean_households(), clean_weather(), daily_totals(), household_attributes(), DataFrame, r"""GridMind Iraq - Phase 03 cleaning pipeline: data/raw -> data/processed.  R, ESHED survey attributes attached to the 38 matching Erbil homes (no double count (+9 more)

### Community 5 - "Phase 00 — Initial Technical Report"
Cohesion: 0.07
Nodes (25): 10. What this phase teaches, 1. Phase status, 2. Work performed, 3. Files created, 4. Real results (measured on 2026-11-30), 5. Data-quality findings (to resolve in Phase 02, before any modelling), 6. Technical decisions and why, 7. Remaining problems (+17 more)

### Community 6 - "Phase 02 — Data Audit Summary"
Cohesion: 0.18
Nodes (10): 1. Phase status, 2. Erbil households — the forecasting data, 3. Weather, 4. Equipment, 5. Statistics and benchmarks, 6. Quality scores, 7. Decisions carried into Phase 03 (cleaning), 8. Integration status (+2 more)

### Community 7 - "Phase 03 — Cleaning & Preprocessing Report"
Cohesion: 0.22
Nodes (9): 1. Phase status, 2. Outputs (`data/processed/`), 3. Decisions and why, 4. Results, 5. Leakage warning for model builders (PERSON 03), 6. Tests (`tests/test_cleaning.py`, all passing), 7. Integration status, 8. Next phase (+1 more)

### Community 8 - "add_household_flags"
Cohesion: 0.11
Nodes (18): 1. Phase status, 2. Key findings at a glance, 3.1 Long-term change (charts 01, 02), 3.2 Seasons (chart 03), 3.3 Weekdays (chart 04), 3.4 Temperature (charts 05, 11), 3.5 Distributions (chart 06), 3.6 Household characteristics (38 ESHED homes, descriptive only) (+10 more)

### Community 9 - "GridMind Iraq — Data Layer (PERSON 01)"
Cohesion: 0.16
Nodes (10): 30-second pitch, GridMind Iraq | Competition presentation, Speaker notes, A. The questions from the brief, B. Harder questions to expect, GridMind Iraq — Technical Q&A for the Judges (data layer), Disposition against the candidate, PERSON 01 audit findings (+2 more)

### Community 10 - "download_external.py"
Cohesion: 0.25
Nodes (6): fetch(), main(), Path, r"""Download the external datasets selected in Phase 01 into data/raw/ and recor, sha256(), Restoring an archived source must preserve the original pin, including on failur

### Community 11 - "Phase 05 — Feature Analysis Report"
Cohesion: 0.17
Nodes (12): 1. Phase status, 2. The forecasting task, 3. The features, 4. Original Phase 05 selection experiment (validation year 2023), 5. Selection rule and outcome, 6. Integration status, 7. Next phase, Additional candidate groups (+4 more)

### Community 12 - "build_features"
Cohesion: 0.17
Nodes (15): build_features(), DataFrame, r"""GridMind Iraq - Phase 05 feature engineering for next-day consumption foreca, consumption_weather_daily.csv -> features/engineered_dataset.csv., daily: data/processed/consumption_weather_daily.csv (one row per day)., run(), Phase 05: features use no future information., A feature that peeks at the future would change when later days are removed. (+7 more)

### Community 13 - "generate_sensor_data.py"
Cohesion: 0.10
Nodes (32): DatetimeIndex, ndarray, daily_load_factor(), erbil_ambient(), generate(), hourly_shape(), prepare_real_ett(), DataFrame (+24 more)

### Community 14 - "Phase 06 — Synthetic Sensor Data Documentation"
Cohesion: 0.18
Nodes (11): 1. Phase status, 2.1 Choosing anomaly types and the anomalous share (added after Phase 11), 2. How to regenerate, 3. How a reading is made (one asset, one hour), 4. Injected anomalies, 5. Quality checks on the generated data (default run, seed 42), 6. Assumptions and limits (read before using the data), 7. Provenance rules (+3 more)

### Community 15 - "Phase 06 — Sensor & Equipment Data Research"
Cohesion: 0.33
Nodes (5): 1. What GridGuard AI needs, 2. Real data found and what it can (and cannot) do, 3. Real inputs used by the synthetic generator, 4. What would make the data real, Phase 06 — Sensor & Equipment Data Research

### Community 16 - "Phase 07 — Forecasting Data Readiness Report"
Cohesion: 0.10
Nodes (21): main(), Audit Erbil airport temperature coverage on the delivered local calendar days., load(), path(), DataFrame, GridMind Iraq - where each dataset lives and how it is read, in one place.  Ev, Location of a delivered dataset; KeyError for an unknown name., Read a delivered dataset (FileNotFoundError if it has not been built).      pa (+13 more)

### Community 17 - "data_validation.py"
Cohesion: 0.12
Nodes (30): build(), describe(), DataFrame, r"""GridMind Iraq - Phase 09 data dictionary, generated from the actual output f, run(), cross(), _dated(), failures() (+22 more)

### Community 18 - "Phase 00 — Initial Technical Report"
Cohesion: 0.11
Nodes (18): 0. Quick start, 1.1 Which file for which job, 1.2 Target, features, splits, 1.3 Validation results, 1.4 Expected input and output formats, 1.5 Data behind each agent tool (master prompt §7), 1.6 Reproduce a validation record, 1.7 Prototype notes (read-only review of `ahmed-progra/gridmind-iraq`) (+10 more)

### Community 19 - "Phase 08 — Data Validation & QA Report"
Cohesion: 0.12
Nodes (27): airport_wind(), development_data(), draw_validation(), error_by_period(), experiment_frame(), feature_sets(), paired_intervals(), DataFrame (+19 more)

### Community 20 - "GridMind Iraq — Data Dictionary"
Cohesion: 0.17
Nodes (6): failed_checks(), Phase 08: every output passes validation, and each kind of fault is caught by th, test_fault_is_caught(), test_household_flag_must_follow_its_definition(), test_missing_all_key_columns_still_reports_failure(), test_real_data_marked_synthetic_is_caught()

### Community 21 - "Phase 09 — Data Documentation & Handoff Report"
Cohesion: 0.07
Nodes (26): RuntimeError, check_inputs(), content_digest(), load(), main(), manifest(), manifest_hashes(), _mark_unvalidated() (+18 more)

### Community 22 - "GridMind Iraq — Data Schema & Contracts"
Cohesion: 0.29
Nodes (7): 1. Stable file paths, 2. File format, 3. Time conventions, 4. Target definition (WattWise), 5. Proposed output contracts, 6. Validating complete release tables, GridMind Iraq — Data Schema & Contracts

### Community 23 - "Audit addendum: what is still open"
Cohesion: 0.13
Nodes (15): 1. The owner's five decisions, 2. Test-period history, said plainly, 3.1 compliance-00-03 (from the workflow, all confirmed or partly confirmed), 3.2 code-rest (from the workflow, all confirmed or partly confirmed), 3.3 numbers-early (done directly), 3.4 numbers-mid (done directly), 3.5 numbers-final (done directly), 3.6 Second self-review (2026-12-05) (+7 more)

### Community 24 - "GridMind Iraq — Data Pipeline Documentation"
Cohesion: 0.18
Nodes (11): 1. Flow, 2. Running it, 3. Steps, inputs and outputs, 4. When it stops (error handling), 5. Reproducibility and versioning, 6. Using it from code (PERSON 03), 7. Changing the pipeline, 8. Environment (+3 more)

### Community 25 - "Phase 08 — Data Validation & QA Report"
Cohesion: 0.20
Nodes (10): clean_consumption, clean_household_daily, clean_weather, consumption_weather_daily, engineered_dataset, ett_hourly, forecasting_ready, GridMind Iraq — Data Dictionary (+2 more)

### Community 26 - "Phase 09 — Data Documentation & Handoff Report"
Cohesion: 0.22
Nodes (9): 1. Phase status, 2. Work performed, 3. Findings worth acting on, 4. Decisions, 5. Remaining problems, 6. Verification, 7. Integration status, 8. Next phase (+1 more)

### Community 27 - "GridMind Iraq — Final Project Data Checklist (PERSON 01)"
Cohesion: 0.33
Nodes (6): 1. Success criteria (master prompt §13), 2. Deliverables named in the master prompt, 3. Test coverage of the areas the master prompt names (Phase 08), 4. Redistribution scope, 5. Before the demo and the handoff, GridMind Iraq — Final Project Data Checklist (PERSON 01)

### Community 28 - "GridMind Iraq — Technical Q&A for the Judges (data layer)"
Cohesion: 0.18
Nodes (11): Glossary, GridMind Iraq — Data Layer (PERSON 01), Layout, Licence, Re-create or check the raw snapshot, Rebuild and validate every output, Reproduce the development evidence, Results and demonstration (+3 more)

### Community 29 - "Phase 10 — Final Data Pipeline Report"
Cohesion: 0.20
Nodes (9): 1. Phase status, 2. Work performed, 3. Real results, 4. Decisions, 5. Problems met, 6. Remaining limits, 7. Integration status, 8. Next phase (+1 more)

### Community 31 - "GridMind Iraq — PERSON 01 final data report"
Cohesion: 0.29
Nodes (7): 1. Source evidence, 2. What the meter records show, 3. Forecast results and limits, 4. Data quality and reproducibility, 5. Handoff and remaining work, 6. Phase completion report (master prompt §12), GridMind Iraq — PERSON 01 final data report

### Community 32 - "Next-day forecasting experiments"
Cohesion: 0.29
Nodes (7): Comparing like with like, How the interval was calculated, Next-day forecasting experiments, Reproduce and use, Results, What each new input measures, Where the reference misses most (2023 validation only)

### Community 33 - "PERSON 01 local completion record"
Cohesion: 0.33
Nodes (6): Final acceptance checks (observed 2026-12-05), Limits and ownership, Observed release results (2026-12-05), PERSON 01 local completion record, Release and scope, Requirements and evidence

### Community 34 - "GridMind Iraq — Data Sources & Provenance"
Cohesion: 0.40
Nodes (5): 1. Sources behind the delivered datasets, 2. Transformation history, 3. Snapshotted but not used in the delivered datasets, 4. Attribution text for the dashboard and reports, GridMind Iraq — Data Sources & Provenance

### Community 35 - "Phase 07 — Forecasting data readiness"
Cohesion: 0.33
Nodes (6): 1. Files and feature availability, 2. Chronological split and reserved evaluation, 3. Development benchmarks, 4. Metrics and handoff, 5. Phase completion report (master prompt §12), Phase 07 — Forecasting data readiness

### Community 36 - "Phase 08 — Data validation and QA"
Cohesion: 0.33
Nodes (6): 1. Coverage by dataset, 2. Rule families, 3. Findings carried into the release, 4. Fault injection and use, 5. Phase completion report (master prompt §12), Phase 08 — Data validation and QA

### Community 37 - "Demonstrating the PERSON 01 data layer"
Cohesion: 0.40
Nodes (5): Demonstrating the PERSON 01 data layer, Three questions judges can fairly ask, Two minutes on the demo laptop, What I built, Where my teammates would start

### Community 38 - "airport_coverage.py"
Cohesion: 0.05
Nodes (33): Driving it with verify.py, Gotchas, How to get to it (user POV), Owner demo, Sub-features, Driving it with verify.py, Gotchas, How to get to it (user POV) (+25 more)

## Knowledge Gaps
- **235 isolated node(s):** `Launch`, `Doctor`, `Drive`, `Evidence`, `Cleanup` (+230 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Phase 04 — Exploratory Data Analysis Report` connect `add_household_flags` to `GridMind Iraq — Data Layer (PERSON 01)`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Why does `GridMind Iraq — Data Handoff (PERSON 01 → PERSON 02 & PERSON 03)` connect `Phase 00 — Initial Technical Report` to `GridMind Iraq — Data Layer (PERSON 01)`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Why does `Audit addendum: what is still open` connect `Audit addendum: what is still open` to `GridMind Iraq — Data Layer (PERSON 01)`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `generate()` (e.g. with `test_bad_settings_are_rejected()` and `test_chosen_types_and_target_share_are_respected()`) actually correct?**
  _`generate()` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 7 inferred relationships involving `build_features()` (e.g. with `experiment_frame()` and `build()`) actually correct?**
  _`build_features()` has 7 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Launch`, `Doctor`, `Drive` to the rest of the system?**
  _235 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `2. Raw snapshot — `data/raw/` (61 files, 108.1 MB)` be split into smaller, more focused modules?**
  _Cohesion score 0.07804878048780488 - nodes in this community are weakly interconnected._