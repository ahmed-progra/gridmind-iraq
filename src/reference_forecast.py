r"""GridMind Iraq - reference next-day forecast: ridge on the 28 weather-free inputs, one target day.

A transparent yardstick for PERSON 03's models and an end-to-end check for PERSON 02's dashboard;
not the final WattWise model. For target day t it fits on every forecasting-table day before t
(nothing from day t or later, and no weather at all), then predicts t.

Run from the workspace root (no -I: it imports the sibling modules):
    .venv\Scripts\python src\reference_forecast.py --target 2023-12-16
Prints one forecast record in the DATA_SCHEMA.md section 5 format.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from feature_engineering import SPLITS
from forecasting_dataset import OUT, TARGET, weather_free_features

MODEL = "reference ridge, 28 weather-free inputs (src/reference_forecast.py)"


def forecast(target: str, table: pd.DataFrame | None = None) -> dict:
    """Forecast record for `target`, fitted on all earlier days of `table` (default: the delivered table)."""
    t = pd.Timestamp(target)
    if t >= pd.Timestamp(SPLITS["test"][0]):
        raise ValueError("PERSON 01 reference forecasts are restricted to development dates through 2023-12-31")
    if table is None:
        table = pd.read_csv(OUT / "forecasting_ready_dataset.csv", parse_dates=["date"])
    X = weather_free_features()
    past, row = table[table.date < t], table[table.date == t]
    if row.empty:
        raise ValueError(f"{target} is not in the forecasting table ({table.date.min().date()} to {table.date.max().date()})")
    if len(past) < 365:
        raise ValueError(f"{target} has only {len(past)} earlier days; the reference model needs a full year")
    model = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30), cv=TimeSeriesSplit(5)))
    model.fit(past[X], past[TARGET])
    r = row.iloc[0]
    return {"cutoff": (t - pd.Timedelta(days=1)).date().isoformat(), "target": t.date().isoformat(),
            "forecast_kwh": round(float(model.predict(row[X])[0]), 1), "lower_kwh": None, "upper_kwh": None,
            "nominal_coverage": None, "baseline_kwh": round(float(r.baseline_mean7), 1),
            "actual_kwh": round(float(r[TARGET]), 1), "model": MODEL, "evidence_ids": ["forecasting_ready"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="One reference next-day forecast (28 weather-free inputs).")
    ap.add_argument("--target", required=True, help="target day, YYYY-MM-DD")
    try:
        print(json.dumps(forecast(ap.parse_args().target), indent=1))
    except ValueError as e:  # sealed date, missing day or short history: user input, not a crash
        ap.error(str(e))
