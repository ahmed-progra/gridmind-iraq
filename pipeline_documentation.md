# GridMind Iraq — Data Pipeline Documentation

One command rebuilds every data output from the raw files, validates it,
documents it and records its version:

```powershell
.venv\Scripts\python src\data_pipeline.py
```

It takes about 15 seconds on a laptop. Exit code `0` means every step ran and all
441 validation rules passed. `1` means it stopped, and the log says where and why.

## 1. Flow

```
data/raw/ (hash-locked)        reports/phase02,05,06 (earlier decisions)
        │                                │
 [inputs]  required files present? SHA-256 = manifest?
        │
 [clean]        data_cleaning.py ──▶ data/processed/electricity/*, weather/*, consumption_weather_daily.csv
        │
 [features]     feature_engineering.py ──▶ data/processed/features/engineered_dataset.csv
        │
 [forecasting]  forecasting_dataset.py ──▶ data/processed/forecasting/* (table, split config, schema)
        │
 [sensors]      generate_sensor_data.py ──▶ data/synthetic/sensors/*, data/processed/equipment/ett_hourly.csv
        │
 [validate]     data_validation.py ──▶ reports/phase08/validation_results.csv, data_quality_report.json
        │       (any failed rule stops the pipeline here)
 [dictionary]   data_dictionary.py ──▶ DATA_DICTIONARY.md, data/data_dictionary.csv
        │
 [manifest]     ──▶ data/output_manifest.csv (SHA-256 of every output = the dataset version)
```

Each step is a plain `run()` function in its own module. Every module still runs
alone (`python src\feature_engineering.py`). `data_pipeline.py` only checks the
inputs, runs the steps in order, stops at the first problem and versions the result.

## 2. Running it

| Command | Does |
|---|---|
| `python src\data_pipeline.py` | every step, starting from the raw files |
| `python src\data_pipeline.py --from features` | re-run from one step onward, e.g. after editing feature code |
| `python src\data_pipeline.py --list` | list the steps |
| `python -m pytest -q` | unit tests (run them too before committing) |

Run from the repository root, **without** `-I`: the pipeline imports its sibling
modules from `src/`. Each run overwrites `logs/pipeline.log` (git-ignored), which
records the time, step, module and message of every log line.

## 3. Steps, inputs and outputs

| Step | Function | Reads | Writes |
|---|---|---|---|
| `inputs` | `data_pipeline.check_inputs` | `data/raw/raw_manifest.csv`, `download_manifest.csv`, the 13 raw input files, 3 configuration files | nothing |
| `clean` | `data_cleaning.run` | Erbi-Red 2 households + daily totals, ESHED survey, ERA5-Land JSON, NASA POWER CSV, GHCNh PSV, ESHED↔Erbil mapping | 5 CSVs + `cleaning_log.json` in `data/processed/` |
| `features` | `feature_engineering.run` | `consumption_weather_daily.csv` | `features/engineered_dataset.csv` |
| `forecasting` | `forecasting_dataset.run` | engineered dataset, `reports/phase05/feature_dictionary.csv` | `forecasting/forecasting_ready_dataset.csv`, `temporal_split_config.json`, `forecasting_schema.json` |
| `sensors` | `generate_sensor_data.run` | GHCNh hourly, `clean_consumption.csv`, ETTh1/ETTh2 | `data/synthetic/sensors/*` (seed 42, 10 assets, 2024), `equipment/ett_hourly.csv` (local only) |
| `validate` | `data_validation.report` | every output above, raw weather coordinates, the JSON contracts | `reports/phase08/validation_results.csv`, `data_quality_report.json` |
| `dictionary` | `data_dictionary.run` | every output, `sensor_schema.json` | `DATA_DICTIONARY.md`, `data/data_dictionary.csv` |
| `manifest` | `data_pipeline.manifest` | all 17 outputs | `data/output_manifest.csv` |

### Capabilities requested in the master prompt

| Capability | Where |
|---|---|
| 1. Dataset loading | `clean` reads every source; `data_pipeline.load(name)` returns any delivered dataset with dates parsed |
| 2. Dataset validation | `inputs` (raw files exist and are unchanged) and `validate` (441 rules on the outputs) |
| 3. Cleaning | `clean`: QA flags instead of deletions, label typo fix, join assertions |
| 4. Date processing | `clean`: GHCNh UTC → Asia/Baghdad days, ERA5 local days; `features`: calendar features |
| 5. Feature engineering | `features`, `forecasting` (retained features, baselines, split) |
| 6. Dataset integration | `clean`: consumption + weather joined on the local day, row count asserted |
| 7. Quality checking | `validate`, plus the QA flags and counts written by `clean` |
| 8. Exporting processed files | every step writes CSV/JSON to stable paths (`DATA_SCHEMA.md` §1); `manifest` versions them |

Deliverable files: `src/data_pipeline.py`, `src/data_cleaning.py` (renamed from
`cleaning_pipeline.py`; same code), `src/feature_engineering.py`,
`src/data_validation.py`, `requirements.txt`, and this document.

## 4. When it stops (error handling)

The pipeline never continues past a problem, and never writes a "success" after one.

| Situation | Message (example) | What to do |
|---|---|---|
| Raw file missing | `missing required input: data/raw/weather/ghcnh_IZI0000ORER_2024.psv` | restore with `scripts/download_external.py` or `scripts/snapshot_raw_data.py` |
| Raw file edited or corrupted | `SHA-256 mismatch (raw file changed): data/raw/...` | restore the original; raw data is never edited |
| New raw file not recorded | `required input not in any raw manifest: ...` | add it through the snapshot or download script, so it gets a hash and provenance |
| Data invariant broken inside a step | `step 'clean' failed - AssertionError: join changed the number of days` | the message names the broken rule; fix the input or the code |
| Validation rule fails | `step 'validate' failed - 2 of 441 validation checks failed (...)` | each failure is logged above it and listed in `validation_results.csv` |
| Unexpected exception | `STOPPED: step '...' failed - TypeError: ...` plus the full traceback in the log | debug from the traceback |

Steps also guard themselves with assertions. For example, the household totals
must equal the raw daily file, a join must not change the row count, and features
must have no gaps after the warm-up period.

## 5. Reproducibility and versioning

- **Deterministic.** There is no randomness except the sensor generator, which
  is seeded (42). No output contains a timestamp. Raw inputs are hash-locked.
- **Dataset version.** `data/output_manifest.csv` lists the SHA-256 of all 17
  outputs. Line endings are read as LF, so a Windows build and a Linux build of
  the same data get the same hash. Each run logs what changed since the previous
  version, and a test checks that the files on disk match the manifest.
- **Proof (2026-12-01):**
  1. **In place.** A full run rewrote every output; git found all data files
     byte-identical to the committed versions.
  2. **From nothing.** In an empty folder holding only `src/`, `data/raw/` and
     the 3 configuration files, the pipeline rebuilt all 17 outputs with
     hashes identical to the repository's, including the local-only ETT file.
  3. **Idempotent.** A second run reported `17 identical, 0 new or changed`.

## 6. Using it from code (PERSON 03)

```python
import sys; sys.path.insert(0, "src")
from data_pipeline import run_pipeline, load, PipelineError
from data_validation import validate, failures
from forecasting_dataset import scoring_rows, evaluate

run_pipeline()                                   # or run_pipeline("validate")
df = load("forecasting_ready")                   # dates parsed; names as in DATA_SCHEMA.md
assert not failures(validate("forecasting_ready", df))
```

`run_pipeline` raises `PipelineError` with a readable message instead of exiting,
so a backend can catch it and return it.

## 7. Changing the pipeline

| Change | Also update |
|---|---|
| New or changed column | its producing module; a range rule in `data_validation.UNITS` (a column without a rule fails validation); `COLUMNS` in `data_dictionary.py` if it is a cleaning output |
| New dataset | the module that writes it; an entry in `data_validation.DATASETS`; `INFO` in `data_dictionary.py`; a step in `STEPS` if it needs one |
| New raw source | obtain it through `scripts/download_external.py` so it gets a hash, licence and access time; add it to `RAW_INPUTS` |
| Different sensor run (assets, period, seed, anomaly types, anomalous share) | run `generate_sensor_data.py` with options for experiments (`reports/phase06/synthetic_data_documentation.md` §2.1). The pipeline keeps the documented default, which the validator expects |

Then run `python src\data_pipeline.py` and `python -m pytest -q`. Commit the code
together with the outputs and `data/output_manifest.csv`.

## 8. Environment

Python 3.12.10 with the exact pins in `requirements.txt` (`README.md` → Setup).
The pipeline itself adds no packages, only the standard library and pandas.
Colab works, but its preinstalled package versions can change outputs at the
last float digit. The manifest would then report changed files: this is
exactly what it is for.

## 9. Limits

- **One machine, in memory.** The largest file has 260k rows. pandas is the right
  tool; Spark or a database would add complexity without a need.
- **Always a full rebuild.** At ~15 s, incremental runs are not worth their bugs.
  `--from` covers the edit-and-rerun case.
- **No scheduler.** New raw data arrives by hand (the snapshot or download
  scripts). When live feeds exist, run this command from cron or a task scheduler.
- **Fixed periods.** Validation spans match the delivered data. A longer extract
  needs `span` updated in `data_validation.DATASETS`.
