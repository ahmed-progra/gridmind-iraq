---
name: verify-gridmind
description: Prove the GridMind Iraq PERSON 01 data layer works the way a user runs it, from the command line on Windows — the one-command pipeline, the reference forecast CLI, the owner demo and the synthetic sensor generator — and capture evidence. Use after changing src/, scripts/ or data/, before a commit or handoff, or when asked to verify, demo or prove the data layer.
---

# Verify the GridMind data layer

The product surface is four Python command-line tools run from the repository root with the repository's own `.venv`. There is no server and no UI. A verification run executes them exactly as `README.md` documents, records each command's output and exit code, and compares the result with the expected values below.

Read [features/README.md](features/README.md), then the feature file for what you are proving. Each feature file lists the exact commands and the observable result that counts as proof.

## Launch

Nothing stays running. Launch means the environment exists:

```powershell
uv venv .venv --python 3.12.10
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

On this machine pip downloads of large wheels time out; `uv pip install --offline --python .venv\Scripts\python.exe -r requirements.txt` installs the pinned wheels from the local uv cache in seconds. Ready means the doctor below passes. Never use the global `python`: it has no scikit-learn.

## Doctor

Run first, and again whenever a result looks wrong. Read-only.

```powershell
.venv\Scripts\python .claude\skills\verify-gridmind\scripts\verify.py doctor
```

All six lines must start with `ok`. The `info` line reports the commit, whether `data/` or `src/` have uncommitted changes, and whether `GRIDMIND_DATA` is set (only one test needs it).

## Drive

Every proof step goes through the recorder so the command, exit code, stdout and stderr are saved:

```powershell
$env:VERIFY_RUN_ID = "run-$(Get-Date -Format yyyyMMdd-HHmmss)"
.venv\Scripts\python .claude\skills\verify-gridmind\scripts\verify.py run <label> [--expect-exit N] [--expect "text"]... -- PY <script> <args>
```

`PY` stands for the repository `.venv` Python. The recorder exits 1 if the exit code or any `--expect` text differs, so a failed step is visible without reading the log. Use the commands in the feature files verbatim.

## Evidence

- Location: `logs/verify/<VERIFY_RUN_ID>/<label>.txt` (inside the repo, ignored by git). Name it in your report.
- Each file holds the command, working directory, exit code, missing expected text, PASS/FAIL, stdout and stderr.
- Proof standards: run the real documented command, never an internal function or a test-only path. For a step that writes files, also prove the side effect (the output manifest, the generated file's row count), not only the log line. A dry or partial run is not a proof of a full run.
- Never score forecasts for target dates on or after 2024-01-01. Those days are reserved for PERSON 03's final evaluation; proving that the CLI refuses them is the only allowed use.

## Cleanup

- The pipeline rewrites delivered outputs in place; a correct run leaves them byte-identical, so there is nothing to undo. If the manifest check fails, do not commit: report the diff (`git diff --stat -- data reports/phase08 DATA_DICTIONARY.md`).
- The sensor journey writes only under `logs/verify/<VERIFY_RUN_ID>/sensors/`. Delete that folder after recording its row count; keep the `.txt` evidence files.
- Kill nothing by name. These commands exit on their own.

## Isolation

One checkout supports one mutating run at a time: two pipeline runs, or a pipeline run while tests read the outputs, can see half-written files. Read-only journeys (doctor, forecast, owner demo) can run alongside each other. For a clean-room proof, copy the checkout to a temporary folder and run the same commands there.
