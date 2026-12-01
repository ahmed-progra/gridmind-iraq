# Graph Report - F and A  (2026-12-01)

## Corpus Check
- 47 files · ~131,569 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 428 nodes · 515 edges · 29 communities
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 20 edges (avg confidence: 0.67)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3a47c646`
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
- test_data_validation.py
- GridMind Iraq — Data Pipeline Documentation
- Phase 08 — Data Validation & QA Report
- Phase 09 — Data Documentation & Handoff Report
- GridMind Iraq — Final Project Data Checklist (PERSON 01)
- GridMind Iraq — Technical Q&A for the Judges (data layer)

## God Nodes (most connected - your core abstractions)
1. `Phase 01 — Dataset Research Report` - 12 edges
2. `Phase 00 — Initial Technical Report` - 11 edges
3. `Slides` - 11 edges
4. `GridMind Iraq — Data Dictionary` - 10 edges
5. `GridMind Iraq — Data Pipeline Documentation` - 10 edges
6. `Phase 02 — Data Audit Summary` - 10 edges
7. `GridMind Iraq — Final Data Report (PERSON 01)` - 10 edges
8. `generate()` - 9 edges
9. `Phase 03 — Cleaning & Preprocessing Report` - 9 edges
10. `Phase 04 — Exploratory Data Analysis Report` - 9 edges

## Surprising Connections (you probably didn't know these)
- `test_fill_rule_detects_same_weekday_mean()` --calls--> `add_household_flags()`  [INFERRED]
  tests/test_cleaning.py → src/data_cleaning.py
- `test_flags_on_synthetic_home()` --calls--> `add_household_flags()`  [INFERRED]
  tests/test_cleaning.py → src/data_cleaning.py
- `test_no_quality_flags_and_known_splits()` --calls--> `build_features()`  [INFERRED]
  tests/test_features.py → src/feature_engineering.py
- `test_labels_and_provenance()` --calls--> `generate()`  [INFERRED]
  tests/test_sensor_data.py → src/generate_sensor_data.py
- `test_normal_rows_are_physically_plausible()` --calls--> `generate()`  [INFERRED]
  tests/test_sensor_data.py → src/generate_sensor_data.py

## Import Cycles
- None detected.

## Communities (29 total, 0 thin omitted)

### Community 0 - "snapshot_raw_data.py"
Cohesion: 0.43
Nodes (7): csv_shape(), main(), Path, r"""Snapshot GridMind Iraq raw data into data/raw/ and write a SHA-256 manifest., (data rows, columns) for a CSV file; blanks for any other file type., sha256(), snapshot()

### Community 1 - "test_raw_manifest.py"
Cohesion: 0.47
Nodes (5): Path, Raw data must never change.  1. Every file in data/raw/raw_manifest.csv and down, sha256(), test_matches_prototype_pins(), test_raw_file_unchanged()

### Community 2 - "2. Raw snapshot — `data/raw/` (61 files, 108.1 MB)"
Cohesion: 0.11
Nodes (21): build(), evaluate(), mae(), mape(), DataFrame, Series, r"""GridMind Iraq - Phase 07 forecasting-ready dataset, split config, schema and, Write the forecasting-ready table, split config and schema; log validation basel (+13 more)

### Community 3 - "Phase 01 — Dataset Research Report"
Cohesion: 0.14
Nodes (13): 10. Integration status, 11. Next phase, 1. Phase status, 2. Method, 3. What we learned about the data we already hold, 4. Selected datasets, 5. Why international data does not represent Iraq, 6. Licence consequences for publishing (important before any push) (+5 more)

### Community 4 - "cleaning_pipeline.py"
Cohesion: 0.17
Nodes (17): add_household_flags(), clean_households(), clean_weather(), daily_totals(), household_attributes(), DataFrame, r"""GridMind Iraq - Phase 03 cleaning pipeline: data/raw -> data/processed.  Run, ESHED survey attributes attached to the 38 matching Erbil homes (no double count (+9 more)

### Community 5 - "Phase 00 — Initial Technical Report"
Cohesion: 0.07
Nodes (25): 10. What this phase teaches, 1. Phase status, 2. Work performed, 3. Files created, 4. Real results (measured on 2026-11-30), 5. Data-quality findings (to resolve in Phase 02, before any modelling), 6. Technical decisions and why, 7. Remaining problems (+17 more)

### Community 6 - "Phase 02 — Data Audit Summary"
Cohesion: 0.18
Nodes (10): 1. Phase status, 2. Erbil households — the forecasting data, 3. Weather, 4. Equipment, 5. Statistics and benchmarks, 6. Quality scores, 7. Decisions carried into Phase 03 (cleaning), 8. Integration status (+2 more)

### Community 7 - "Phase 03 — Cleaning & Preprocessing Report"
Cohesion: 0.20
Nodes (9): 1. Phase status, 2. Outputs (`data/processed/`), 3. Decisions and why, 4. Results, 5. Leakage warning for model builders (PERSON 03), 6. Tests (`tests/test_cleaning.py`, all passing), 7. Integration status, 8. Next phase (+1 more)

### Community 8 - "add_household_flags"
Cohesion: 0.11
Nodes (18): 1. Phase status, 2. Key findings at a glance, 3.1 Long-term change (charts 01, 02), 3.2 Seasons (chart 03), 3.3 Weekdays (chart 04), 3.4 Temperature (charts 05, 11), 3.5 Distributions (chart 06), 3.6 Household characteristics (38 ESHED homes, descriptive only) (+10 more)

### Community 9 - "GridMind Iraq — Data Layer (PERSON 01)"
Cohesion: 0.07
Nodes (24): clean_consumption, clean_household_daily, clean_weather, consumption_weather_daily, engineered_dataset, ett_hourly, forecasting_ready, GridMind Iraq — Data Dictionary (+16 more)

### Community 10 - "download_external.py"
Cohesion: 0.53
Nodes (5): fetch(), main(), Path, r"""Download the external datasets selected in Phase 01 into data/raw/ and recor, sha256()

### Community 11 - "Phase 05 — Feature Analysis Report"
Cohesion: 0.17
Nodes (11): 1. Phase status, 2. The forecasting task, 3. The features, 4. Results (validation year 2023), 5. Selection rule and outcome, 6. Integration status, 7. Next phase, Group ablation — retrain without one group (validation MAE change) (+3 more)

### Community 12 - "build_features"
Cohesion: 0.20
Nodes (12): build_features(), DataFrame, r"""GridMind Iraq - Phase 05 feature engineering for next-day consumption foreca, daily: data/processed/consumption_weather_daily.csv (one row per day)., consumption_weather_daily.csv -> features/engineered_dataset.csv., run(), Phase 05: features use no future information., A feature that peeks at the future would change when later days are removed. (+4 more)

### Community 13 - "generate_sensor_data.py"
Cohesion: 0.13
Nodes (24): DatetimeIndex, ndarray, daily_load_factor(), erbil_ambient(), generate(), hourly_shape(), prepare_real_ett(), DataFrame (+16 more)

### Community 14 - "Phase 06 — Synthetic Sensor Data Documentation"
Cohesion: 0.22
Nodes (8): 1. Phase status, 2. How to regenerate, 3. How a reading is made (one asset, one hour), 4. Injected anomalies, 5. Quality checks on the generated data (default run, seed 42), 6. Assumptions and limits (read before using the data), 7. Provenance rules, Phase 06 — Synthetic Sensor Data Documentation

### Community 15 - "Phase 06 — Sensor & Equipment Data Research"
Cohesion: 0.33
Nodes (5): 1. What GridGuard AI needs, 2. Real data found and what it can (and cannot) do, 3. Real inputs used by the synthetic generator, 4. What would make the data real, Phase 06 — Sensor & Equipment Data Research

### Community 16 - "Phase 07 — Forecasting Data Readiness Report"
Cohesion: 0.20
Nodes (9): 1. Phase status, 2. The forecasting task (defined from the actual data), 3. The dataset, 4. Temporal split, 5. Baselines, 6. Metrics (all in `forecasting_dataset.py`, tested on a hand-checked example), 7. Integration status, 8. Next phase (+1 more)

### Community 17 - "data_validation.py"
Cohesion: 0.16
Nodes (20): build(), describe(), DataFrame, r"""GridMind Iraq - Phase 09 data dictionary, generated from the actual output f, run(), cross(), failures(), _km() (+12 more)

### Community 18 - "Phase 00 — Initial Technical Report"
Cohesion: 0.12
Nodes (17): 0. Quick start, 1.1 Which file for which job, 1.2 Target, features, splits, 1.3 Validation results, 1.4 Expected input and output formats, 1.5 Data behind each agent tool (master prompt §7), 1.6 Prototype notes (read-only review of `ahmed-progra/gridmind-iraq`), 1. For PERSON 03 — models, backend, agent (+9 more)

### Community 19 - "Phase 08 — Data Validation & QA Report"
Cohesion: 0.12
Nodes (16): 10. Limits and next steps, 1. The data problem, 2. What we use, and what it really is, 30-second pitch, 3. What the audit caught, 4. What Erbil's consumption tells us, 5. A forecasting dataset that cannot cheat, 6. Honest baselines (+8 more)

### Community 20 - "GridMind Iraq — Data Dictionary"
Cohesion: 0.18
Nodes (11): 1. Data foundation, 2. What the data says, 3. What was built, 4. Final review (Phase 11), 5. Issues found in the final review, and what was done, 6. Known limitations (summary), 7. Future improvements, 8. Phase 11 completion report (+3 more)

### Community 21 - "Phase 09 — Data Documentation & Handoff Report"
Cohesion: 0.08
Nodes (22): RuntimeError, check_inputs(), content_digest(), load(), main(), manifest(), manifest_hashes(), PipelineError (+14 more)

### Community 22 - "GridMind Iraq — Data Schema & Contracts"
Cohesion: 0.29
Nodes (7): 1. Stable file paths, 2. File format, 3. Time conventions, 4. Target definition (WattWise), 5. Proposed output contracts, 6. Validating your own inputs, GridMind Iraq — Data Schema & Contracts

### Community 23 - "test_data_validation.py"
Cohesion: 0.47
Nodes (4): failed_checks(), Phase 08: every output passes validation, and each kind of fault is caught by th, test_fault_is_caught(), test_real_data_marked_synthetic_is_caught()

### Community 24 - "GridMind Iraq — Data Pipeline Documentation"
Cohesion: 0.09
Nodes (20): 1. Flow, 2. Running it, 3. Steps, inputs and outputs, 4. When it stops (error handling), 5. Reproducibility and versioning, 6. Using it from code (PERSON 03), 7. Changing the pipeline, 8. Environment (+12 more)

### Community 25 - "Phase 08 — Data Validation & QA Report"
Cohesion: 0.20
Nodes (9): 1. Phase status, 2. What is validated, 3. The rules, and why each one exists, 4. Data quality findings (real results), 5. Decisions, 6. Remaining limits (honest), 7. Integration status, 8. Next phase (+1 more)

### Community 26 - "Phase 09 — Data Documentation & Handoff Report"
Cohesion: 0.22
Nodes (9): 1. Phase status, 2. Work performed, 3. Findings worth acting on, 4. Decisions, 5. Remaining problems, 6. Verification, 7. Integration status, 8. Next phase (+1 more)

### Community 27 - "GridMind Iraq — Final Project Data Checklist (PERSON 01)"
Cohesion: 0.29
Nodes (6): 1. Success criteria (master prompt §13), 2. Deliverables named in the master prompt, 3. Test coverage of the areas the master prompt names (Phase 08), 4. Before any public release (team decision), 5. Before the demo and the handoff, GridMind Iraq — Final Project Data Checklist (PERSON 01)

### Community 28 - "GridMind Iraq — Technical Q&A for the Judges (data layer)"
Cohesion: 0.50
Nodes (3): A. The questions from the brief, B. Harder questions to expect, GridMind Iraq — Technical Q&A for the Judges (data layer)

## Knowledge Gaps
- **194 isolated node(s):** `clean_household_daily`, `clean_consumption`, `household_attributes`, `clean_weather`, `consumption_weather_daily` (+189 more)
  These have ≤1 connection - possible missing edges or undocumented components.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `GridMind Iraq — Data Handoff (PERSON 01 → PERSON 02 & PERSON 03)` connect `Phase 00 — Initial Technical Report` to `GridMind Iraq — Data Layer (PERSON 01)`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Why does `GridMind Iraq — Final Data Report (PERSON 01)` connect `GridMind Iraq — Data Dictionary` to `GridMind Iraq — Data Layer (PERSON 01)`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **What connects `clean_household_daily`, `clean_consumption`, `household_attributes` to the rest of the system?**
  _194 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `2. Raw snapshot — `data/raw/` (61 files, 108.1 MB)` be split into smaller, more focused modules?**
  _Cohesion score 0.11375661375661375 - nodes in this community are weakly interconnected._
- **Should `Phase 01 — Dataset Research Report` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._
- **Should `Phase 00 — Initial Technical Report` be split into smaller, more focused modules?**
  _Cohesion score 0.07407407407407407 - nodes in this community are weakly interconnected._
- **Should `add_household_flags` be split into smaller, more focused modules?**
  _Cohesion score 0.10526315789473684 - nodes in this community are weakly interconnected._