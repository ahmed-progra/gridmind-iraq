# GridMind Iraq — Data Layer (PERSON 01)

Data engineering and data preparation workspace for **GridMind Iraq**, an AI
decision-support platform for Iraq's electricity sector (WattWise AI
forecasting, GridGuard AI anomaly detection, dashboard, alerts, GridCopilot).
This repository holds the **data layer only**: an immutable raw snapshot,
audits, cleaning, features and documented handoffs to PERSON 02 (frontend) and
PERSON 03 (AI, backend, integration).

GridMind Iraq is a decision-support system: it does not control the grid, and
its outputs are observations and predictions, never confirmed faults.

**Status (2026-12-01):** Phases 00–11 done — raw snapshot, research, audit,
cleaning, EDA, features, synthetic sensor data, forecasting-ready dataset, data
validation (441 checks, all passing), handoff documentation, the one-command
pipeline and the final review. Each phase has a report in `reports/phaseNN/`.

```powershell
.venv\Scripts\python src\data_pipeline.py     # rebuild, validate, document and version every output (~15 s)
```

## Start here

| Document | For |
|---|---|
| [`DATA_HANDOFF.md`](DATA_HANDOFF.md) | PERSON 02 and 03: what to load, KPIs, agent-tool data, **known limitations** |
| [`DATA_SCHEMA.md`](DATA_SCHEMA.md) | stable paths, keys, time conventions, target, proposed output contracts |
| [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) | every column of every output (generated; CSV copy in `data/data_dictionary.csv`) |
| [`DATA_SOURCES.md`](DATA_SOURCES.md) | origin, URLs, download dates, licences, transformation history |
| [`reports/phase11/`](reports/phase11/) | final data report, competition presentation, judges' Q&A, project checklist |
| [`pipeline_documentation.md`](pipeline_documentation.md) | how the pipeline runs, its steps, errors, reproducibility, how to change it |

## Layout

```
data/raw/              immutable copies of every source file — never edit
  electricity/         Erbil households + daily totals, ESHED-38
  weather/             ERA5-Land (Open-Meteo), NOAA GHCNh Erbil airport, NASA POWER (4 cities),
                       rejected Erbil "station" columns (+ flags)
  equipment/           ETDataset ETTh/ETTm (CC BY-ND), 8 transformer-oil DGA samples
  statistics/          EIA, boundaries; COSIT, Iraq Energy Monitor, KRSO and IOM files are local only
                       (licence: not redistributable; see DATA_SOURCES.md §3)
  prior_session/       files computed or written by the earlier Codex session (evidence, not inputs)
  source_files/        original downloads (erbil.xlsx, ESHED xlsx, PDFs) — not in git
  raw_manifest.csv     SHA-256, provenance labels and shape of every snapshotted file
  download_manifest.csv  URL, SHA-256, licence and access time of every Phase 01 download
data/processed/        cleaned, feature and forecasting outputs (rebuilt by the pipeline)
data/synthetic/        SYNTHETIC transformer sensor data (is_synthetic=1) + generation metadata
data/output_manifest.csv  SHA-256 of every output: the current dataset version
src/                   data_pipeline.py (entry point) runs data_cleaning.py, feature_engineering.py,
                       forecasting_dataset.py (+ shared metrics), generate_sensor_data.py,
                       data_validation.py, data_dictionary.py
logs/                  log of the last pipeline run (not in git)
notebooks/             01_data_audit, 02_data_cleaning, 03_eda, 04_feature_engineering (executed)
scripts/               snapshot_raw_data.py, download_external.py
tests/                 one test file per pipeline step (pytest)
reports/phase00/       project inventory + initial technical report
reports/phase01/       dataset research report, comparison table, source registry
reports/phase02..11/   audit, cleaning, EDA, features, sensors, forecasting data, validation, handoff,
                       pipeline, final review
```

## Rules

1. **Raw data is read-only.** Cleaning writes new files under `data/processed/`
   (created in Phase 03). The test suite fails if any raw byte changes.
2. **Every file carries provenance** in `raw_manifest.csv`:
   - `kind` — how we got it: `original_source`, `extract`, `derived`,
     `transcribed`, `prior_doc`.
   - `nature` — what it is: `measured`, `official`, `modelled`, `survey`,
     `compilation`, `unknown_origin`, `computed`, `documentation`.
   - Synthetic data lives only in `data/synthetic/`, carries `is_synthetic = 1`,
     and is never mixed with real data without that column (validated).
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
.venv\Scripts\python src\data_pipeline.py                  # everything, from the raw files
.venv\Scripts\python src\data_pipeline.py --from features  # after editing one step
.venv\Scripts\python -m pytest -q
```

The pipeline checks the raw inputs against their SHA-256, runs every step, stops
at the first problem (exit code 1), validates all outputs (441 rules), regenerates
the data dictionary and records the new dataset version in
`data/output_manifest.csv`. Details: [`pipeline_documentation.md`](pipeline_documentation.md).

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

## Licence

The code (`src/`, `scripts/`, `tests/`, notebooks) is released under the
[MIT licence](LICENSE). The datasets are **not** covered by it: each keeps its
own licence, listed per source in [`DATA_SOURCES.md`](DATA_SOURCES.md). Some
of them forbid sharing modified copies or any redistribution, which is why
those files are kept out of git (see `.gitignore`).
