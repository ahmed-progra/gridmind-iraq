# Pipeline rebuild

A user rebuilds every delivered table from the hash-checked raw files with one command; the run validates all outputs and reports that the dataset version did not change.

## Sub-features

- `pipeline-steps` lists the 8 steps without running them.
- `pipeline-full` runs all steps, passes 502 validation checks with 0 skipped, and reports 17 identical outputs.
- `pipeline-manifest` leaves `data/output_manifest.csv` equal to the committed one.
- `pipeline-tests` runs the test suite against the rebuilt outputs.

## How to get to it (user POV)

- Run `.venv\Scripts\python src\data_pipeline.py --list` to see the steps.
- Run `.venv\Scripts\python src\data_pipeline.py` for a full rebuild.
- Run `.venv\Scripts\python -m pytest -q -rs` for the tests (as CI runs them).

## Driving it with verify.py

Preconditions:

- Doctor passes; no other run is using this checkout.
- `git status --porcelain -- data/output_manifest.csv` is empty, so the manifest check compares against the committed version.

- **List steps.** Run `verify.py run pipeline-steps --expect "inputs" --expect "manifest" -- PY src/data_pipeline.py --list`. Exit 0, eight step lines.
- **Full rebuild.** Run `verify.py run pipeline-full --expect "502 validation checks passed, 0 skipped" --expect "17 identical, 0 new or changed, 0 removed" -- PY src/data_pipeline.py`. Exit 0.
- **Manifest unchanged.** Run `verify.py run pipeline-manifest -- git diff --exit-code -- data/output_manifest.csv`. Exit 0 and empty stdout.
- **Tests.** Run `verify.py run pipeline-tests --expect "passed" -- PY -m pytest -q -rs -p no:cacheprovider`. Exit 0. Expected on this machine: `185 passed, 1 skipped`; the skip is `test_matches_prototype_pins` unless `GRIDMIND_DATA` points at the prototype's data folder.
- **Proof.** All four evidence files read `result: PASS`.

## Gotchas

- `--from <step>` runs a partial rebuild; it marks the quality report as not passing until `validate` runs again. A partial run is not a proof of a full rebuild.
- A raw file that changed or is missing stops the run at `inputs` with exit 1; restore it, never edit raw data.
- In a clean clone the 37 git-excluded raw files are absent: tests then show `148 passed, 38 skipped` once the pipeline has run (39 skipped before it, because the data-dictionary check needs the locally built ett_hourly.csv), which is expected there and is not a failure.
- Line endings: the manifest hashes content with CRLF normalised to LF, so a Windows checkout and CI agree.
