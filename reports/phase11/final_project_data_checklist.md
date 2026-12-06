# GridMind Iraq — Final Project Data Checklist (PERSON 01)

The initial Phase 11 review took place on 1 December 2026. Checked items below refer to local deliverables. Open items require the model owner, dashboard owner or demo operator. [Current verification record](../phase12/improvement_plan.md) · [Owner guide](../phase12/owner_guide.md)

## 1. Success criteria (master prompt §13)

- [x] **Suitable datasets researched and selected:** 41 candidates scored (36
  researched and independently re-checked, plus 5 held datasets added on
  2026-12-05); selection and download instructions in
  `reports/phase01/dataset_research_report.md` §4 and §8.
- [x] **Source identity and provenance documented.** Both original household workbooks match publisher fingerprints in [publisher verification](../phase12/publisher_workbooks.json). Three original download dates remain unknown. Derived files have separate hashes.

- [x] **All datasets audited:** `notebooks/01_data_audit.ipynb`,
  `reports/phase02/data_audit_summary.md`, `data_quality_report.json`,
  `dataset_schema.json`.
- [x] **Raw files fingerprinted.** The two raw manifests list 75 distinct paths. All 75 are on the source machine. Of these, 38 are tracked and 37 are local-only (30 restricted context files and seven other originals). `tests/test_raw_manifest.py` and the pipeline check present files against their fingerprints.
- [x] **Cleaning reproducible.** The pipeline rebuilds the tables and output manifest. [Pipeline documentation](../../pipeline_documentation.md)
- [x] **Missing values and keys accounted for.** Every home-day has an energy value. Survey IDs are missing for 92 nonmatching homes, and the station lacks temperature reports on nine days. Unique-key checks cover each released table. [Validation detail](../phase08/validation_report.md)
- [x] **Outliers investigated.** Quality flags preserve the readings. For future evaluation the primary set includes all 534 days. Separate sensitivities would omit four unusual final days (530 remain) or nine possible-fill exposure days (525 remain). Earlier audit work evaluated a fitted reference and a naive baseline on the holdout. The current completion scored development dates only. [Forecasting report](../phase07/forecasting_data_report.md)
- [x] **EDA explains actual patterns:** `reports/phase04/eda_report.md`
  (decline, winter peak, Friday, temperature and three-day pattern) and the accompanying charts.
- [x] **Important features documented:** `reports/phase05/feature_dictionary.csv`,
  `DATA_DICTIONARY.md`.
- [x] **Feature availability tested:** truncation and target tests
  (`tests/test_features.py`), plus a Phase 11 perturbation test at 25 cut-offs
  with 0 change. *Inherited residual:* `DATA_HANDOFF.md` §3, item 4.
- [x] **Weather integrated only when compatible:** sources compared with the
  airport station; embedded station weather rejected; joined on local days.
  Geography is validated (all sources ≤ 6.8 km from the study point).
- [x] **Equipment sensor data investigated:**
  `reports/phase06/sensor_data_research.md` (real datasets compared; ETT kept
  as a benchmark).
- [x] **Synthetic data labelled and documented:**
  `reports/phase06/synthetic_data_documentation.md`; `is_synthetic` enforced
  by the validator; assumptions marked in `generation_metadata.json`.
- [x] **Forecasting data at an appropriate resolution:** daily, because the
  source is daily (`reports/phase07/forecasting_data_report.md`).
- [x] **Data validation.** The rebuilt release passed 502 checks. The validator suite exercises 20 named injected faults plus missing-file and contract-error cases. [Rules and results](../phase08/validation_report.md)
- [x] **Data dictionaries complete:** 177 of 177 columns, generated from the
  files; a test fails if one is missing or stale.
- [x] **PERSON 03 has a complete integration package:** `DATA_HANDOFF.md` §1,
  `DATA_SCHEMA.md`, `pipeline_documentation.md` §6.
- [x] **PERSON 02 has what the dashboard needs:** `DATA_HANDOFF.md` §2 (labels,
  KPI formulas, periods, data-health indicators).
- [x] **Release reproducibility.** Phase 11 tested an in-place run, a minimal folder and a fresh clone. The [local completion record](../phase12/improvement_plan.md) documents this revision’s build and comparison using normalized output hashes.
- [x] **Competition documentation prepared:** this folder
  (`reports/phase11/`).
- [x] **All limitations honestly reported:** `DATA_HANDOFF.md` §3 (13 items),
  `technical_qa.md`.

## 2. Deliverables named in the master prompt

| Phase | Named deliverable | Where it is | |
|---|---|---|---|
| 00 | inventory, workspace, setup instructions, initial report | `reports/phase00/`, `README.md` (Setup) | [x] |
| 01 | `dataset_research_report.md`, `dataset_comparison.csv`, `dataset_sources.json`, selected list, download/usage instructions | `reports/phase01/` (report §4, §8) | [x] |
| 02 | `01_data_audit.ipynb`, `data_quality_report.json`, `data_audit_summary.md`, `dataset_schema.json` | `notebooks/`, `reports/phase02/` | [x] |
| 03 | `02_data_cleaning.ipynb`, `clean_consumption.csv`, `clean_weather.csv`, `cleaning_pipeline.py`, `cleaning_report.md` | `notebooks/`, `data/processed/…`, `reports/phase03/`. The script is now `src/data_cleaning.py`, the name Phase 10 asks for | [x] |
| 04 | `03_eda.ipynb`, `eda_report.md`, `eda_charts/`, `statistical_summary.csv` | `notebooks/`, `reports/phase04/` | [x] |
| 05 | `04_feature_engineering.ipynb`, `feature_engineering.py`, `feature_dictionary.csv`, `engineered_dataset.csv`, `feature_analysis_report.md` | `notebooks/`, `src/`, `reports/phase05/`, `data/processed/features/` | [x] |
| 06 | `sensor_data_research.md`, `synthetic_sensor_data.csv`, `generate_sensor_data.py`, `synthetic_data_documentation.md`, `sensor_schema.json` | `reports/phase06/`, `data/synthetic/sensors/`, `src/` | [x] |
| 07 | `forecasting_ready_dataset.csv`, `forecasting_schema.json`, `temporal_split_config.json`, `forecasting_data_report.md` | `data/processed/forecasting/`, `reports/phase07/` | [x] |
| 08 | `data_validation.py`, `test_data_pipeline.py`, `validation_report.md`, `data_quality_report.json` | `src/`, `tests/`, `reports/phase08/` | [x] |
| 09 | `DATA_DICTIONARY.md`, `DATA_SOURCES.md`, `DATA_SCHEMA.md`, `DATA_HANDOFF.md`, `README.md` | repository root | [x] |
| 10 | `data_pipeline.py`, `data_cleaning.py`, `feature_engineering.py`, `data_validation.py`, `requirements.txt`, `pipeline_documentation.md` | `src/`, root | [x] |
| 11 | `final_data_report.md`, `competition_data_presentation.md`, `technical_qa.md`, `final_project_data_checklist.md` | `reports/phase11/` | [x] |
| Local completion | Validation baselines, challenger comparisons, chart and airport coverage evidence, portable deck, rehearsal guide | [Owner guide](../phase12/owner_guide.md) and [completion evidence](../phase12/improvement_plan.md) | [x] |

## 3. Test coverage of the areas the master prompt names (Phase 08)

| Area | Tests |
|---|---|
| Raw-to-processed transformation | `test_cleaning.py::test_processed_households_keep_every_raw_value`, `test_joined_daily_table` |
| Dataset schema | `test_data_validation.py` (columns, dtypes, JSON contracts), `test_data_dictionary.py` |
| Missing-value behaviour | `test_forecasting_dataset.py::test_complete_and_chronological`; validator `missing` rules (fault "missing value") |
| Duplicate handling | validator `duplicates` rules (fault "duplicate key") |
| Date processing | validator `continuity` rules (faults "missing day", "shuffled rows"); `test_data_pipeline.py::test_load_parses_time…` |
| Feature generation | `test_features.py`, `test_forecasting_dataset.py::test_baselines_are_past_values_only` |
| Weather independence of the default forecast | `test_reference_forecast.py::test_target_day_weather_cannot_change_the_forecast` (+25 on every weather value of the target day → identical forecast) |
| Temporal leakage | `test_features.py` (truncation, target day), validator `leakage` and `lag_1` rules (fault "look-ahead lag") |
| Data export | `test_data_pipeline.py::test_outputs_on_disk_are_the_recorded_version` |
| Reproducibility | `test_sensor_data.py::test_same_seed_same_data…`, `test_data_dictionary.py::test_committed_dictionary_is_current`, the historical fresh-clone run (Phase 11) and current closure record |

The [local completion record](../phase12/improvement_plan.md) gives the current test run, scope and rebuild evidence. The prototype contract test requires the external prototype data folder.

## 4. Redistribution scope

- [x] The following 30 restricted context files stay outside the tracked release tree. They feed no delivered output.

  | Source | Licence | Files in `data/raw/statistics/` |
  |---|---|---|
  | Iraq Energy Monitor | redistribution **forbidden** | `governorate_load_supply.csv`, `plant_generation.csv` |
  | IOM DTM | "all rights reserved" | `location_electricity_survey.csv`, `survey_rounds.csv`, `survey_codebooks.csv`, `survey_by_governorate.csv` |
  | COSIT | terms not stated | `official_sector_indicators.csv`, `official_table_index.csv`, `distribution_balances.csv`, `gridmap_2022.csv`, `quarterly_generation_imports.csv`, `official_workbooks/` (18 workbooks) |
  | KRSO | terms not stated | `private_generators_2021.csv` |

  The raw manifest documents their fingerprints. The raw-manifest test checks them where present and allows a clean local copy to omit them.
- [x] The reshaped ETT file (CC BY-ND) is git-ignored. The unmodified ETTh/ETTm
  files may be shared with attribution.
- [x] No personal paths, emails or credentials in tracked files (scanned in
  Phase 11; notebook outputs cleaned).
- [x] The Open-Meteo attribution link wherever ERA5-Land data are shown
  (`DATA_SOURCES.md` §4).

## 5. Before the demo and the handoff

- [ ] PERSON 03 confirms the output contracts and stable paths
  (`DATA_SCHEMA.md` §1, §5).
- [ ] PERSON 03 agrees a matched information cutoff for a prototype comparison. The weather-free reference uses no target-day weather. Any operational weather comparison needs an issued forecast. [Handoff](../../DATA_HANDOFF.md)
- [ ] PERSON 02 adds the SYNTHETIC badge and the data-health badge.
- [ ] Rehearse the live demo (`competition_data_presentation.md`) on the demo
  machine. Run the pipeline once there first.
- [ ] Owners confirm teammate acceptance. (This revision is on the public `main` branch since 2026-12-06.)
