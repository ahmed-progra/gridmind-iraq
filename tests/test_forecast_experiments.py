"""Validation experiments use chronological development data and dated, auditable inputs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import forecast_experiments as exp
from forecasting_dataset import evaluate


@pytest.fixture(scope="module")
def development():
    return exp.development_data(), exp.airport_wind()


def test_new_inputs_exclude_today_and_future(development):
    daily, wind = development
    t = pd.Timestamp("2022-05-01")
    original = exp.experiment_frame(daily, wind)
    changed = daily.copy()
    changed.loc[changed.date >= t, [exp.TARGET, "era5_tmean_c"]] += 10000
    changed_wind = wind.copy()
    changed_wind.loc[t:] += 1000
    after = exp.experiment_frame(changed, changed_wind)
    cols = set().union(*exp.feature_sets().values(), exp.BASELINES.values())
    cols.difference_update(c for c in list(cols) if c.startswith("wx_"))
    pd.testing.assert_frame_equal(original.loc[:t, sorted(cols)], after.loc[:t, sorted(cols)])
    assert after.loc[t, "wx_tmean_c"] > original.loc[t, "wx_tmean_c"]  # same-day weather proxy moves


def test_candidate_formulas_and_calendar(development):
    daily, wind = development
    actuals = daily.set_index("date")[exp.TARGET]
    frame = exp.experiment_frame(daily, wind)
    t = pd.Timestamp("2022-03-22")
    row = frame.loc[t]
    history = actuals.loc[:t].iloc[:-1]
    assert row.prior_mean == pytest.approx(history.mean())
    for lag in (*exp.CYCLE_LAGS, 30):
        assert row[f"lag_{lag}"] == history.iloc[-lag]
    for stat in exp.ROLL_STATS:
        assert row[f"roll_{stat}_30"] == pytest.approx(history.tail(30).agg(stat))
    temp = daily.set_index("date").era5_tmean_c.loc[:t]
    assert row.temp_change_lag1 == pytest.approx(temp.iloc[-2] - temp.iloc[-3])
    assert row.krg_fixed_holiday == 1
    assert frame.loc["2022-03-24", "krg_fixed_holiday"] == 0
    assert frame.loc["2023", "krg_fixed_holiday"].sum() == 12


def test_wind_gap_uses_only_prior_valid_local_days(development):
    daily, wind = development
    t = pd.Timestamp("2022-06-15")
    wind = wind.copy()
    wind.loc[t - pd.Timedelta(days=1)] = np.nan
    frame = exp.experiment_frame(daily, wind)
    assert not frame.loc[t, "wind_lag1_observed"]
    assert frame.loc[t, "wind_lag1"] == pytest.approx(wind.loc[:t - pd.Timedelta(days=2)].median())


def test_holdout_and_calendar_gaps_are_rejected(development):
    daily, wind = development
    frame = exp.experiment_frame(daily, wind)
    with pytest.raises(ValueError, match="2022 and 2023"):
        exp.score_fold(frame, 2024)
    with pytest.raises(ValueError, match="entire validation year"):
        exp.score_fold(frame.drop(pd.Timestamp("2022-12-01")), 2022)
    shifted = daily.copy()
    shifted["date"] += pd.Timedelta(days=1)
    with pytest.raises(ValueError, match="ending by 2023"):
        exp.experiment_frame(shifted, wind)


@pytest.mark.parametrize(("year", "filename"), [(2022, "comparison_predictions_2022.csv"),
                                               (2023, "validation_predictions.csv")])
def test_saved_daily_series_reproduces_every_reported_metric(year, filename):
    table = pd.read_csv(exp.OUT / filename, parse_dates=["date"]).set_index("date")
    assert table.index.equals(pd.date_range(f"{year}-01-01", f"{year}-12-31"))
    assert not table.isna().any().any()
    metrics = pd.read_csv(exp.OUT / "validation_metrics.csv")
    subset = metrics[metrics.validation_year == year].set_index("model")
    assert set(table.columns) == {"actual_kwh", *exp.BASELINES, *exp.feature_sets()}
    for name in table.drop(columns="actual_kwh"):
        scores = evaluate(table.actual_kwh, table[name], table.baseline_mean7)
        assert scores == subset.loc[name, list(scores)].to_dict()
    intervals = pd.read_csv(exp.OUT / "paired_mae_intervals.csv")
    regenerated = exp.paired_intervals(table)
    pd.testing.assert_frame_equal(regenerated.reset_index(drop=True),
                                  intervals[intervals.validation_year == year].reset_index(drop=True),
                                  atol=1e-6)


def test_dictionary_preserves_forecast_selection_and_documents_all_features():
    from feature_engineering import FEATURES
    dictionary = pd.read_csv(ROOT / "reports/phase05/feature_dictionary.csv")
    assert dictionary.feature.tolist() == list(FEATURES)
    assert len(exp.feature_sets()["reference_ridge"]) == 28
    assert len(exp.feature_sets()["retained_weather_ridge"]) == 32
    assert dictionary[["calculation", "why_it_may_matter"]].notna().all().all()
