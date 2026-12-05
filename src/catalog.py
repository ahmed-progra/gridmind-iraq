"""GridMind Iraq - where each dataset lives and how it is read, in one place.

Every module that reads or writes a delivered dataset, or reads the raw Erbil airport station files,
takes the location from here, so a moved file or a changed read convention is one edit (the JSON
contracts written beside a dataset follow its folder). Nothing is read at import time.
`root` (the repository folder) is an explicit argument so tests can point a module at a temporary copy.

    from catalog import load
    daily = load("consumption_weather_daily")          # date column parsed
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# name -> (path under the repository root, time column). Names match DATA_SCHEMA.md.
DATASETS = {
    "clean_household_daily": ("data/processed/electricity/clean_household_daily.csv", "date"),
    "clean_consumption": ("data/processed/electricity/clean_consumption.csv", "date"),
    "household_attributes": ("data/processed/electricity/household_attributes.csv", None),
    "clean_weather": ("data/processed/weather/clean_weather.csv", "date"),
    "consumption_weather_daily": ("data/processed/consumption_weather_daily.csv", "date"),
    "engineered_dataset": ("data/processed/features/engineered_dataset.csv", "date"),
    "forecasting_ready": ("data/processed/forecasting/forecasting_ready_dataset.csv", "date"),
    "synthetic_sensor_data": ("data/synthetic/sensors/synthetic_sensor_data.csv", "timestamp"),
    "ett_hourly": ("data/processed/equipment/ett_hourly.csv", "timestamp"),
}
STATION_FILE = "data/raw/weather/ghcnh_IZI0000ORER_{year}.psv"  # GHCNh hourly, ERBIL INTL, UTC
STATION_UTC_OFFSET = pd.Timedelta(hours=3)  # Asia/Baghdad, no daylight saving since 2008


def path(name: str, root: Path = ROOT) -> Path:
    """Location of a delivered dataset; KeyError for an unknown name."""
    return Path(root) / DATASETS[name][0]


def load(name: str, root: Path = ROOT, *, parse_time: bool = True, **read_csv) -> pd.DataFrame:
    """Read a delivered dataset (FileNotFoundError if it has not been built).

    parse_time=False keeps the time column as text, which the validator needs to check its format.
    Extra keyword arguments go to pandas.read_csv (usecols, nrows, ...).
    """
    time = DATASETS[name][1]
    df = pd.read_csv(path(name, root), encoding="utf-8-sig", **read_csv)
    if parse_time and time in df:
        df[time] = pd.to_datetime(df[time])
    return df


def station(columns: list[str], first_year: int, last_year: int, root: Path = ROOT) -> pd.DataFrame:
    """Raw airport observations for whole years, with `local` = the report time in Erbil local time.

    Values are returned exactly as published (callers choose numeric coercion, quality filtering and
    daily or hourly aggregation), so differing policies stay visible at the call site.
    """
    obs = pd.concat(pd.read_csv(Path(root) / STATION_FILE.format(year=y), sep="|", low_memory=False,
                                usecols=["DATE", *columns]) for y in range(first_year, last_year + 1))
    return obs.assign(local=pd.to_datetime(obs.DATE) + STATION_UTC_OFFSET)
