# Phase 09 — Data Documentation & Handoff Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01

## 1. Phase status

**Completed.** The five deliverables named in the master prompt exist at the
repository root:

| Deliverable | Content | How it stays correct |
|---|---|---|
| [`DATA_DICTIONARY.md`](../../DATA_DICTIONARY.md) | all **177 columns of 9 datasets**: type, unit, example, description, missing-value meaning, source, transformation | **generated** from the files by `src/data_dictionary.py`; a test fails if it is out of date or a column has no description |
| [`DATA_SOURCES.md`](../../DATA_SOURCES.md) | origin, URL, DOI, download date, licence, original filename, real/modelled/synthetic label, transformation history, attribution text | dates and licences copied from the two raw manifests |
| [`DATA_SCHEMA.md`](../../DATA_SCHEMA.md) | stable paths, keys, file format, time conventions, target definition, JSON contracts, proposed forecast and anomaly output records | contracts checked by the validator |
| [`DATA_HANDOFF.md`](../../DATA_HANDOFF.md) | PERSON 03 and PERSON 02 guides, KPI definitions, agent-tool data map, **12 known limitations** (Phase 09 state; 13 since PERSON 01's completion), open items to agree | reference numbers recomputed from the data |
| [`README.md`](../../README.md) | status, "start here" table, rebuild commands | — |

Also produced: `data/data_dictionary.csv`, a machine-readable dictionary for
code and for GridCopilot's explanations.

## 2. Work performed

1. **Read the master prompt's Phase 09 section** and mapped every requested item
   to a section. Items A–D are all covered.
2. **Closed two gaps left from Phase 08** (master prompt list):
   - **Geographic consistency:** the validator now checks that the ERA5 grid
     cell (1.4 km), NASA POWER point (0.0 km) and GHCNh station (6.8 km) all lie
     within 25 km of the Erbil study point. Coordinates are read from the raw files.
   - **`data_quality_report.json`:** written by the validator, with a summary,
     missing cells and QA-flag counts per dataset.
   - The total at the end of Phase 09 was 441 checks, all passing. Later rules raised it to 502 in the current release ([Phase 08 report](../phase08/validation_report.md)).
3. **Built the dictionary generator.** dtype and example come from each file.
   Descriptions are reused from the code that creates the columns
   (`FEATURES`, `sensor_schema.json`, `BASELINES`), or written once in
   `COLUMNS`. The source and transformation of each column follow pattern rules.
4. **Reviewed the team prototype read-only** to align the proposed output
   contract with its `/v1/forecast` response (`cutoff`, `target`,
   `forecast_kwh`, `lower_kwh`, `upper_kwh`, `model`, `evidence_ids`).
5. **Checked every figure written in the documents against the data.**
   Two statements were corrected before publishing:
   - the row order of the sensor files is by asset first, then time;
   - the winter/summer ratio uses Jan, Feb and Dec of the same calendar year.

## 3. Findings worth acting on

- **The prototype's code reads weather only from the rejected `erbil-station`
  columns** (unknown origin, repeated profiles). Its released models do not use
  weather (corrected later; `DATA_HANDOFF.md` §1.7). If weather is enabled, use
  `clean_weather.csv`.
- **The prototype's holdout still scores the 4 anomalous final days.**
- **Sensors and consumption overlap only in 2024.** Any correlation-engine demo
  must stay inside that year.
- The ESHED `*_response` 0/1 coding is not defined by the publisher. The
  dictionary says so instead of guessing.

## 4. Decisions

- **The dictionary is generated, not handwritten.** 177 hand-typed rows would
  drift from the data the first time a column changes.
- **Output contracts are proposals.** PERSON 03 owns models and backend; the
  fields follow the prototype so nothing has to be renamed.
- **The limitations list lives in `DATA_HANDOFF.md` §3,** next to the data it
  qualifies, so nobody uses the data without seeing it.

## 5. Remaining problems

- Download dates for the files from the earlier data package (Erbi-Red 2,
  ESHED-38, NASA POWER) were never recorded. Only the snapshot date
  (2026-11-30) is known.
- The proposed contracts and stable paths still need PERSON 03's confirmation.
- The licence items (Iraq Energy Monitor, ETT) still block a public repository (Phase 09 state; resolved later by keeping the restricted files out of git, see `.gitignore`).

## 6. Verification

- `pytest`: 106 passed, 1 skipped (Phase 09 state; prototype hash check needs `GRIDMIND_DATA`).
- `src/data_validation.py`: 441 checks, 0 failed, exit code 0 (Phase 09 state; the current release runs 502).
- `src/data_dictionary.py`: 177 columns, 9 datasets; the committed file equals
  the regenerated one (tested).

## 7. Integration status

- **PERSON 03:** start with `DATA_HANDOFF.md` §1. Confirm the output records
  in `DATA_SCHEMA.md` §5 and the stable paths in §1.
- **PERSON 02:** start with `DATA_HANDOFF.md` §2: required labels, KPI
  formulas, historical periods, data-health indicators.

## 8. Next phase

**Phase 10 — Final data pipeline:**
- one entry point (`data_pipeline.py`) that runs load → validate → clean →
  features → forecasting table → validation → dictionary, with logging and
  clear errors;
- module names aligned with the master prompt's list (`data_cleaning.py`);
- `pipeline_documentation.md`.
