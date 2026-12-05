# Reference forecast

A user asks for the next-day total consumption of the 130 Erbil homes for one development date and gets one JSON forecast record; dates the reference may not or cannot forecast are refused with a one-line error and exit code 2.

## Sub-features

- `forecast-dev` prints the record for 2023-12-16.
- `forecast-reserved` refuses any target on or after 2024-01-01.
- `forecast-outside` refuses a date not in the forecasting table.
- `forecast-short` refuses a date with under 365 earlier days.

## How to get to it (user POV)

- Run `.venv\Scripts\python src\reference_forecast.py --target <YYYY-MM-DD>` from the repository root.

## Driving it with verify.py

Preconditions:

- Doctor passes; `data/processed/forecasting/forecasting_ready_dataset.csv` is present.

- **Development date.** Run `verify.py run forecast-dev --expect '"forecast_kwh": 2816.7' --expect '"baseline_kwh": 2483.0' --expect '"actual_kwh": 2741.9' --expect '"cutoff": "2023-12-15"' -- PY src/reference_forecast.py --target 2023-12-16`. Exit 0; the record also has `"lower_kwh": null`.
- **Reserved date.** Run `verify.py run forecast-reserved --expect-exit 2 --expect "restricted to development dates through 2023-12-31" -- PY src/reference_forecast.py --target 2024-01-05`. Exit 2; stderr has no `Traceback`.
- **Outside the table.** Run `verify.py run forecast-outside --expect-exit 2 --expect "is not in the forecasting table (2020-04-01 to 2025-06-17)" -- PY src/reference_forecast.py --target 2019-06-01`.
- **Short history.** Run `verify.py run forecast-short --expect-exit 2 --expect "has only 364 earlier days" -- PY src/reference_forecast.py --target 2021-03-31`. The next day, 2021-04-01, is the first accepted target.
- **Proof.** The four evidence files under `logs/verify/<VERIFY_RUN_ID>/` all read `result: PASS`.

## Gotchas

- The global `python` fails with `ModuleNotFoundError: No module named 'sklearn'`; always use `PY`.
- Do not "check" the model on 2024 or 2025 dates by any other route: those days are reserved and unscored in this release.
- `actual_kwh` is rounded to one decimal; the raw source total for 2023-12-16 is 2,741.886 (see the owner demo).
