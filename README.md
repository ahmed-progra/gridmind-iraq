# GridMind Iraq — Data Layer (PERSON 01)

Data engineering and data preparation workspace for **GridMind Iraq**, an AI
decision-support platform for Iraq's electricity sector (WattWise AI
forecasting, GridGuard AI anomaly detection, dashboard, alerts, GridCopilot).
This repository holds the **data layer only**: an immutable raw snapshot,
audits, cleaning, features and documented handoffs to PERSON 02 (frontend) and
PERSON 03 (AI, backend, integration).

GridMind Iraq is a decision-support system: it does not control the grid, and
its outputs are observations and predictions, never confirmed faults.

**Status (2026-12-01):** Phases 00–09 done — raw snapshot, research, audit,
cleaning, EDA, features, synthetic sensor data, forecasting-ready dataset, data
validation (441 checks, all passing) and handoff documentation. Each phase has a
report in `reports/phaseNN/`.

## Start here

| Document | For |
|---|---|
| [`DATA_HANDOFF.md`](DATA_HANDOFF.md) | PERSON 02 and 03: what to load, KPIs, agent-tool data, **known limitations** |
| [`DATA_SCHEMA.md`](DATA_SCHEMA.md) | stable paths, keys, time conventions, target, proposed output contracts |
| [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) | every column of every output (generated; CSV copy in `data/data_dictionary.csv`) |
| [`DATA_SOURCES.md`](DATA_SOURCES.md) | origin, URLs, download dates, licences, transformation history |

## Layout

```
data/raw/              immutable copies of every source file — never edit
  electricity/         Erbil households + daily totals, ESHED-38
  weather/             NASA POWER (4 cities), Erbil "station" columns (+ flags)
  equipment/           8 transformer-oil DGA samples
  statistics/          EIA, COSIT (+18 original workbooks), Iraq Energy Monitor, KRSO, IOM, boundaries
  prior_session/       files computed or written by the earlier Codex session (evidence, not inputs)
  source_files/        original downloads (erbil.xlsx, ESHED xlsx, PDFs) — not in git
  raw_manifest.csv     SHA-256, provenance labels and shape of every snapshotted file
  download_manifest.csv  URL, SHA-256, licence and access time of every Phase 01 download
data/processed/        cleaned outputs of src/cleaning_pipeline.py (rebuildable from raw)
data/synthetic/        SYNTHETIC transformer sensor data (is_synthetic=1) + generation metadata
src/                   cleaning_pipeline.py, feature_engineering.py, generate_sensor_data.py,
                       forecasting_dataset.py (+ shared metrics), data_validation.py, data_dictionary.py
notebooks/             01_data_audit, 02_data_cleaning, 03_eda, 04_feature_engineering (executed)
scripts/               snapshot_raw_data.py, download_external.py
tests/                 one test file per pipeline step (pytest)
reports/phase00/       project inventory + initial technical report
reports/phase01/       dataset research report, comparison table, source registry
reports/phase02..09/   audit, cleaning, EDA, features, sensors, forecasting data, validation, handoff
```

## Rules

1. **Raw data is read-only.** Cleaning writes new files under `data/processed/`
   (created in Phase 03). The test suite fails if any raw byte changes.
2. **Every file carries provenance** in `raw_manifest.csv`:
   - `kind` — how we got it: `original_source`, `extract`, `derived`,
     `transcribed`, `prior_doc`.
   - `nature` — what it is: `measured`, `official`, `modelled`, `survey`,
     `compilation`, `unknown_origin`, `computed`, `documentation`.
   - Synthetic data will live in `data/synthetic/` and is never mixed with real
     data without a provenance column.
3. **No future information in features.** Time-series features use only data
   available before the forecast date; train/validation/test splits are
   chronological, never random.
4. **Team contract:** the 4 Erbil CSVs shared with the prototype stay
   byte-identical to the hashes in its `data/manifest.json`. New or cleaned data
   always go into new files.
5. **Read CSVs with `encoding="utf-8-sig"`** — every source CSV starts with a
   UTF-8 byte-order mark.

## Setup (Windows PowerShell)

Needs Python 3.12.10 and [uv](https://docs.astral.sh/uv/).

```powershell
uv venv .venv --python 3.12.10
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

Without uv: `py -3.12 -m venv .venv`, then
`.venv\Scripts\python -m pip install -r requirements.txt`.

Google Colab: `!pip install -r requirements.txt` works, but Colab ships its own
Python and packages, so exact reproduction is only guaranteed locally.

## Re-create or check the raw snapshot

The snapshot copies from the earlier data package
(`Documents\Codex\2026-11-26\i-x20` on the original machine). Running it again
copies nothing if all files are already identical, and stops with an error
instead of overwriting a raw file whose bytes differ.

```powershell
.venv\Scripts\python -I scripts\snapshot_raw_data.py --source "C:\path\to\i-x20"
.venv\Scripts\python -m pytest -q
```

To also check the contract with the team prototype:

```powershell
$env:GRIDMIND_DATA = "C:\path\to\gridmind-iraq\data"
.venv\Scripts\python -m pytest -q
```

## Rebuild and validate every output

```powershell
.venv\Scripts\python src\cleaning_pipeline.py
.venv\Scripts\python src\feature_engineering.py
.venv\Scripts\python src\generate_sensor_data.py
.venv\Scripts\python src\forecasting_dataset.py
.venv\Scripts\python src\data_validation.py
.venv\Scripts\python src\data_dictionary.py
```

`data_validation.py` exits with code 1 if any rule fails and writes
`reports/phase08/validation_results.csv` and `data_quality_report.json`. Run it
after every rebuild, then regenerate the dictionary (a test fails if it is stale).

## Glossary

- **SHA-256** — a 64-character fingerprint of a file's bytes. Change one byte
  and the fingerprint changes completely, so equal fingerprints prove two files
  are identical.
- **Provenance** — where a piece of data came from and everything done to it since.
- **Raw vs processed** — raw is exactly as obtained; processed data is always
  rebuilt from raw by code, so every step can be repeated and checked.
- **Modelled (reanalysis) weather** — weather estimated by a physics model on a
  grid (e.g. NASA POWER), not read from one thermometer.
- **Data leakage** — letting future or test-period information influence
  training; it makes a model look better than it really is.
