# Synthetic sensors

A user generates a labelled synthetic transformer sensor set for chosen assets and dates into a folder of their choice; every row is flagged synthetic and the run reports its anomaly share.

## Sub-features

- `sensors-small` writes a two-asset, one-month set to a scratch folder.
- `sensors-metadata` writes `generation_metadata.json` beside it with matching row counts.
- `sensors-range` refuses dates outside 2020-01-01 to 2025-06-17.

## How to get to it (user POV)

- Run `.venv\Scripts\python src\generate_sensor_data.py --assets <n> --start <date> --end <date> --out <folder>`.

## Driving it with verify.py

Preconditions:

- Doctor passes. `$env:VERIFY_RUN_ID` is set; the scratch folder is `logs/verify/$env:VERIFY_RUN_ID/sensors`.

- **Small set.** Run `verify.py run sensors-small --expect "synthetic: 1488 rows" -- PY src/generate_sensor_data.py --assets 2 --start 2024-01-01 --end 2024-01-31 --out logs/verify/$env:VERIFY_RUN_ID/sensors`. Exit 0 (2 assets × 744 hours = 1,488 rows).
- **Metadata.** Run `verify.py run sensors-metadata --expect "1488" --expect "True" -- PY -c "import json,pandas as p,sys; d=sys.argv[1]; m=json.load(open(d+'/generation_metadata.json')); s=p.read_csv(d+'/synthetic_sensor_data.csv'); print(m['rows'], len(s)==m['rows'], bool(s.is_synthetic.eq(1).all()))" logs/verify/$env:VERIFY_RUN_ID/sensors`. Exit 0; prints `1488 True True`.
- **Out of range.** Run `verify.py run sensors-range --expect-exit 1 --expect "start and end must be ordered local dates within 2020-01-01 through 2025-06-17" -- PY src/generate_sensor_data.py --start 2019-12-01 --end 2019-12-31 --out logs/verify/$env:VERIFY_RUN_ID/sensors-bad`.
- **Proof.** The three evidence files read `result: PASS`; `git status --porcelain -- data` is unchanged. Then delete `logs/verify/$env:VERIFY_RUN_ID/sensors*` folders and keep the `.txt` files.

## Gotchas

- Without `--out` the generator overwrites the delivered `data/synthetic/sensors/` files. Always pass `--out` during verification.
- The generator also writes `ett_hourly.csv` into the `--out` folder on every run, reshaped from the tracked `data/raw/equipment/ETTh1.csv` and `ETTh2.csv` (the reshaped file is git-ignored: CC BY-ND forbids sharing modified copies).
- The default 10-asset year takes longer and is what the pipeline delivers; the small set proves the command, not the delivered release.
