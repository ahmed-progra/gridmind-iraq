r"""GridMind Iraq - Phase 03 cleaning pipeline: data/raw -> data/processed.

Run from the workspace root:
    .venv\Scripts\python -I src\data_cleaning.py

Rules (evidence in reports/phase02/data_audit_summary.md):
- Raw files are only read. Outputs go to data/processed/.
- No household row is removed and no reading is changed; problems become
  qa_* flag columns.
- qa_* flags look at the whole series, including FUTURE days (the author-fill
  rule uses t+7, IQR uses all days). They are for quality control only and
  must never be used as model features.
- Weather is joined on local (Asia/Baghdad, UTC+3) calendar days; every join
  asserts its row count.
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
MAPPING = ROOT / "reports" / "phase02" / "eshed_to_erbil_mapping.csv"  # produced by the Phase 02 audit
SPELLING = {"window_type": {"sigle": "single"}}  # survey label typos; the raw file is left as published
START, END = "2020-01-01", "2025-06-17"
N_HOMES = 130
log = logging.getLogger("cleaning")


def read_csv(rel: str, **kw) -> pd.DataFrame:
    """All source CSVs start with a UTF-8 byte-order mark."""
    return pd.read_csv(RAW / rel, encoding="utf-8-sig", **kw)


def add_household_flags(hh: pd.DataFrame) -> pd.DataFrame:
    """Add qa_* flags to (date, household_id, energy_kwh) rows. Values are not changed."""
    hh = hh.sort_values(["household_id", "date"]).reset_index(drop=True)
    g = hh.groupby("household_id").energy_kwh
    zero = hh.energy_kwh.eq(0)
    run_id = (zero != zero.groupby(hh.household_id).shift()).cumsum()
    hh["qa_zero"] = zero
    hh["qa_zero_run_7plus"] = zero & run_id.map(run_id.value_counts()).ge(7)  # cause unknown: vacancy, disconnection or meter fault look alike
    prev_wk, next_wk = g.shift(7), g.shift(-7)
    flat = prev_wk.eq(next_wk) & prev_wk.eq(hh.energy_kwh)  # trivially matches the rule
    hh["qa_fill_rule_match"] = (hh.energy_kwh - (prev_wk + next_wk) / 2).abs().lt(0.0051) & ~flat
    steps = hh.energy_kwh / 0.002  # readings have 0.002 kWh resolution
    hh["qa_off_0p002_grid"] = (steps - steps.round()).abs().gt(1e-6)
    hh["qa_possibly_filled"] = hh.qa_fill_rule_match | hh.qa_off_0p002_grid
    q1, q3 = g.transform(lambda s: s.quantile(.25)), g.transform(lambda s: s.quantile(.75))
    hh["qa_iqr3_high"] = hh.energy_kwh > q3 + 3 * (q3 - q1)
    return hh.sort_values(["date", "household_id"]).reset_index(drop=True)


def clean_households() -> pd.DataFrame:
    hh = read_csv("electricity/erbil_household_daily.csv", parse_dates=["date"])
    n = len(hh)
    if hh.isna().any().any():
        raise ValueError("missing values appeared in the raw household file")
    if hh.duplicated(["date", "household_id"]).any():
        raise ValueError("duplicate (date, household) keys")
    hh = add_household_flags(hh.drop(columns="weather_variant"))  # embedded weather is unusable
    mapping = pd.read_csv(MAPPING).set_index("erbil_household").eshed_house
    hh["eshed_house"] = hh.household_id.map(mapping).astype("Int64")
    if len(hh) != n or not hh.groupby("date").size().eq(N_HOMES).all():
        raise ValueError("expected one reading from each household per date")
    return hh


def daily_totals(hh: pd.DataFrame) -> pd.DataFrame:
    """The WattWise target: total kWh of the 130 homes per day, with QA counts."""
    d = hh.groupby("date").agg(
        total_kwh=("energy_kwh", "sum"), homes=("household_id", "size"),
        qa_homes_zero=("qa_zero", "sum"), qa_homes_possibly_filled=("qa_possibly_filled", "sum"),
        qa_homes_iqr3_high=("qa_iqr3_high", "sum")).reset_index()
    d["total_kwh"] = d.total_kwh.round(6)  # strips float-summation noise only
    raw = read_csv("electricity/erbil_sample_daily.csv", parse_dates=["date"])
    days = pd.date_range(START, END)
    raw = raw.sort_values("date")
    if not days.equals(pd.DatetimeIndex(d.date)) or not days.equals(pd.DatetimeIndex(raw.date)):
        raise ValueError("household and sample totals must cover the same unique calendar dates")
    if not np.allclose(d.total_kwh, raw.sample_energy_kwh, atol=1e-6, rtol=0):
        raise ValueError("totals differ from the raw daily file by more than 0.000001 kWh")
    return d


def clean_weather() -> pd.DataFrame:
    """One row per local day: ERA5-Land (primary), NASA POWER (fallback), GHCNh airport (validation)."""
    days = pd.date_range(START, END, freq="D", name="date")
    om = json.loads((RAW / "weather/open_meteo_era5_land_erbil_daily_2020-01-01_2025-06-17.json")
                    .read_text(encoding="utf-8"))
    if om["timezone"] != "Asia/Baghdad":
        raise ValueError("ERA5-Land days must use Asia/Baghdad")
    era = (pd.DataFrame(om["daily"]).assign(date=lambda d: pd.to_datetime(d.time)).set_index("date")
           .rename(columns={"temperature_2m_max": "era5_tmax_c", "temperature_2m_min": "era5_tmin_c",
                            "temperature_2m_mean": "era5_tmean_c", "relative_humidity_2m_mean": "era5_rh_mean_pct",
                            "relative_humidity_2m_max": "era5_rh_max_pct", "relative_humidity_2m_min": "era5_rh_min_pct",
                            "dew_point_2m_mean": "era5_dewpoint_c"}).drop(columns="time"))
    nasa = (read_csv("weather/weather_Erbil.csv", parse_dates=["date"]).set_index("date")
            [["T2M", "RH2M", "ALLSKY_SFC_SW_DWN"]]
            .rename(columns={"T2M": "nasa_tmean_c", "RH2M": "nasa_rh_pct", "ALLSKY_SFC_SW_DWN": "nasa_solar_kwh_m2_day"}))
    gh = pd.concat(pd.read_csv(RAW / f"weather/ghcnh_IZI0000ORER_{y}.psv", sep="|", low_memory=False,
                               usecols=["DATE", "temperature", "relative_humidity"]) for y in range(2020, 2026))
    gh[["temperature", "relative_humidity"]] = gh[["temperature", "relative_humidity"]].apply(pd.to_numeric, errors="coerce")
    local_day = (pd.to_datetime(gh.DATE) + pd.Timedelta(hours=3)).dt.normalize()  # GHCNh is UTC
    obs = gh.groupby(local_day).agg(ghcnh_tmean_c=("temperature", "mean"), ghcnh_tmax_c=("temperature", "max"),
                                    ghcnh_tmin_c=("temperature", "min"), ghcnh_rh_mean_pct=("relative_humidity", "mean"),
                                    ghcnh_reports=("temperature", "count"))
    wx = pd.concat([era.reindex(days), nasa.reindex(days), obs.reindex(days)], axis=1)
    wx["ghcnh_reports"] = wx.ghcnh_reports.fillna(0).astype(int)
    wx["qa_ghcnh_full_day"] = wx.ghcnh_reports.ge(18)  # legacy report-count indicator, including repeated hours
    if not wx.index.equals(days) or wx.filter(regex="^(era5|nasa)_").isna().any().any():
        raise ValueError("missing day or reading in ERA5-Land or NASA POWER")
    return wx.reset_index()


def household_attributes() -> pd.DataFrame:
    """ESHED survey attributes attached to the 38 matching Erbil homes (no double counting)."""
    prof = read_csv("electricity/eshed_household_profiles.csv")
    m = pd.read_csv(MAPPING)[["erbil_household", "eshed_house", "agree_pct"]]
    out = m.merge(prof, left_on="eshed_house", right_on="house_id", validate="one_to_one").drop(columns="house_id")
    if len(out) != 38 or len(m) != 38:
        raise ValueError("expected 38 one-to-one matched ESHED survey records")
    return out.rename(columns={"erbil_household": "household_id"}).sort_values("household_id")


def run() -> dict:
    hh = clean_households()
    cons = daily_totals(hh)
    wx = clean_weather()
    joined = cons.merge(wx, on="date", how="left", validate="one_to_one")
    if not cons.date.equals(wx.date) or len(joined) != len(cons):
        raise ValueError("weather and consumption must cover the same local days")
    attrs = household_attributes()
    typos = int(attrs.window_type.isin(list(SPELLING["window_type"])).sum())  # found by the Phase 08 validator
    attrs = attrs.replace(SPELLING)
    outputs = {"electricity/clean_household_daily.csv": hh, "electricity/clean_consumption.csv": cons,
               "electricity/household_attributes.csv": attrs, "weather/clean_weather.csv": wx,
               "consumption_weather_daily.csv": joined}
    for rel, df in outputs.items():
        (PROC / rel).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(PROC / rel, index=False, date_format="%Y-%m-%d")
        log.info("wrote %-42s %8d rows x %2d cols", rel, len(df), df.shape[1])
    flags = [c for c in hh.columns if c.startswith("qa_")]
    summary = {
        "outputs": {rel: {"rows": len(df), "columns": list(df.columns)} for rel, df in outputs.items()},
        "household_flag_counts": {c: int(hh[c].sum()) for c in flags},
        "rows_removed": 0, "values_changed": 0,
        "label_corrections": {"window_type 'sigle' -> 'single' (spelling error in the raw ESHED survey)": typos},
        "join_rows_before_after": [len(cons), len(joined)],
        "ghcnh_full_days": int(wx.qa_ghcnh_full_day.sum()),
    }
    (PROC / "cleaning_log.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    print(json.dumps(run()["household_flag_counts"], indent=1))
    sys.exit(0)
