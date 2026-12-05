"""The reference forecast uses no weather, so the target day's weather cannot change it; its documented output holds."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import forecasting_dataset as fd  # noqa: E402
import reference_forecast as rf  # noqa: E402

TARGET_DAY = "2023-12-16"
# Documented in DATA_HANDOFF.md section 1.6 and checked by PERSON 02 on the dashboard
EXPECTED = {"cutoff": "2023-12-15", "target": "2023-12-16", "forecast_kwh": 2816.7, "lower_kwh": None, "upper_kwh": None,
            "nominal_coverage": None, "baseline_kwh": 2483.0, "actual_kwh": 2741.9, "model": rf.MODEL,
            "evidence_ids": ["forecasting_ready"]}


def test_documented_forecast_is_reproduced() -> None:
    assert rf.forecast(TARGET_DAY) == EXPECTED
    assert len(fd.weather_free_features()) == 28
    assert not [f for f in fd.weather_free_features() if f.startswith("wx_")]


def test_target_day_weather_cannot_change_the_forecast() -> None:
    daily = pd.read_csv(ROOT / "data/processed/consumption_weather_daily.csv", parse_dates=["date"])
    weather = [c for c in daily if c.startswith(("era5_", "nasa_", "ghcnh_"))]
    changed = daily.copy()
    changed[weather] = changed[weather].astype(float)
    changed.loc[changed.date == TARGET_DAY, weather] += 25.0  # e.g. a 25 degC hotter target day
    before, after = fd.build(daily), fd.build(changed)
    day = lambda t: t[t.date == TARGET_DAY].iloc[0]
    assert day(after).wx_tmean_c == day(before).wx_tmean_c + 25  # the change reaches the 32-feature table ...
    assert rf.forecast(TARGET_DAY, before) == rf.forecast(TARGET_DAY, after) == EXPECTED  # ... but not this forecast


def test_final_period_is_refused_before_loading_any_data(monkeypatch) -> None:
    def unexpected_read(*args, **kwargs):
        pytest.fail("the sealed-date guard should run before data access")

    monkeypatch.setattr(pd, "read_csv", unexpected_read)
    with pytest.raises(ValueError, match="development dates"):
        rf.forecast("2024-01-01")


def test_command_line_refusal_is_a_clean_error() -> None:
    import subprocess
    run = subprocess.run([sys.executable, str(ROOT / "src/reference_forecast.py"), "--target", "2024-01-05"],
                         capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 2 and "development dates through 2023-12-31" in run.stderr
    assert "Traceback" not in run.stderr
