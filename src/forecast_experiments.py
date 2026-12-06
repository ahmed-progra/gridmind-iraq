"""Rebuild the PERSON 01 validation evidence with `python src/forecast_experiments.py`."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from catalog import load, station
from feature_engineering import SPLITS, TARGET, build_features
from forecasting_dataset import ROOT, evaluate, retained_features, weather_free_features
from reference_forecast import DEVELOPMENT_END, reference_model, require_development

FIRST = pd.Timestamp(SPLITS["train"][0])
LAST = DEVELOPMENT_END
OUT = ROOT / "reports/phase12"
CYCLE_LAGS = (6, 9, 12, 15, 18, 21)
ROLL_STATS = ("mean", "std", "min", "max")
# Recurring fixed dates in the National Holidays section of all four annual KRG calendars.
KRG_FIXED_DATES = {"01-01", "03-05", "03-11", "03-14", "03-21", "03-22", "03-23",
                   "04-09", "05-01", "07-14", "10-03", "12-25"}
BASELINES = {"baseline_lag1": "lag_1", "baseline_lag7": "lag_7", "baseline_mean7": "roll_mean_7",
             "baseline_historical_mean": "prior_mean"}


def development_data() -> pd.DataFrame:
    """Read precisely the ordered development rows; fail if the source grid changes."""
    expected = pd.date_range(FIRST, LAST)
    daily = load("consumption_weather_daily", ROOT, nrows=len(expected),
                 usecols=["date", TARGET, "era5_tmean_c", "era5_tmax_c", "era5_tmin_c", "era5_rh_mean_pct"])
    if not expected.equals(pd.DatetimeIndex(daily.date)):
        raise ValueError(f"Expected one ordered daily development row from {FIRST.date()} through {LAST.date()}")
    return daily


def airport_wind() -> pd.Series:
    """Equal-weight observed local hours; accept only days with at least 18 usable hours."""
    obs = station(["wind_speed", "wind_speed_Quality_Code"], FIRST.year, LAST.year, ROOT)
    local_hour = obs.local.dt.floor("h")
    wind, quality = (pd.to_numeric(obs[c], errors="coerce") for c in ("wind_speed", "wind_speed_Quality_Code"))
    speeds = wind.where(quality.eq(1) & wind.ge(0))
    hourly = speeds.groupby(local_hour).mean()
    days = hourly.groupby(hourly.index.normalize()).agg(["mean", "count"])
    return days["mean"].where(days["count"].ge(18)).loc[FIRST:LAST]


def experiment_frame(daily: pd.DataFrame, wind: pd.Series) -> pd.DataFrame:
    """Candidate features as of the close of day t-1, plus separately named oracle weather."""
    idx = pd.DatetimeIndex(daily.date)
    if idx.empty or idx.max() > LAST or not idx.equals(pd.date_range(idx.min(), idx.max())):
        raise ValueError(f"Expected ordered, continuous daily development data ending by {LAST.date()}")
    features = build_features(daily).set_index("date")
    y = features[TARGET]
    past = y.shift(1)
    features["prior_mean"] = past.expanding().mean()
    for lag in (*CYCLE_LAGS, 30):
        features[f"lag_{lag}"] = y.shift(lag)
    for stat in ROLL_STATS:
        features[f"roll_{stat}_30"] = past.rolling(30).agg(stat)
    features["temp_change_lag1"] = features.wx_tmean_c.diff().shift(1)
    # Reindex before shifting so that a missing station day cannot stretch the lag.
    prior_wind = wind.reindex(features.index).shift(1)
    features["wind_lag1_observed"] = prior_wind.notna()
    features["wind_lag1"] = prior_wind.fillna(prior_wind.expanding().median())
    features["krg_fixed_holiday"] = features.index.strftime("%m-%d").isin(KRG_FIXED_DATES).astype(int)
    return features.dropna(subset=["roll_mean_91"])


def feature_sets() -> dict[str, list[str]]:
    reference = weather_free_features()
    return {"reference_ridge": reference, "retained_weather_ridge": retained_features(),
            "cycle_ridge": reference + [f"lag_{lag}" for lag in CYCLE_LAGS],
            "lag30_ridge": reference + ["lag_30"],
            "rolling30_ridge": reference + [f"roll_{stat}_30" for stat in ROLL_STATS],
            "temp_change_ridge": reference + ["temp_change_lag1"],
            "wind_ridge": reference + ["wind_lag1"], "holiday_ridge": reference + ["krg_fixed_holiday"]}


def score_fold(frame: pd.DataFrame, year: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fixed-origin fit, daily updated inputs. Reject any fold outside the two development years."""
    if year not in (2022, 2023) or frame.index.max() > LAST:
        raise ValueError("Only the 2022 and 2023 development folds are permitted")
    require_development(frame.index.max())  # second line of defence, shared with the reference CLI
    train = frame.loc[frame.index.year < year]
    valid = frame.loc[frame.index.year == year]
    if not valid.index.equals(pd.date_range(f"{year}-01-01", f"{year}-12-31")) or train.empty:
        raise ValueError("An entire validation year and preceding training days are required")
    preds = pd.DataFrame({"actual_kwh": valid[TARGET]}, index=valid.index)
    specs = feature_sets()
    alphas = {}
    for name, column in BASELINES.items():
        preds[name] = valid[column]
    for name, columns in specs.items():
        model = reference_model()  # the published reference spec, so the two cannot drift apart
        model.fit(train[columns], train[TARGET])
        preds[name] = model.predict(valid[columns])
        alphas[name] = model[-1].alpha_
    rows = []
    for name in preds.columns[1:]:
        rows.append({"validation_year": year, "model": name, "fit_start": train.index.min().date(),
                     "fit_end": train.index.max().date(), "fit_days": len(train), "inputs": ",".join(specs[name])
                     if name in specs else BASELINES[name], "alpha": alphas.get(name, np.nan),
                     **evaluate(valid[TARGET], preds[name], preds.baseline_mean7)})
    return preds, pd.DataFrame(rows)


def paired_intervals(preds: pd.DataFrame, block_days: int = 14, draws: int = 10000,
                     seed: int = 42) -> pd.DataFrame:
    """Paired circular block bootstrap of mean absolute-error difference, positive = gain."""
    n = len(preds)
    rng = np.random.default_rng(seed)
    starts = rng.integers(n, size=(draws, int(np.ceil(n / block_days))))
    idx = ((starts[:, :, None] + np.arange(block_days)) % n).reshape(draws, -1)[:, :n]
    errors = preds.drop(columns="actual_kwh").sub(preds.actual_kwh, axis=0).abs()
    rows = []
    for name in feature_sets():
        comparator = "baseline_mean7" if name == "reference_ridge" else "reference_ridge"
        delta = (errors[comparator] - errors[name]).to_numpy()
        low, high = np.quantile(delta[idx].mean(axis=1), [0.025, 0.975])
        rows.append({"validation_year": preds.index[0].year, "candidate": name, "comparator": comparator,
                     "mae_gain_kwh": delta.mean(), "ci95_low_kwh": low, "ci95_high_kwh": high,
                     "block_days": block_days, "draws": draws, "seed": seed})
    return pd.DataFrame(rows)


def draw_validation(preds: pd.DataFrame, path: Path) -> None:
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.dates import DateFormatter, MonthLocator

    fig, ax = plt.subplots(figsize=(11, 4.8), layout="constrained")
    ax.plot(preds.index, preds.actual_kwh, color="#778794", lw=1, label="Actual metered use")
    ax.plot(preds.index, preds.baseline_mean7, color="#C46813", lw=1.4, ls="--", label="Previous 7-day mean")
    ax.plot(preds.index, preds.reference_ridge, color="#075985", lw=1.5, label="Weather-free ridge")
    ax.set(title="Next-day forecasts for 130 Erbil households | 2023 validation", ylabel="Daily energy (kWh)")
    ax.set_xlim(preds.index.min(), preds.index.max())
    ax.xaxis.set_major_locator(MonthLocator())
    ax.xaxis.set_major_formatter(DateFormatter("%b"))
    ax.grid(axis="y", alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.09), frameon=False)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def error_by_period(preds: pd.DataFrame) -> pd.DataFrame:
    """MAE of the reference and the seven-day mean per month and per weekday (development dates only)."""
    require_development(preds.index.max())
    err = preds[["reference_ridge", "baseline_mean7"]].sub(preds.actual_kwh, axis=0).abs()
    parts = []
    for kind, key in (("month", preds.index.strftime("%Y-%m")), ("weekday", preds.index.day_name())):
        g = err.groupby(key, sort=False)
        part = g.mean().rename(columns=lambda c: f"MAE_{c}_kWh").assign(n_days=g.size())
        parts.append(part.rename_axis("period").reset_index().assign(grouping=kind))
    table = pd.concat(parts, ignore_index=True)
    table["reference_gain_kWh"] = table.MAE_baseline_mean7_kWh - table.MAE_reference_ridge_kWh
    for kind, part in table.groupby("grouping"):  # the parts must add back up to the overall MAE
        for model in ("reference_ridge", "baseline_mean7"):
            weighted = (part[f"MAE_{model}_kWh"] * part.n_days).sum() / part.n_days.sum()
            if part.n_days.sum() != len(preds) or not np.isclose(weighted, err[model].mean()):
                raise ValueError(f"{kind} breakdown of {model} does not reproduce the overall MAE")
    return table[["grouping", "period", "n_days", "MAE_reference_ridge_kWh", "MAE_baseline_mean7_kWh",
                  "reference_gain_kWh"]]


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    frame = experiment_frame(development_data(), airport_wind())
    scores, comparisons = [], []
    for year in (2022, 2023):
        preds, metrics = score_fold(frame, year)
        scores.append(metrics)
        comparisons.append(paired_intervals(preds))
        path = "validation_predictions.csv" if year == 2023 else "comparison_predictions_2022.csv"
        preds.to_csv(OUT / path, index_label="date", float_format="%.10f")
        if year == 2023:
            draw_validation(preds, OUT / "validation_actual_vs_predicted.png")
            error_by_period(preds).to_csv(OUT / "validation_error_by_period.csv", index=False, float_format="%.2f")
    metrics = pd.concat(scores, ignore_index=True)
    metrics.to_csv(OUT / "validation_metrics.csv", index=False, float_format="%.8g")
    pd.concat(comparisons).to_csv(OUT / "paired_mae_intervals.csv", index=False, float_format="%.6f")
    print(metrics[["validation_year", "model", "n_days", "MAE_kWh", "skill_vs_reference_pct"]].to_string(index=False))


if __name__ == "__main__":
    run()
