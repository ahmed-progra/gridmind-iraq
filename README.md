# GridMind Iraq — Data Layer (PERSON 01)

Data engineering and data preparation workspace for **GridMind Iraq**, an AI
decision-support platform for Iraq's electricity sector (WattWise AI
forecasting, GridGuard AI anomaly detection, dashboard, alerts, GridCopilot).
This repository holds the **data layer only**: an immutable raw snapshot,
audits, cleaning, features and documented handoffs to PERSON 02 (frontend) and
PERSON 03 (AI, backend, integration).

GridMind Iraq is a decision-support system: it does not control the grid, and
its outputs are observations and predictions, never confirmed faults.

## Results and demonstration

For next-day consumption across 130 Erbil homes, the 28-input weather-free reference averaged **357.97 kWh absolute error** on 365 validation days in 2023. The previous-seven-day mean averaged **383.41 kWh**, a 6.63% reduction with the reference. An experimental cycle-lag variant reached **340.17 kWh** on the same development year. This release scores development dates only. An earlier audit evaluated the reference and baselines on the reserved period; it cannot serve as a pristine blind test. Sensor readings carry explicit synthetic labels.

[Owner’s two-minute demo](reports/phase12/owner_guide.md) · [Validation chart](reports/phase12/validation_actual_vs_predicted.png) · [Local PowerPoint](reports/phase12/gridmind_person01.pptx) · [Completion evidence](reports/phase12/improvement_plan.md)

```powershell
.venv\Scripts\python.exe src\data_pipeline.py
.venv\Scripts\python.exe src\owner_demo.py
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
  equipment/           ETDataset ETTh/ETTm (CC BY-ND), 8 transformer-oil DGA samples (licence note: equipment/README.md)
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
                       catalog.py (where every dataset lives and how it is read; the airport station reader)
                       reference_forecast.py (weather-free next-day reference; refuses reserved dates),
                       forecast_experiments.py (development benchmarks), owner_demo.py (two-minute demo)
logs/                  log of the last pipeline run (not in git)
notebooks/             01_data_audit, 02_data_cleaning, 03_eda, 04_feature_engineering (executed)
scripts/               snapshot_raw_data.py, download_external.py, airport_coverage.py
tests/                 pytest: one file per pipeline step, plus catalog, raw snapshot, downloads, fixtures,
                       reference forecast and experiments
graphify-out/          generated code map (knowledge graph of src/, scripts/ and docs); refresh with
                       `graphify update .`, never edit by hand
reports/phase00/       project inventory + initial technical report
reports/phase01/       dataset research report, comparison table, source registry
reports/phase02..11/   audit, cleaning, EDA, features, sensors, forecasting data, validation, handoff,
                       pipeline, final review
reports/phase12/       PERSON 01 completion: forecast evidence, owner guide, PowerPoint, audit records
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

Run every command with `.venv\Scripts\python`. A system Python without the pinned
scikit-learn cannot import `reference_forecast.py`, so pytest stops at collection.

**What a public clone can do.** Everything the pipeline needs is in git, so a clone rebuilds every
output (502 validation checks, 17 outputs identical to the committed dataset version), as CI does on
every push. The tests give 148 passed, 38 skipped there: 37 raw files are kept out of git for size or
licence (see `.gitignore`), so their fingerprint checks skip, plus the optional prototype check. Those
files are context and evidence, not pipeline inputs, and can only be restored from the original data
package (below).

Google Colab: `!pip install -r requirements.txt` works, but Colab ships its own
Python and packages, so exact reproduction has been verified only in the pinned local environment.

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
at the first problem (exit code 1), validates all outputs, regenerates
the data dictionary and records the new dataset version in
`data/output_manifest.csv`. Details: [`pipeline_documentation.md`](pipeline_documentation.md).

## Reproduce the development evidence

These commands rebuild the forecast comparisons the reports cite. They use development dates only (through 2023-12-31) and write only the files listed.

```powershell
.venv\Scripts\python src\forecast_experiments.py                    # 2022 and 2023 comparisons
.venv\Scripts\python scripts\airport_coverage.py                    # airport temperature coverage per day
.venv\Scripts\python src\reference_forecast.py --target 2023-12-16  # one forecast record (JSON)
.venv\Scripts\python src\owner_demo.py                              # read-only two-minute demo
```

| Command | Writes | Expected result |
|---|---|---|
| `forecast_experiments.py` | `reports/phase12/validation_metrics.csv`, `validation_predictions.csv`, `comparison_predictions_2022.csv`, `paired_mae_intervals.csv`, `validation_actual_vs_predicted.png` | 2023 MAE 357.97 kWh for the reference, 383.41 for the seven-day mean, 340.17 for the cycle-lag challenger |
| `airport_coverage.py` | `reports/phase12/airport_temperature_coverage.csv` | 1,828 of 1,995 days have at least 18 temperature reports; 1,808 have at least 18 distinct hours with a quality-checked temperature |
| `reference_forecast.py --target 2023-12-16` | nothing | forecast 2,816.7 kWh, seven-day baseline 2,483.0, actual 2,741.9 |
| `owner_demo.py` | nothing | the 130 households' raw readings for 2023-12-16 sum to 2,741.886 kWh; the forecast is 2,816.7; one row from synthetic asset TX-SYN-01 |

A target on or after 2024-01-01 is refused with an error, because those days are reserved for PERSON 03's final evaluation.

Common errors:

| Message | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'sklearn'` | run with a system Python | use `.venv\Scripts\python` (see Setup) |
| `error: PERSON 01 reference forecasts are restricted to development dates through 2023-12-31` | target on or after 2024-01-01 | pick a 2021–2023 date; the test period is reserved |
| `error: 2019-06-01 is not in the forecasting table (2020-04-01 to 2025-06-17)` | date outside the table (the first 91 days are warm-up) | pick a date inside the stated range |
| `error: 2020-06-01 has only 61 earlier days; the reference model needs a full year` | less than 365 days of history | pick a target from 2021-04-01 onwards |
| `FileNotFoundError: ...data\processed\...` | processed tables not built yet | run `.venv\Scripts\python src\data_pipeline.py` first |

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

- **Baseline** — a simple rule used for comparison. Here it is the mean consumption of the previous seven days.
- **Validation** — a development period used to compare choices. The final test period is reserved separately.
- **MAE** — the mean absolute difference between each prediction and its actual total, in kWh per day for the sample.
- **Lag** — an earlier reading available when the forecast is issued. A three-day lag uses the reading three days earlier.
- **Synthetic event label** — an event deliberately injected by the generator. A threshold warning is a separate rule on the readings.

## Licence

The code (`src/`, `scripts/`, `tests/`, notebooks) is released under the
[MIT licence](LICENSE). The datasets are **not** covered by it: each keeps its
own licence, listed per source in [`DATA_SOURCES.md`](DATA_SOURCES.md). Some
of them forbid sharing modified copies or any redistribution, which is why
those files are kept out of git (see `.gitignore`).
