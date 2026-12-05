"""The catalog is the one reader: local-day boundary for the airport station, time parsing for datasets."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import catalog  # noqa: E402


def test_station_report_at_21_utc_belongs_to_the_next_local_day(tmp_path) -> None:
    weather = tmp_path / "data/raw/weather"
    weather.mkdir(parents=True)
    for year, date in ((2020, "2020-12-31T20:00:00"), (2021, "2020-12-31T21:00:00")):
        (weather / f"ghcnh_IZI0000ORER_{year}.psv").write_text(f"DATE|temperature\n{date}|5.0\n", encoding="utf-8")
    obs = catalog.station(["temperature"], 2020, 2021, tmp_path)
    assert obs.local.dt.date.astype(str).tolist() == ["2020-12-31", "2021-01-01"]


def test_load_parses_the_time_column_only_when_asked(tmp_path) -> None:
    target = catalog.path("clean_consumption", tmp_path)
    target.parent.mkdir(parents=True)
    target.write_text("date,total_kwh\n2024-01-01,1.5\n", encoding="utf-8")
    assert pd.api.types.is_datetime64_any_dtype(catalog.load("clean_consumption", tmp_path).date)
    assert catalog.load("clean_consumption", tmp_path, parse_time=False).date.tolist() == ["2024-01-01"]
    with pytest.raises(FileNotFoundError):
        catalog.load("clean_weather", tmp_path)
