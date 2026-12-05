"""Rebuild the PERSON 01 validation evidence with `python src/forecast_experiments.py`."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from feature_engineering import TARGET, build_features
from forecasting_dataset import ROOT, evaluate, retained_features, weather_free_features

FIRST = pd.Timestamp("2020-01-01")
LAST = pd.Timestamp("2023-12-31")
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
    daily = pd.read_csv(ROOT / "data/processed/consumption_weather_daily.csv", parse_dates=["date"],
                        nrows=len(expected), usecols=["date", TARGET, "era5_tmean_c", "era5_tmax_c",
                                                       "era5_tmin_c", "era5_rh_mean_pct"])
    if not expected.equals(pd.DatetimeIndex(daily.date)):
        raise ValueError("Expected one ordered daily development row from 2020-01-01 through 2023-12-31")
    return daily


def airport_wind() -> pd.Series:
    """Equal-weight observed local hours; accept only days with at least 18 usable hours."""
    cols = ["DATE", "wind_speed", "wind_speed_Quality_Code"]
    observations = pd.concat([pd.read_csv(ROOT / f"data/raw/weather/ghcnh_IZI0000ORER_{year}.psv",
                                          sep="|", usecols=cols) for year in range(FIRST.year, LAST.year + 1)])
    local_hour = (pd.to_datetime(observations.DATE) + pd.Timedelta(hours=3)).dt.floor("h")
    speeds = observations.wind_speed.where(observations.wind_speed_Quality_Code.eq(1)
                                           & observations.wind_speed.ge(0))
    hourly = speeds.groupby(local_hour).mean()
    days = hourly.groupby(hourly.index.normalize()).agg(["mean", "count"])
    return days["mean"].where(days["count"].ge(18)).loc[FIRST:LAST]


def experiment_frame(daily: pd.DataFrame, wind: pd.Series) -> pd.DataFrame:
    """Candidate features as of the close of day t-1, plus separately named oracle weather."""
    idx = pd.DatetimeIndex(daily.date)
    if idx.empty or idx.max() > LAST or not idx.equals(pd.date_range(idx.min(), idx.max())):
        raise ValueError("Expected ordered, continuous daily development data ending by 2023-12-31")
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
        # Match the published reference: scaler fitted on outer train only, then inner time-series CV.
        model = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30), cv=TimeSeriesSplit(5)))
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
    metrics = pd.concat(scores, ignore_index=True)
    metrics.to_csv(OUT / "validation_metrics.csv", index=False, float_format="%.8g")
    pd.concat(comparisons).to_csv(OUT / "paired_mae_intervals.csv", index=False, float_format="%.6f")
    print(metrics[["validation_year", "model", "n_days", "MAE_kWh", "skill_vs_reference_pct"]].to_string(index=False))


if __name__ == "__main__":
    run()
