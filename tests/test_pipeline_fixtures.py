"""Disposable fixtures: a duplicate key, a missing date and a future observation are each
stopped (or ignored) where pipeline_documentation.md says they are. Nothing on disk changes."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import data_cleaning as dc  # noqa: E402
import data_validation as v  # noqa: E402
import reference_forecast as rf  # noqa: E402

RAW_HH = dc.read_csv("electricity/erbil_household_daily.csv", parse_dates=["date"])
FUTURE = pd.Timestamp("2025-06-18")


def fake_raw(monkeypatch, households: pd.DataFrame) -> None:
    real = dc.read_csv
    monkeypatch.setattr(dc, "read_csv", lambda rel, **kw: households.copy() if rel.endswith("household_daily.csv") else real(rel, **kw))


def future_day(frame: pd.DataFrame) -> pd.DataFrame:
    last = frame[frame.date == frame.date.max()].assign(date=FUTURE)
    return pd.concat([frame, last], ignore_index=True)


def test_duplicate_key_stops_cleaning_and_fails_validation(monkeypatch) -> None:
    fake_raw(monkeypatch, pd.concat([RAW_HH, RAW_HH.iloc[[10]]], ignore_index=True))
    with pytest.raises(ValueError, match="duplicate"):
        dc.clean_households()
    cons = v.load("clean_consumption")
    assert "duplicates" in {r["check"] for r in v.failures(v.validate("clean_consumption", pd.concat([cons, cons.iloc[[3]]])))}


def test_missing_date_stops_daily_totals_and_fails_validation(monkeypatch) -> None:
    fake_raw(monkeypatch, RAW_HH[RAW_HH.date != "2022-06-01"])
    hh = dc.clean_households()  # every remaining date still has 130 homes
    with pytest.raises(ValueError, match="same unique calendar dates"):
        dc.daily_totals(hh)
    cons = v.load("clean_consumption")
    assert "continuity" in {r["check"] for r in v.failures(v.validate("clean_consumption", cons[cons.date != "2022-06-01"]))}


def test_future_observation_is_rejected_and_never_reaches_a_forecast(monkeypatch) -> None:
    fake_raw(monkeypatch, future_day(RAW_HH))
    with pytest.raises(ValueError, match="same unique calendar dates"):
        dc.daily_totals(dc.clean_households())
    cons = v.load("clean_consumption")
    assert "continuity" in {r["check"] for r in v.failures(v.validate("clean_consumption", future_day(cons.assign(date=pd.to_datetime(cons.date)))))}
    # A row after the target day, however extreme, cannot change that day's forecast.
    table = pd.read_csv(rf.OUT / "forecasting_ready_dataset.csv", parse_dates=["date"])
    before = rf.forecast("2023-06-01", table)
    later = table.date > "2023-06-01"
    poisoned = table.assign(total_kwh=table.total_kwh.mask(later, 1e6))
    assert rf.forecast("2023-06-01", poisoned) == before
