r"""GridMind Iraq - Phase 05 feature engineering for next-day consumption forecasting.

Row t holds the target for day t and the features of a forecast issued at the
END of day t-1. Therefore:
- every feature derived from the target uses days <= t-1 only (shift before rolling);
- calendar features describe day t (known in advance);
- wx_* features use day t weather. At deployment that needs a weather FORECAST;
  in historical evaluation ERA5-Land actuals stand in for it, which is optimistic.
  wx_*_lag1 / wx_tmean_roll7 use observed past weather only.
- qa_* quality flags from Phase 03 are excluded (they look at future days).

Run from the workspace root:
    .venv\Scripts\python -I src\feature_engineering.py
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = PROC / "features" / "engineered_dataset.csv"
TARGET = "total_kwh"
LAGS = (1, 2, 3, 7, 14)
WINDOWS = (3, 7, 14, 28)
# Provisional chronological split (finalised in Phase 07). The last four days are
# anomalous (Phase 04 section 5.2) and marked for a secondary sensitivity analysis.
SPLITS = {"train": ("2020-01-01", "2022-12-31"), "validation": ("2023-01-01", "2023-12-31"),
          "test": ("2024-01-01", "2025-06-17")}
EVAL_EXCLUDE = ("2025-06-14", "2025-06-17")
log = logging.getLogger("features")

# feature -> (group, unit, description, available at forecast time)
FEATURES: dict[str, tuple[str, str, str, str]] = {
    **{f"lag_{k}": ("lag", "kWh/day", f"total consumption {k} day(s) before the target day", "yes") for k in LAGS},
    **{f"roll_{s}_{w}": ("rolling", "kWh/day", f"{s} of total consumption over the {w} days ending yesterday", "yes")
       for w in WINDOWS for s in ("mean", "std", "min", "max")},
    "roll_mean_91": ("rolling", "kWh/day", "mean over the 91 days ending yesterday (recent level)", "yes"),
    "lag_365": ("lag", "kWh/day", "total consumption 365 days before (optional; costs a year of history)", "yes"),
    "day_of_week": ("calendar", "0=Mon..6=Sun", "weekday of the target day", "yes"),
    "is_friday": ("calendar", "0/1", "target day is Friday (Iraq's weekend day)", "yes"),
    "month": ("calendar", "1-12", "month of the target day", "yes"),
    "doy_sin_1": ("calendar", "-1..1", "sin(2*pi*day_of_year/365.25): annual cycle", "yes"),
    "doy_cos_1": ("calendar", "-1..1", "cos(2*pi*day_of_year/365.25): annual cycle", "yes"),
    "doy_sin_2": ("calendar", "-1..1", "sin(4*pi*day_of_year/365.25): half-year cycle", "yes"),
    "doy_cos_2": ("calendar", "-1..1", "cos(4*pi*day_of_year/365.25): half-year cycle", "yes"),
    "wx_tmean_c": ("weather_same_day", "degC", "ERA5-Land mean temperature of the target day", "only with a weather forecast"),
    "wx_tmax_c": ("weather_same_day", "degC", "ERA5-Land max temperature of the target day", "only with a weather forecast"),
    "wx_tmin_c": ("weather_same_day", "degC", "ERA5-Land min temperature of the target day", "only with a weather forecast"),
    "wx_rh_mean_pct": ("weather_same_day", "%", "ERA5-Land mean relative humidity of the target day", "only with a weather forecast"),
    "wx_hdd18": ("weather_same_day", "degC-day", "heating degree-days: max(0, 18 - Tmean) of the target day", "only with a weather forecast"),
    "wx_cdd24": ("weather_same_day", "degC-day", "cooling degree-days: max(0, Tmean - 24) of the target day", "only with a weather forecast"),
    "wx_tmean_lag1": ("weather_past", "degC", "ERA5-Land mean temperature of the day before", "yes (observed)"),
    "wx_hdd18_lag1": ("weather_past", "degC-day", "heating degree-days of the day before", "yes (observed)"),
    "wx_tmean_roll7": ("weather_past", "degC", "mean temperature over the 7 days ending yesterday", "yes (observed)"),
}


def build_features(daily: pd.DataFrame) -> pd.DataFrame:
    """daily: data/processed/consumption_weather_daily.csv (one row per day)."""
    d = daily.sort_values("date").set_index("date")
    if (d.empty or not isinstance(d.index, pd.DatetimeIndex) or d.index.tz is not None
            or d.index.hasnans or not d.index.equals(pd.date_range(d.index.min().normalize(), d.index.max().normalize()))):
        raise ValueError("feature inputs require one row per consecutive local calendar date")
    y, t = d[TARGET], d.era5_tmean_c
    past = y.shift(1)  # yesterday and earlier only
    f = pd.DataFrame({TARGET: y}, index=d.index)
    for k in LAGS:
        f[f"lag_{k}"] = y.shift(k)
    for w in WINDOWS:
        r = past.rolling(w)
        f[f"roll_mean_{w}"], f[f"roll_std_{w}"], f[f"roll_min_{w}"], f[f"roll_max_{w}"] = r.mean(), r.std(), r.min(), r.max()
    f["roll_mean_91"] = past.rolling(91).mean()
    f["lag_365"] = y.shift(365)
    doy = d.index.day_of_year
    f["day_of_week"] = d.index.day_of_week.astype("int64")  # int64 = what the CSV reads back as
    f["is_friday"] = (f.day_of_week == 4).astype(int)
    f["month"] = d.index.month.astype("int64")
    for k in (1, 2):
        f[f"doy_sin_{k}"] = np.sin(2 * np.pi * k * doy / 365.25)
        f[f"doy_cos_{k}"] = np.cos(2 * np.pi * k * doy / 365.25)
    f["wx_tmean_c"], f["wx_tmax_c"], f["wx_tmin_c"] = t, d.era5_tmax_c, d.era5_tmin_c
    f["wx_rh_mean_pct"] = d.era5_rh_mean_pct
    f["wx_hdd18"], f["wx_cdd24"] = (18 - t).clip(lower=0), (t - 24).clip(lower=0)
    f["wx_tmean_lag1"], f["wx_hdd18_lag1"] = t.shift(1), (18 - t).clip(lower=0).shift(1)
    f["wx_tmean_roll7"] = t.shift(1).rolling(7).mean()
    f["split"] = "unassigned"
    for name, (a, b) in SPLITS.items():
        f.loc[a:b, "split"] = name
    f["eval_exclude"] = 0
    f.loc[EVAL_EXCLUDE[0]:EVAL_EXCLUDE[1], "eval_exclude"] = 1
    if list(f.columns[1:-2]) != list(FEATURES):
        raise ValueError("FEATURES metadata out of sync with build_features")
    return f.reset_index()


def run() -> pd.DataFrame:
    """consumption_weather_daily.csv -> features/engineered_dataset.csv."""
    feats = build_features(pd.read_csv(PROC / "consumption_weather_daily.csv", parse_dates=["date"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    feats.to_csv(OUT, index=False, date_format="%Y-%m-%d")
    log.info("wrote %s: %d rows x %d cols", OUT.relative_to(ROOT).as_posix(), *feats.shape)
    return feats


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    run()
