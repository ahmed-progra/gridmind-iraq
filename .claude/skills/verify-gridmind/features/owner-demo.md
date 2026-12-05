# Owner demo

A user runs one read-only command that traces the 130 households' raw readings for 2023-12-16 through cleaning to the reference forecast record, and loads one synthetic transformer row that is labelled as synthetic.

## Sub-features

- `demo-trace` shows the raw source total equals the cleaned total and the forecast record.
- `demo-synthetic` shows the equipment row carries `is_synthetic: true` and its generator seed.

## How to get to it (user POV)

- Run `.venv\Scripts\python.exe src\owner_demo.py` from the repository root (README "Reproduce the development evidence").

## Driving it with verify.py

Preconditions:

- Doctor passes.

- **Trace.** Run `verify.py run owner-demo --expect '"source_total_kwh": 2741.886' --expect '"forecast_kwh": 2816.7' --expect '"baseline_kwh": 2483.0' -- PY src/owner_demo.py`. Exit 0.
- **Synthetic label.** In the same evidence file, the `equipment` block reads `"asset_id": "TX-SYN-01"`, `"is_synthetic": true` and `"generator_seed": 42`. Re-run with `--expect '"is_synthetic": true' --expect '"asset_id": "TX-SYN-01"'` under the label `owner-demo-synthetic` to record it as its own check.
- **Proof.** Both evidence files read `result: PASS`; `git status --porcelain` is unchanged by the demo.

## Gotchas

- The demo raises if the forecast record and the cleaned total disagree; a `ValueError` here means the delivered tables are stale, so run the pipeline journey first.
- The demo date is fixed at 2023-12-16. It is not a "today" forecast.
