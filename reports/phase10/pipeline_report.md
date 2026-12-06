# Phase 10 — Final Data Pipeline Report

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Code:** [`src/data_pipeline.py`](../../src/data_pipeline.py) ·
**Tests:** [`tests/test_data_pipeline.py`](../../tests/test_data_pipeline.py) ·
**Docs:** [`pipeline_documentation.md`](../../pipeline_documentation.md)

```powershell
.venv\Scripts\python src\data_pipeline.py
```

## 1. Phase status

**Completed.** One command rebuilds all 17 data outputs from the hash-locked raw
files. It runs 8 steps, validates everything with 502 checks, regenerates the
data dictionary and records a SHA-256 dataset version. It stops with exit code 1
and a readable message at the first problem. A full run takes a few seconds (**4.4 s** when measured on 2026-12-05).

## 2. Work performed

1. **Each script became a module with a `run()` function** (`feature_engineering`,
   `forecasting_dataset`, `generate_sensor_data`, `data_validation.report`,
   `data_dictionary`). Each still runs alone from the command line.
2. **Renamed `cleaning_pipeline.py` → `data_cleaning.py`** (the master prompt's
   name; code unchanged). References were updated in the README, docs, reports,
   the cleaning notebook and the tests. The notebook re-executes cleanly.
3. **`src/data_pipeline.py`**, the orchestrator:
   - `inputs` step: all 13 raw inputs and 3 configuration files must exist,
     and all 75 raw files present must match their recorded SHA-256;
   - steps run in dependency order, with timing and logging (console +
     `logs/pipeline.log`);
   - any exception becomes a `PipelineError` naming the step; the traceback
     goes to the log;
   - a failed validation rule stops the run before the dictionary and the version;
   - `manifest` step: writes `data/output_manifest.csv` and logs what changed
     since the previous version;
   - library use: `run_pipeline(start)` and `load(name)` (dates parsed).
4. **Tests** (`tests/test_data_pipeline.py`, 7 tests). Failures are injected without
   touching any raw file:
   - a wrong recorded hash and an unrecorded input are both caught;
   - a crashing step stops the run, naming the step;
   - a failed validation stops the run;
   - a partial run turns the health badge off, and a late start validates first;
   - a manifest missing a required output is refused;
   - an unknown step is refused;
   - the files on disk equal the recorded version;
   - the version hash ignores line endings;
   - `load` parses dates and refuses unknown names.
5. **Documentation:** `pipeline_documentation.md` covers the flow, commands,
   step inputs and outputs, the 8 requested capabilities, error messages and
   fixes, reproducibility, library use, how to change it, and limits. README,
   `DATA_HANDOFF.md` and `DATA_SCHEMA.md` now point to the pipeline.

## 3. Real results

| Check | Result |
|---|---|
| Full run in place | 8 steps, 4.4 s, exit 0; all 502 validation checks passed (2026-12-05) |
| Byte-identical rebuild | git found every data output identical to the committed version; only `DATA_DICTIONARY.md` changed (it now names `data_cleaning.py`) |
| Rebuild from nothing | in an empty folder with only `src/`, `data/raw/` and the 3 configuration files: 8 steps, 5.1 s, **17 of 17 outputs identical** to the repository's by content hash, including the local-only ETT file |
| Idempotence | a second run logged `17 identical, 0 new or changed, 0 removed` |
| Test suite | 185 passed, 1 skipped on 2026-12-05, in the repository `.venv` and in a fresh pinned venv (the skip: the prototype hash check needs `GRIDMIND_DATA`). A clean checkout without the git-excluded raw files gives 148 passed, 38 skipped. |

## 4. Decisions

- **A thin orchestrator over existing modules, not a rewrite.** The step logic
  was already tested; moving it would only add risk.
- **No workflow framework** (Airflow, Prefect, Make). There are 8 steps in a
  fixed order taking 5 seconds. A dictionary of functions is enough, and anyone
  can read it.
- **Always a full rebuild.** It is fast enough that incremental logic would cost
  more than it saves. `--from` covers editing one step.
- **Version = content hashes with line endings read as LF.** Builds on Windows
  and Linux compare equal, and no timestamp makes two identical builds look different.
- **Modules are imported inside their step.** The validator reads files that
  earlier steps write, so importing it up front would break a rebuild from an
  empty folder.

## 5. Problems met

- The first plan for the "rebuild from nothing" test deleted the outputs in the
  repository. A safety hook held that command (it contained `rm -rf`), so it
  never ran and nothing was deleted. The same proof was then done without
  deleting anything, in a scratch copy holding only code, raw data and configuration.
- An edit placed the new `run()` function after the script's `__main__` block,
  which would have raised a NameError. It was caught on review and fixed before
  any run.

## 6. Remaining limits

- Spans and the sensor run are fixed to the delivered data
  (`pipeline_documentation.md` §7 and §9).
- No scheduler: new raw data arrives through the snapshot or download scripts.
- Assertions guard data invariants inside the steps. Running Python with `-O`
  would disable them; the pipeline is not meant to be run that way.

## 7. Integration status

- **PERSON 03:** `run_pipeline()` and `load(name)` are the entry points
  (`pipeline_documentation.md` §6). `PipelineError` carries a readable message a
  backend can return. Outputs, paths and contracts are unchanged since Phase 09.
- **PERSON 02:** nothing changes for the dashboard. The data-health badge can
  also show the dataset version (`data/output_manifest.csv`).

## 8. Next phase

**Phase 11 — Final review & competition readiness:**
- a final review of sources, quality, cleaning, features, synthetic transparency,
  leakage, reproducibility, integration and documentation;
- prepared answers to the likely competition questions;
- a concise technical report of the PERSON 01 contribution.
