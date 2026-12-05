"""Phase 03 cleaning: flags behave as documented, and cleaning removes or changes nothing."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data_cleaning import add_household_flags  # noqa: E402

PROC = ROOT / "data" / "processed"


def test_flags_on_synthetic_home() -> None:
    days = pd.date_range("2024-01-01", periods=30)
    kwh = [10.0] * 30
    kwh[3:11] = [0.0] * 8           # 8-day zero run -> long-zero-run flag (no cause assigned)
    kwh[20] = 11.111                # off the 0.002 kWh grid
    kwh[14] = (kwh[7] + kwh[21]) / 2 + 0.5   # not a fill-rule match
    kwh[25] = 500.0                 # far above this home's IQR
    out = add_household_flags(pd.DataFrame({"date": days, "household_id": 1, "energy_kwh": kwh}))
    assert out.qa_zero_run_7plus.sum() == 8
    assert out.loc[20, "qa_off_0p002_grid"] and out.qa_off_0p002_grid.sum() == 1
    assert out.loc[25, "qa_iqr3_high"]
    assert out.energy_kwh.tolist() == kwh, "flagging must never change a value"


def test_fill_rule_detects_same_weekday_mean() -> None:
    days = pd.date_range("2024-01-01", periods=21)
    kwh = [float(10 + i % 7) for i in range(21)]
    kwh[0], kwh[14] = 9.0, 20.0     # neighbours differ, so the match is not trivial
    kwh[7] = (kwh[0] + kwh[14]) / 2  # exactly the author-fill rule
    out = add_household_flags(pd.DataFrame({"date": days, "household_id": 1, "energy_kwh": kwh}))
    assert out.loc[7, "qa_fill_rule_match"]


@pytest.mark.skipif(not (PROC / "electricity/clean_household_daily.csv").exists(), reason="run src/data_cleaning.py first")
def test_processed_households_keep_every_raw_value() -> None:
    raw = pd.read_csv(ROOT / "data/raw/electricity/erbil_household_daily.csv", encoding="utf-8-sig")
    clean = pd.read_csv(PROC / "electricity/clean_household_daily.csv")
    both = raw.merge(clean, on=["date", "household_id"], how="outer", validate="one_to_one", indicator=True)
    assert both._merge.eq("both").all(), "rows were added or removed"
    assert (both.energy_kwh_x - both.energy_kwh_y).abs().max() < 1e-9, "a reading was changed"


@pytest.mark.skipif(not (PROC / "consumption_weather_daily.csv").exists(), reason="run src/data_cleaning.py first")
def test_joined_daily_table() -> None:
    j = pd.read_csv(PROC / "consumption_weather_daily.csv", parse_dates=["date"])
    assert len(j) == 1995 and j.date.is_unique and j.date.diff().dropna().dt.days.eq(1).all()
    assert j.homes.eq(130).all()
    assert not j.filter(regex="^(total_kwh|era5_|nasa_)").isna().any().any()


@pytest.mark.parametrize("defect", ["date", "value"])
def test_daily_totals_rejects_misaligned_source_dates_or_small_disagreement(monkeypatch, defect):
    import data_cleaning as cleaning
    dates = pd.date_range("2023-01-01", periods=2)
    rows = pd.DataFrame({"date": dates, "energy_kwh": [3000., 3000.], "household_id": [1, 1],
                         "qa_zero": False, "qa_possibly_filled": False, "qa_iqr3_high": False})
    raw = pd.DataFrame({"date": dates, "sample_energy_kwh": [3000., 3000.]})
    if defect == "date":
        raw.loc[1, "date"] = dates[0]
    else:
        raw.loc[1, "sample_energy_kwh"] += 0.01
    monkeypatch.setattr(cleaning, "START", "2023-01-01")
    monkeypatch.setattr(cleaning, "END", "2023-01-02")
    monkeypatch.setattr(cleaning, "read_csv", lambda *args, **kwargs: raw)
    with pytest.raises(ValueError, match="date|total"):
        cleaning.daily_totals(rows)
