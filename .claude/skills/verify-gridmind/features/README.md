# GridMind data layer verification map

The maintained source for proving the user-facing behaviour of the PERSON 01 data layer. Read this index, then use the matching feature file as the recipe.

## Baseline preconditions

- Repository root is the working directory.
- `.venv` exists and `verify.py doctor` prints six `ok` lines.
- `$env:VERIFY_RUN_ID` is set once per verification run so all evidence lands in one folder.
- No other pipeline run, test run or generator run is active in this checkout.

## Driving conventions

- Run every proof step through `verify.py run <label> ... -- PY <command>`.
- Treat commands, flags and expected text as literal.
- Start each journey from the committed state unless its preconditions say otherwise.
- A journey that fails stays failed: report the evidence file and the unmet expectation. Never loosen an expectation to make it pass.

## Proof and skip reporting

- CLI proof is the evidence file: command, exit code, stdout, stderr.
- A step that writes files needs a second, read-only check of the result.
- Report an unreachable step with the attempted command and the unmet precondition. Do not report a skipped entry point as verified through another one.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behaviour, then exactly four H2 sections: `Sub-features`, `How to get to it (user POV)`, `Driving it with verify.py`, `Gotchas`.

## Features

- [Reference forecast](./reference-forecast.md) covers a development-date forecast record and the three refusals (reserved date, date outside the table, under a year of history).
- [Owner demo](./owner-demo.md) covers tracing 130 raw readings to the forecast record and the labelled synthetic sensor row.
- [Pipeline rebuild](./pipeline-rebuild.md) covers the one-command rebuild, the 502 validation checks, the output manifest and the test suite.
- [Synthetic sensors](./synthetic-sensors.md) covers generating a small labelled sensor set into a scratch folder.
