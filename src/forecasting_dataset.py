r"""GridMind Iraq - Phase 07 forecasting-ready dataset, split config, schema and shared metrics.

Task: at the end of day t-1, forecast total_kwh (kWh/day, 130 Erbil homes) for day t.

Run from the workspace root (no -I: it imports src/feature_engineering.py next to it):
    .venv\Scripts\python src\forecasting_dataset.py

Writes data/processed/forecasting/{forecasting_ready_dataset.csv, temporal_split_config.json,
forecasting_schema.json}. This command scores baselines only on 2023 validation.
An earlier audit evaluated historical models on the reserved dates.
"""
from __future__ import annotations

import json
import logging
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

from catalog import DATASETS as CATALOG, load, path
from feature_engineering import EVAL_EXCLUDE, FEATURES, SPLITS, TARGET, build_features

ROOT = Path(__file__).resolve().parents[1]
OUT = path("forecasting_ready", ROOT).parent  # the table and its JSON contracts
DICTIONARY = ROOT / "reports" / "phase05" / "feature_dictionary.csv"
COMPUTED_HOMES = 5  # >= 5 flagged homes ~ >5% of the day's total from flagged readings (r = 0.88, Phase 11 review)
BASELINES = {"baseline_lag1": "yesterday's total", "baseline_lag7": "same weekday last week",
             "baseline_mean7": "mean of the last 7 days (best simple rule on validation)"}
log = logging.getLogger("forecasting")


# ---- shared metrics: every team member scores forecasts with these ----
def _metric_pair(y, p):
    if isinstance(y, pd.Series) and isinstance(p, pd.Series) and not y.index.equals(p.index):
        raise ValueError("actuals and forecasts must have matching index order")
    actual, pred = np.asarray(y, dtype=float), np.asarray(p, dtype=float)
    if actual.ndim != 1 or actual.shape != pred.shape or not actual.size:
        raise ValueError("expected nonempty, equally sized vectors of positive actuals and predictions")
    if not np.isfinite(actual).all() or not np.isfinite(pred).all():
        raise ValueError("metrics require finite predictions and finite actuals (MAPE requires positive actuals)")
    return actual, pred


def mae(y, p) -> float:
    actual, pred = _metric_pair(y, p)
    return float(np.abs(actual - pred).mean())


def rmse(y, p) -> float:
    actual, pred = _metric_pair(y, p)
    return float(np.sqrt(np.mean((actual - pred) ** 2)))


def mape(y, p) -> float:
    """Mean absolute percentage error for finite, positive daily energy totals."""
    actual, pred = _metric_pair(y, p)
    if (actual <= 0).any():
        raise ValueError("MAPE requires positive actuals")
    return float(np.mean(np.abs(actual - pred) / actual) * 100)


def wape(y, p) -> float:
    actual, pred = _metric_pair(y, p)
    weight = np.abs(actual).sum()
    if weight == 0:
        raise ValueError("WAPE requires a positive total absolute energy")
    return float(np.abs(actual - pred).sum() / weight * 100)


def evaluate(y, p, reference=None) -> dict:
    """Score paired values on the same dates; a perfect comparator has undefined relative skill."""
    error = mae(y, p)
    out = {"MAE_kWh": error, "RMSE_kWh": rmse(y, p), "MAPE_pct": mape(y, p),
           "WAPE_pct": wape(y, p), "n_days": len(y)}
    if reference is not None:
        baseline_error = mae(y, reference)
        out["skill_vs_reference_pct"] = None if baseline_error == 0 else (1 - error / baseline_error) * 100
    return {k: round(v, 2) if isinstance(v, float) else v for k, v in out.items()}


def scoring_rows(df: pd.DataFrame, split: str, exclude_anomalous: bool = False) -> pd.DataFrame:
    """Rows to score for a split. Primary score: every day (test: all 534).
    exclude_anomalous=True drops the 4 anomalous final days (eval_exclude == 1), for the secondary score."""
    rows = df[df.split == split]
    return rows[rows.eval_exclude == 0] if exclude_anomalous else rows


def sensitivity_mask(df: pd.DataFrame, min_homes: int = COMPUTED_HOMES,
                     consumption: pd.DataFrame | None = None) -> pd.Series:
    """True where the target day or the day before has >= min_homes homes flagged qa_possibly_filled.

    The flag marks suspected fills (off the 0.002 kWh meter grid, or matching the publisher's fill
    rule); about 14% of flagged readings equal the mean of the day before and the day after, so the
    next target day's lag features may carry a little future information (Phase 11 review). Report
    test scores with and without these days; never use the mask as a feature.
    `consumption` (default: the delivered clean_consumption.csv) lets the validator pass the frame it checks.
    """
    c = load("clean_consumption", ROOT) if consumption is None else consumption
    qa = c.assign(date=pd.to_datetime(c.date)).set_index("date").qa_homes_possibly_filled
    risky = qa.ge(min_homes) | qa.shift(1, freq="D").reindex(qa.index).ge(min_homes)  # calendar day, not row
    return pd.to_datetime(df["date"]).map(risky).eq(True)


# ---- dataset ----
def retained_features() -> list[str]:
    return list(_retained())


@cache  # the Phase 05 decision file is configuration: read once per process
def _retained() -> tuple[str, ...]:
    d = pd.read_csv(DICTIONARY)
    return tuple(f for f in d.loc[d.retained, "feature"] if f in FEATURES)


def weather_free_features() -> list[str]:
    """The 28 retained inputs that need no weather at all (drops the 4 same-day weather features)."""
    return [f for f in retained_features() if not FEATURES[f][0].startswith("weather")]


def build(daily: pd.DataFrame | None = None) -> pd.DataFrame:
    """Forecasting-ready table from consumption_weather_daily.csv (or a given daily frame, e.g. in tests)."""
    if daily is None:
        daily = load("consumption_weather_daily", ROOT)
    f = build_features(daily)
    feats = retained_features()
    ready = f[["date", TARGET] + feats + ["split", "eval_exclude"]].copy()
    ready["baseline_lag1"], ready["baseline_lag7"], ready["baseline_mean7"] = f.lag_1, f.lag_7, f.roll_mean_7
    warm = ready[feats].isna().any(axis=1)
    first = ready.loc[~warm, "date"].min()
    assert not warm[ready.date >= first].any(), "gap in features after the warm-up period"
    return ready[ready.date >= first].reset_index(drop=True)


def split_config(ready: pd.DataFrame, risky: pd.Series | None = None) -> dict:
    sp = {}
    risky = sensitivity_mask(ready) if risky is None else risky
    for name in SPLITS:
        rows = ready[ready.split == name]
        sp[name] = {"first_day": str(rows.date.min().date()), "last_day": str(rows.date.max().date()), "days": len(rows),
                    "days_excluding_anomalous": int((rows.eval_exclude == 0).sum()), "target_mean_kwh": round(rows[TARGET].mean(), 1),
                    "sensitivity_days": int(risky[rows.index].sum())}
    return {
        "task": "forecast total_kwh of day t at the end of day t-1 (horizon 1 day)",
        "unit": "kWh/day", "geography": "130 households, Erbil, Kurdistan Region of Iraq",
        "method": "chronological split, no shuffling; consumption inputs end at t-1; fixed calendars are known in advance; same-day weather is retrospective",
        "splits": sp,
        "eval_exclude": {"days": list(EVAL_EXCLUDE), "days_format": "inclusive start and end dates", "reason": "108 of 130 homes averaged below 85% of their preceding 14-day level across the last four days; the median household ratio was 0.676. Cause unconfirmed (Phase 04 section 5.2).",
                         "use": "included in the primary score; dropped only in the secondary score (days_excluding_anomalous)"},
        "warm_up_dropped": {"before": sp["train"]["first_day"], "reason": "roll_mean_91 needs 91 days of history"},
        "recommended_protocol": {
            "model_selection": "fit on train, compare on validation only",
            "final_fit": "refit the chosen configuration on train + validation",
            "test": "score once on ALL test days (primary: 534 days, scoring_rows(df, 'test')); also report the score without the 4 anomalous days (scoring_rows(..., exclude_anomalous=True)) and an expanding-window evaluation that refits monthly with training labels through eight days before the first day of each month",
            "report": "every model alongside baseline_mean7, with skill_vs_reference_pct",
            "sensitivity": (f"also report test scores without the sensitivity_days, where forecasting_dataset.sensitivity_mask() is True: "
                            f"the target day or the day before has >= {COMPUTED_HOMES} homes flagged qa_possibly_filled (suspected fills); some "
                            "flagged readings equal the mean of their neighbours and may leak a little future information into lag features (Phase 11 review)"),
            "reference_model": "ridge on the 28 weather-free inputs (forecasting_dataset.weather_free_features()); src/reference_forecast.py",
        },
        "household_holdout": "not applicable: the target is the aggregate of all 130 homes, so only future-period evaluation is meaningful",
    }


def schema(ready: pd.DataFrame) -> dict:
    meta = {TARGET: {"role": "target", "unit": "kWh/day", "description": "total consumption of the 130 homes on the date"},
            "date": {"role": "key", "unit": "local calendar day", "description": "target day t"},
            "split": {"role": "split", "values": list(SPLITS)},
            "eval_exclude": {"role": "evaluation mask", "values": [0, 1],
                             "description": "1 = one of the 4 anomalous final days; scored in the primary evaluation, dropped in the secondary one"}}
    for f in ready.columns:
        if f in FEATURES:
            g, unit, desc, avail = FEATURES[f]
            meta[f] = {"role": "feature", "group": g, "unit": unit, "description": desc, "available_at_forecast": avail}
        elif f in BASELINES:
            meta[f] = {"role": "baseline forecast (not a feature to combine blindly)", "unit": "kWh/day", "description": BASELINES[f]}
    return {"path": CATALOG["forecasting_ready"][0], "rows": len(ready),
            "columns": [{"name": c, "dtype": str(ready[c].dtype), **meta[c]} for c in ready.columns]}


def run() -> pd.DataFrame:
    """Write the forecasting-ready table, split config and schema; log validation baselines."""
    ready = build()
    OUT.mkdir(parents=True, exist_ok=True)
    ready.to_csv(path("forecasting_ready", ROOT), index=False, date_format="%Y-%m-%d")
    (OUT / "temporal_split_config.json").write_text(json.dumps(split_config(ready), indent=1), encoding="utf-8")
    (OUT / "forecasting_schema.json").write_text(json.dumps(schema(ready), indent=1), encoding="utf-8")
    log.info("wrote %d rows x %d cols to %s", *ready.shape, OUT.relative_to(ROOT).as_posix())
    v = scoring_rows(ready, "validation")
    for b in BASELINES:
        log.info("validation %-15s %s", b, evaluate(v[TARGET], v[b], reference=v.baseline_mean7))
    return ready


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    run()
