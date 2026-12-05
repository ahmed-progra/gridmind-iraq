r"""GridMind Iraq - Phase 08 data validation: one reusable rule set for every output dataset.

Run from the workspace root (no -I: it imports src/feature_engineering.py next to it):
    .venv\Scripts\python src\data_validation.py
Exit code 0 = every check passed, 1 = at least one failed (usable as a CI gate).
Writes reports/phase08/validation_results.csv (one row per check) and
reports/phase08/data_quality_report.json (summary and QA-flag counts per dataset).

Reuse on new data (e.g. PERSON 03's backend before scoring):
    from data_validation import validate, failures
    failures(validate("forecasting_ready", df))   # [] when the frame is valid

Rules are declared once, in tables:
  UNITS       column-name pattern -> physical/plausible range and unit (also proves the unit:
              a temperature in K or F, or a total in Wh, falls outside its range)
  CATEGORIES  allowed values of label columns
  DATASETS    path, expected columns, key, time axis, span, provenance (real / synthetic)
  RELATIONS   row-level consistency rules inside one dataset
  cross()     consistency between datasets and with their JSON contracts
"""
from __future__ import annotations

import json
import logging
import sys
from fnmatch import fnmatch
from pathlib import Path

import numpy as np
import pandas as pd

from feature_engineering import EVAL_EXCLUDE, FEATURES, SPLITS, TARGET
from forecasting_dataset import BASELINES, COMPUTED_HOMES, retained_features, schema as forecasting_schema, split_config
from generate_sensor_data import ANOMALIES, LIMITS, P as SENSOR_PARAMS, VERSION as SENSOR_VERSION, threshold_status

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "phase08" / "validation_results.csv"
QUALITY = REPORT.with_name("data_quality_report.json")
STUDY_AREA = (36.19, 44.01)  # Erbil, the point used for every weather request
MAX_KM = 25
log = logging.getLogger("validation")

# pattern ("|" = or), low, high, unit. First match wins, so specific patterns come first.
UNITS = [
    ("energy_kwh", 0, 500, "kWh/day, one home (500 = 20 kW all day)"),
    ("*_kwh_m2_day", 0, 12, "kWh/m2/day (top-of-atmosphere maximum ~12)"),
    ("total_kwh|lag_*|roll_mean_*|roll_min_*|roll_max_*|baseline_*", 1, 26000,
     "kWh/day, 130 homes (>0 keeps MAPE defined; 130 x 200 kWh)"),
    ("roll_std_*", 0, 26000, "kWh/day"),
    ("hotspot_temp_c", -30, 250, "degC winding hot spot (synthetic overheat events reach ~180)"),
    ("oil_temp_c", -30, 150, "degC top oil"),
    ("*dewpoint_c", -40, 40, "degC"),
    ("*_c|wx_tmean_*", -30, 60, "degC air (Iraq record 53.9)"),
    ("wx_hdd18*|wx_cdd24*", 0, 50, "degree-days"),
    ("*_pct", 0, 100, "%"),
    ("doy_*", -1, 1, "sin/cos of day of year"),
    ("day_of_week", 0, 6, "Mon=0"), ("month", 1, 12, "month"),
    ("homes", 130, 130, "homes reporting"), ("qa_homes_*", 0, 130, "homes"),
    ("household_id", 1, 149, "Erbil home id"), ("eshed_house", 1, 38, "ESHED home id"),
    ("ghcnh_reports", 0, 100, "station reports/day"),
    ("occupancy|rooms|windows", 1, 30, "count"), ("floors", 1, 5, "count"),
    ("load_kw", 0, 1000, "kW"), ("loading_pu", 0, 3, "per unit of rating"), ("current_a", 0, 2000, "A"),
    ("voltage_v", 150, 300, "V (230 V nominal)"), ("frequency_hz", 45, 55, "Hz (50 Hz nominal)"),
    ("load_*", -50, 150, "ETT source units, can be negative in the source"),
    ("qa_*|is_*|eval_exclude|anomaly_label|*_response", 0, 1, "0/1 flag"),
]
CATEGORIES = {  # full-match regex
    "split": "train|validation|test", "window_type": "single|double",
    "status": "normal|warning|alarm", "severity": "none|low|medium|high",
    "anomaly_type": "none|temp_gradual|temp_spike|voltage_abnormal|current_abnormal|load_change|frequency_deviation|multi",
    "asset_id": r"TX-SYN-\d{2,}|ETT-[12]",
}
TIME = {"date", "timestamp"}
FREE_TEXT = {"anomaly_description", "source"}

P, S = "data/processed/", "data/synthetic/"
DAYS = ("2020-01-01", "2025-06-17")
HH = "date household_id energy_kwh qa_zero qa_zero_run_7plus qa_fill_rule_match qa_off_0p002_grid qa_possibly_filled qa_iqr3_high eshed_house"
CONS = "date total_kwh homes qa_homes_zero qa_homes_possibly_filled qa_homes_iqr3_high"
WX = ("era5_tmax_c era5_tmin_c era5_tmean_c era5_rh_mean_pct era5_rh_max_pct era5_rh_min_pct era5_dewpoint_c "
      "nasa_tmean_c nasa_rh_pct nasa_solar_kwh_m2_day ghcnh_tmean_c ghcnh_tmax_c ghcnh_tmin_c ghcnh_rh_mean_pct "
      "ghcnh_reports qa_ghcnh_full_day")
ATTR = ("household_id eshed_house agree_pct occupancy floors rooms windows window_type washing_machine_response "
        "ac_response fan_response microwave_response tv_response")
SENSOR_SCHEMA = json.loads((ROOT / "reports/phase06/sensor_schema.json").read_text(encoding="utf-8"))


def _schema_cols(table: str) -> list[str]:
    return [n for c in SENSOR_SCHEMA[table]["columns"] for n in c["name"].split(" / ")]


DATASETS = {
    "clean_household_daily": dict(path=P + "electricity/clean_household_daily.csv", columns=HH.split(), key=["date", "household_id"],
                                  time="date", freq="D", span=DAYS, group="household_id", groups=130, nullable="eshed_house"),
    "clean_consumption": dict(path=P + "electricity/clean_consumption.csv", columns=CONS.split(), key=["date"], time="date", freq="D", span=DAYS),
    "household_attributes": dict(path=P + "electricity/household_attributes.csv", columns=ATTR.split(), key=["household_id"], rows=38),
    "clean_weather": dict(path=P + "weather/clean_weather.csv", columns=["date", *WX.split()], key=["date"], time="date", freq="D",
                          span=DAYS, nullable="ghcnh_t*|ghcnh_rh*"),
    "consumption_weather_daily": dict(path=P + "consumption_weather_daily.csv", columns=CONS.split() + WX.split(), key=["date"],
                                      time="date", freq="D", span=DAYS, nullable="ghcnh_t*|ghcnh_rh*"),
    "engineered_dataset": dict(path=P + "features/engineered_dataset.csv", columns=["date", TARGET, *FEATURES, "split", "eval_exclude"],
                               key=["date"], time="date", freq="D", span=DAYS, warmup="lag_*|roll_*|wx_*_lag1|wx_tmean_roll7", model_input=True),
    "forecasting_ready": dict(path=P + "forecasting/forecasting_ready_dataset.csv",
                              columns=["date", TARGET, *retained_features(), "split", "eval_exclude", *BASELINES], key=["date"], time="date",
                              freq="D", span=("2020-04-01", DAYS[1]), model_input=True),
    "synthetic_sensor_data": dict(path=S + "sensors/synthetic_sensor_data.csv", columns=_schema_cols("synthetic_sensor_data"), synthetic=True,
                                  key=["timestamp", "asset_id"], time="timestamp", freq="h", span=("2024-01-01 00:00", "2024-12-31 23:00"),
                                  group="asset_id", groups=10),
    "ett_hourly": dict(path=P + "equipment/ett_hourly.csv", columns=_schema_cols("real_ett_hourly"), key=["timestamp", "asset_id"],
                       time="timestamp", freq="h", span=("2016-07-01 00:00", "2018-06-26 19:00"), group="asset_id", groups=2,
                       optional="CC BY-ND: kept local only, regenerate with src/generate_sensor_data.py"),
}

_ORDER = {s: i for i, s in enumerate(SPLITS)}
_SPLIT_RULES = [
    ("splits follow each other in time", lambda d: d.split.map(_ORDER).diff().lt(0)),
    ("split matches target date", lambda d: ~pd.concat(
        [d.split.eq(name) & d.date.between(*bounds) for name, bounds in SPLITS.items()], axis=1).any(axis=1)),
    ("eval_exclude = 1 exactly on the anomalous final days", lambda d: (d.eval_exclude == 1) != d.date.between(*EVAL_EXCLUDE)),
    ("lag_1 is the previous day's total (no look-ahead)", lambda d: (d.lag_1 - d[TARGET].shift()).abs().gt(1e-6)),
]
_WX_RULES = [
    ("ERA5 tmin <= tmean <= tmax", lambda d: (d.era5_tmin_c > d.era5_tmean_c) | (d.era5_tmean_c > d.era5_tmax_c)),
    ("ERA5 rh min <= mean <= max", lambda d: (d.era5_rh_min_pct > d.era5_rh_mean_pct) | (d.era5_rh_mean_pct > d.era5_rh_max_pct)),
    ("GHCNh tmin <= tmean <= tmax", lambda d: (d.ghcnh_tmin_c > d.ghcnh_tmean_c) | (d.ghcnh_tmean_c > d.ghcnh_tmax_c)),
    ("dew point <= tmax", lambda d: d.era5_dewpoint_c > d.era5_tmax_c),
    ("GHCNh measurements present exactly on days with reports",
     lambda d: d[["ghcnh_tmean_c", "ghcnh_tmin_c", "ghcnh_tmax_c", "ghcnh_rh_mean_pct"]].isna().ne(d.ghcnh_reports.eq(0), axis=0).any(axis=1)),
    ("GHCNh full day flag agrees with report count", lambda d: d.qa_ghcnh_full_day.ne(d.ghcnh_reports.ge(18))),
]
RELATIONS = {
    "clean_household_daily": [
        ("ESHED ids sit on exactly 38 homes", lambda d: d.dropna(subset=["eshed_house"]).household_id.nunique() != 38),
        ("qa_zero = (energy_kwh == 0)", lambda d: d.qa_zero.astype(bool) != d.energy_kwh.eq(0)),
        ("qa_zero_run_7plus implies qa_zero", lambda d: d.qa_zero_run_7plus.astype(bool) & ~d.qa_zero.astype(bool)),
        ("qa_possibly_filled = qa_fill_rule_match OR qa_off_0p002_grid",
         lambda d: d.qa_possibly_filled.astype(bool) != (d.qa_fill_rule_match.astype(bool) | d.qa_off_0p002_grid.astype(bool))),
    ],
    "clean_weather": _WX_RULES, "consumption_weather_daily": _WX_RULES,
    "engineered_dataset": _SPLIT_RULES,
    "forecasting_ready": _SPLIT_RULES + [
        ("baseline_mean7 = roll_mean_7", lambda d: (d.baseline_mean7 - d.roll_mean_7).abs().gt(1e-6)),
        ("baseline_lag1 = lag_1", lambda d: (d.baseline_lag1 - d.lag_1).abs().gt(1e-6)),
        ("baseline_lag7 = lag_7", lambda d: (d.baseline_lag7 - d.lag_7).abs().gt(1e-6)),
    ],
    "synthetic_sensor_data": [
        ("hot spot >= top oil", lambda d: d.hotspot_temp_c < d.oil_temp_c),
        ("anomaly_label = 1 <=> anomaly_type != none", lambda d: d.anomaly_label.eq(1) != d.anomaly_type.ne("none")),
        ("anomaly_label = 1 <=> severity != none", lambda d: d.anomaly_label.eq(1) != d.severity.ne("none")),
        ("status follows published thresholds", lambda d: d.status.ne(threshold_status(d))),
        ("loading_pu = load_kw / rated kW",
         lambda d: d.loading_pu.sub(d.load_kw / (SENSOR_PARAMS["rated_kva"] * SENSOR_PARAMS["power_factor"])).abs().gt(0.00073)),
        ("current agrees with load outside injected current offsets",
         lambda d: d.anomaly_type.ne("current_abnormal") & d.current_a.sub(
             d.load_kw * 1000 / (np.sqrt(3) * SENSOR_PARAMS["lv_line_voltage"] * SENSOR_PARAMS["power_factor"])).abs().gt(0.131)),
        ("asset ids are synthetic", lambda d: ~d.asset_id.astype(str).str.fullmatch(r"TX-SYN-\d{2,}")),
        ("anomaly_description matches anomaly_type",
         lambda d: d.anomaly_description.ne(d.anomaly_type.map({k: v[2] for k, v in ANOMALIES.items()} | {"none": "normal operation"}))),
        ("every asset shares one ambient series", lambda d: d.groupby("timestamp").ambient_temp_c.transform("nunique").gt(1)),
    ],
    "ett_hourly": [("asset ids are real ETT ids", lambda d: ~d.asset_id.isin(["ETT-1", "ETT-2"]))],
}


def _match(col: str, patterns: str) -> bool:
    return any(fnmatch(col, p) for p in patterns.split("|")) if patterns else False


def unit_rule(col: str):
    return next(((lo, hi, unit) for pat, lo, hi, unit in UNITS if _match(col, pat)), None)


def load(name: str) -> pd.DataFrame | None:
    path = ROOT / DATASETS[name]["path"]
    return pd.read_csv(path, encoding="utf-8-sig") if path.exists() else None


def validate(name: str, df: pd.DataFrame | None = None) -> list[dict]:
    """Run every rule for one dataset; returns one dict per check (passed True/False, or None = skipped)."""
    return _validate_frame(name, load(name) if df is None else df)


def _validate_frame(name: str, df: pd.DataFrame | None) -> list[dict]:
    spec, out = DATASETS[name], []

    def check(kind, col, bad, detail=""):
        n = int(np.sum(bad))
        out.append({"dataset": name, "check": kind, "column": col, "passed": n == 0, "n_bad": n, "detail": detail})

    if df is None:
        optional = "optional" in spec
        return [{"dataset": name, "check": "file", "column": "", "passed": None if optional else False,
                 "n_bad": 0 if optional else 1, "detail": spec.get("optional", f"missing required file {spec['path']}")}]
    cols = spec["columns"]
    check("columns", "required", [c not in df for c in cols], " ".join(c for c in cols if c not in df))
    check("columns", "unexpected", [c not in cols for c in df], " ".join(c for c in df if c not in cols))
    if spec.get("model_input"):
        check("leakage", "qa_*", [c.startswith("qa_") for c in df], "QA flags must never be model features")

    if not df.columns.is_unique:
        check("columns", "duplicate column names", df.columns.duplicated())
        return out
    for c in df:
        x = df[c]
        if c in TIME:
            parsed = _local_time(x)
            check("dtype", c, parsed.isna() & x.notna(), "local calendar day" if c == "date" else "local hour")
        elif c in CATEGORIES:
            check("category", c, x.notna() & ~x.astype(str).str.fullmatch(CATEGORIES[c]), CATEGORIES[c])
        elif c in FREE_TEXT:
            check("dtype", c, not pd.api.types.is_string_dtype(x), "text")
        elif (r := unit_rule(c)) is None:
            check("rule", c, True, "no validation rule declared for this column")
        elif not pd.api.types.is_numeric_dtype(x):
            check("dtype", c, True, f"numeric expected, got {x.dtype}")
        else:
            check("range", c, (x < r[0]) | (x > r[1]), f"{r[0]}..{r[1]} {r[2]}")
            if _match(c, "qa_*|is_*|*_response|eval_exclude|anomaly_label|household_id|eshed_house|homes|occupancy|floors|rooms|windows|ghcnh_reports|day_of_week|month"):
                check("integer", c, x.notna() & x.mod(1).ne(0), "whole count, code, or binary flag")
        if _match(c, spec.get("warmup")):
            warmup = int(c.rsplit("_", 1)[-1]) if c.startswith(("lag_", "roll_")) else (7 if c == "wx_tmean_roll7" else 1)
            check("missing", c, x.isna().ne(np.arange(len(x)) < warmup), f"exactly {warmup} leading warm-up rows missing")
        elif not _match(c, spec.get("nullable")):
            check("missing", c, x.isna())

    key = spec["key"]
    if all(k in df for k in key):
        check("duplicates", "+".join(key), df.duplicated(key), "key must be unique")
    if "rows" in spec:
        check("rows", "", len(df) != spec["rows"], f"expected {spec['rows']}, got {len(df)}")
    if (t := spec.get("time")) in df:
        step, (first, last) = pd.Timedelta(1, spec["freq"]), map(pd.Timestamp, spec["span"])
        tt = _local_time(df[t])
        groups = [g for _, g in tt.groupby(df[spec["group"]])] if spec.get("group") in df else [tt]
        check("continuity", t, sum(int(g.diff().dropna().ne(step).sum()) for g in groups), f"one row per {spec['freq']}, in order")
        check("continuity", "span", sum(g.min() != first or g.max() != last for g in groups), f"{first} -> {last}")
        if "groups" in spec:
            check("continuity", spec["group"], len(groups) != spec["groups"], f"expected {spec['groups']} series, got {len(groups)}")

    syn = spec.get("synthetic", False)  # provenance: synthetic rows are labelled and live under data/synthetic only
    flag = df["is_synthetic"] if "is_synthetic" in df else pd.Series([0] * len(df))
    check("provenance", "is_synthetic", flag.ne(int(syn)) if (not syn or "is_synthetic" in df) else True,
          "all 1 (synthetic)" if syn else "absent or all 0 (real data)")
    check("provenance", "path", spec["path"].startswith(S) != syn, "synthetic data under data/synthetic/, real data elsewhere")

    tmp = df.assign(date=_local_time(df.date)) if "date" in df else df
    for desc, rule in RELATIONS.get(name, []):
        try:
            check("relation", desc, rule(tmp))
        except (KeyError, AttributeError, TypeError, ValueError) as e:
            check("relation", desc, True, f"cannot evaluate: {e!r}")
    return out


def _local_time(x: pd.Series) -> pd.Series:
    """Reject ambiguous dates, numeric epochs, time zones and off-grid values."""
    pattern = r"\d{4}-\d{2}-\d{2}"
    if x.name == "timestamp":
        pattern += r"[ T]\d{2}:00(?::00)?"
    if pd.api.types.is_datetime64_any_dtype(x):
        if x.dt.tz is not None:
            return pd.Series(pd.NaT, index=x.index, dtype="datetime64[ns]")
        return x.where(x.eq(x.dt.floor("D" if x.name == "date" else "h")))
    text = x.astype("string")
    return pd.to_datetime(text.where(text.str.fullmatch(pattern)), format="ISO8601", errors="coerce")


def _dated(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.assign(date=_local_time(frame.date)).set_index("date")


def _source_features(daily: pd.DataFrame) -> pd.DataFrame:
    """Independent calendar-date reconstruction from cleaned loads and weather."""
    daily = _dated(daily)
    dates, load, temperature = daily.index, daily[TARGET], daily.era5_tmean_c
    expected = {TARGET: load}
    for name in FEATURES:
        if name.startswith("lag_"):
            days = int(name.split("_")[1])
            expected[name] = load.shift(freq=pd.Timedelta(days=days)).reindex(dates)
        elif name.startswith("roll_"):
            _, statistic, days = name.split("_")
            # Exclude the target date, with exactly the required number of earlier calendar days.
            expected[name] = load.rolling(f"{days}D", closed="left", min_periods=int(days)).agg(statistic)
    expected.update(day_of_week=dates.day_of_week, is_friday=dates.day_of_week == 4, month=dates.month)
    angle = 2 * np.pi * dates.day_of_year / 365.25
    for k in (1, 2):
        expected[f"doy_sin_{k}"] = np.sin(k * angle)
        expected[f"doy_cos_{k}"] = np.cos(k * angle)
    heating = (18 - temperature).clip(lower=0)
    expected.update(wx_tmean_c=temperature, wx_tmax_c=daily.era5_tmax_c, wx_tmin_c=daily.era5_tmin_c,
                    wx_rh_mean_pct=daily.era5_rh_mean_pct, wx_hdd18=heating, wx_cdd24=(temperature - 24).clip(lower=0),
                    wx_tmean_lag1=temperature.shift(freq="D").reindex(dates), wx_hdd18_lag1=heating.shift(freq="D").reindex(dates),
                    wx_tmean_roll7=temperature.rolling("7D", closed="left", min_periods=7).mean())
    return pd.DataFrame(expected, index=dates)


def cross(data: dict[str, pd.DataFrame], invalid: set[str] | None = None) -> list[dict]:
    """Consistency between datasets and with the JSON contracts written next to them."""
    out = []

    def check(desc, bad, detail=""):
        n = int(np.sum(bad))
        out.append({"dataset": "cross", "check": "cross", "column": desc, "passed": n == 0, "n_bad": n, "detail": detail})

    invalid = invalid or set()

    def ready(*names):
        missing = [n for n in names if n in invalid or data.get(n) is None]
        if missing:
            out.append({"dataset": "cross", "check": "cross", "column": " + ".join(names), "passed": None,
                        "n_bad": 0, "detail": f"requires valid inputs: {', '.join(missing)}"})
        return not missing

    if ready("clean_household_daily", "clean_consumption"):
        hh, cons = data["clean_household_daily"], data["clean_consumption"].set_index("date")
        tot = hh.groupby("date").energy_kwh.sum()
        check("household sum = clean_consumption.total_kwh", not tot.index.equals(cons.index)
              or (tot - cons.total_kwh).abs().gt(0.01).any())
        counts = hh.groupby("date")[["qa_zero", "qa_possibly_filled", "qa_iqr3_high"]].sum()
        mine = cons[["qa_homes_zero", "qa_homes_possibly_filled", "qa_homes_iqr3_high"]].reindex(counts.index)
        check("daily qa_homes_* = household flag sums", (counts.to_numpy() != mine.to_numpy()).any(axis=1))
    if ready("clean_consumption", "clean_weather", "consumption_weather_daily"):
        cons = _dated(data["clean_consumption"])
        cw = _dated(data["consumption_weather_daily"])
        joined = cons.join(_dated(data["clean_weather"]))
        check("consumption_weather_daily = clean_consumption + clean_weather", not cw.equals(joined))
    if ready("engineered_dataset", "consumption_weather_daily"):
        actual = _dated(data["engineered_dataset"])
        expected = _source_features(data["consumption_weather_daily"]).reindex(actual.index)
        columns = [TARGET, *FEATURES]
        different = [c for c in columns if c not in expected or not np.allclose(actual[c], expected[c], rtol=0,
                                                                                 atol=1e-6, equal_nan=True)]
        check("target and all engineered features match dated source windows", len(different), ", ".join(different))
    if ready("engineered_dataset", "forecasting_ready"):
        eng, fc = _dated(data["engineered_dataset"]), _dated(data["forecasting_ready"])
        shared = [c for c in fc if c in eng]
        check("forecasting_ready rows = engineered_dataset rows", (fc[shared] != eng.reindex(fc.index)[shared]).any(axis=1), f"{len(shared)} shared columns")
    if ready("forecasting_ready"):
        f = data["forecasting_ready"].assign(date=_local_time(data["forecasting_ready"].date))
        try:
            schema = json.loads((ROOT / P / "forecasting/forecasting_schema.json").read_text(encoding="utf-8"))
            expected = forecasting_schema(f)
            check("complete forecasting schema matches the producer and CSV",
                  schema != expected or f.columns.tolist() != DATASETS["forecasting_ready"]["columns"],
                  "includes ordered fields, types, roles, units, availability and allowed values")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            check("forecasting_schema.json", True, str(e))
        try:
            cfg = json.loads((ROOT / P / "forecasting/temporal_split_config.json").read_text(encoding="utf-8"))
            if ready("clean_consumption"):
                flagged = _dated(data["clean_consumption"]).qa_homes_possibly_filled.ge(COMPUTED_HOMES)
                risky = f.date.isin(flagged.index[flagged]) | (f.date - pd.Timedelta(days=1)).isin(flagged.index[flagged])
                check("complete temporal split protocol matches dates, targets and daily QA",
                      cfg != split_config(f, risky=risky), "includes exclusions and sensitivity counts for every split")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            check("temporal_split_config.json", True, str(e))
    if ready("synthetic_sensor_data"):
        sensors = data["synthetic_sensor_data"]
        try:
            meta = json.loads((ROOT / S / "sensors/generation_metadata.json").read_text(encoding="utf-8"))
            assets = set(sensors.asset_id)
            dates = _local_time(sensors.timestamp)
            event_starts = sensors.anomaly_label.eq(1) & (sensors.asset_id.ne(sensors.asset_id.shift()) |
                                                           sensors.anomaly_type.ne(sensors.anomaly_type.shift()))
            status_by_label = {str(k): counts for k, counts in pd.crosstab(sensors.anomaly_label, sensors.status).to_dict("index").items()}
            check("sensor metadata totals and assets match the CSV", [
                meta["rows"] != len(sensors), meta["assets"] != len(assets),
                meta["anomalous_rows"] != sensors.anomaly_label.sum(),
                meta["rows_by_anomaly_type"] != sensors.anomaly_type.value_counts().to_dict(),
                meta["status_counts"] != sensors.status.value_counts().to_dict(), meta["status_by_label"] != status_by_label,
                meta["events_by_type"] != sensors.loc[event_starts, "anomaly_type"].value_counts().to_dict(),
                meta["anomalous_share_pct"] != round(100 * sensors.anomaly_label.mean(), 2),
                [meta["start"], meta["end"]] != [dates.min().date().isoformat(), dates.max().date().isoformat()],
                meta["version"] != SENSOR_VERSION, meta["status_limits"] != LIMITS, set(meta["asset_metadata"]) != assets,
                any(r["rated_kva"] != SENSOR_PARAMS["rated_kva"] or r["assumed_power_factor"] != SENSOR_PARAMS["power_factor"]
                    or r["is_synthetic"] != 1 or not SENSOR_PARAMS["mean_loading_pu"][0] <= r["sampled_mean_loading_pu"] <= SENSOR_PARAMS["mean_loading_pu"][1]
                    for r in meta["asset_metadata"].values())])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            check("generation_metadata.json", True, str(e))
        try:
            contract = json.loads((ROOT / "reports/phase06/sensor_schema.json").read_text(encoding="utf-8"))
            protocol = contract["synthetic_sensor_data"]["evaluation_protocol_default_2024"]
            training = set(protocol["fit_and_temporal_evaluation_assets"])
            unseen = set(protocol["unseen_asset_test"]["assets"])
            partitions = protocol["local_dates_inclusive"]
            check("sensor protocol separates telemetry, labels, time and unseen assets", [
                set(protocol["feature_columns"]) != {"ambient_temp_c", "oil_temp_c", "hotspot_temp_c", "load_kw", "current_a", "voltage_v", "frequency_hz"},
                protocol["group_and_time_keys"] != ["asset_id", "timestamp"], protocol["target"] != "anomaly_label",
                set(protocol["evaluation_only"]) != {"anomaly_type", "severity", "anomaly_description", "status"},
                protocol["provenance_only"] != ["is_synthetic"], set(protocol["derived_column"]) != {"loading_pu"},
                bool(training & unseen), training | unseen != set(sensors.asset_id), len(training) != 8, len(unseen) != 2,
                partitions != {"train": ["2024-01-01", "2024-06-30"], "validation": ["2024-07-01", "2024-09-30"],
                               "test": ["2024-10-01", "2024-12-31"]}, protocol["unseen_asset_test"]["dates"] != partitions["test"]])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            check("sensor_schema.json", True, str(e))
    # geography: every weather series must describe the study area, not another place
    try:
        om = json.loads((ROOT / "data/raw/weather/open_meteo_era5_land_erbil_daily_2020-01-01_2025-06-17.json").read_text(encoding="utf-8"))
        nasa = pd.read_csv(ROOT / "data/raw/weather/weather_Erbil.csv", encoding="utf-8-sig", usecols=["latitude", "longitude"])
        gh = pd.concat(pd.read_csv(p, sep="|", usecols=["LATITUDE", "LONGITUDE"]) for p in sorted((ROOT / "data/raw/weather").glob("ghcnh_*.psv")))
        points = {"ERA5-Land grid cell": [(om["latitude"], om["longitude"])],
                  "NASA POWER point": list(nasa.drop_duplicates().itertuples(index=False)),
                  "GHCNh station": list(gh.drop_duplicates().itertuples(index=False))}
        for src, pts in points.items():
            km = [_km(STUDY_AREA, p) for p in pts]
            check(f"{src} within {MAX_KM} km of Erbil {STUDY_AREA}", [not np.isfinite(k) or k > MAX_KM for k in km], f"max {max(km):.1f} km")
    except (OSError, ValueError, KeyError, TypeError) as e:
        check("weather source coordinates", True, str(e))
    return out


def _km(a, b) -> float:
    """Great-circle distance in km (haversine)."""
    la1, lo1, la2, lo2 = map(np.radians, (*a, *b))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return float(6371 * 2 * np.arcsin(np.sqrt(h)))


def failures(results: list[dict]) -> list[dict]:
    return [r for r in results if r["passed"] is False]


def _read_outputs() -> tuple[dict, list[dict]]:
    data, errors = {}, []
    for name in DATASETS:
        try:
            data[name] = load(name)
        except (OSError, ValueError) as e:
            data[name] = None
            errors.append({"dataset": name, "check": "file", "column": "", "passed": False, "n_bad": 1,
                           "detail": f"cannot read {DATASETS[name]['path']}: {e}"})
    return data, errors


def run(data: dict | None = None) -> list[dict]:
    data, errors = _read_outputs() if data is None else (data, [])
    return _run_checks(data, errors)


def _run_checks(data: dict, errors: list[dict]) -> list[dict]:
    unreadable = {r["dataset"] for r in errors}
    results = errors + [r for n in DATASETS if n not in unreadable for r in _validate_frame(n, data.get(n))]
    return results + cross(data, {r["dataset"] for r in failures(results)})


def report() -> pd.DataFrame:
    """Validate everything, write the CSV + JSON reports, log failures; returns one row per check."""
    data, errors = _read_outputs()
    res = pd.DataFrame(_run_checks(data, errors))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(REPORT, index=False)
    summary = {"overall_pass": bool(not res.passed.eq(False).any()), "checks": len(res),
               "failed": int(res.passed.eq(False).sum()), "skipped": int(res.passed.isna().sum()), "datasets": {}}
    for name, g in res.groupby("dataset", sort=False):
        d, spec = data.get(name), DATASETS.get(name, {})
        summary["datasets"][name] = {
            "path": spec.get("path"), "provenance": "synthetic" if spec.get("synthetic") else ("real" if spec else None),
            "rows": None if d is None else len(d), "columns": None if d is None else d.shape[1],
            "missing_cells": None if d is None else int(d.isna().sum().sum()),
            "qa_flag_counts": {} if d is None or not d.columns.is_unique else {
                c: int(d[c].sum()) for c in d if (c.startswith("qa_") or c in {"eval_exclude", "anomaly_label"})
                and pd.api.types.is_numeric_dtype(d[c]) and np.isfinite(d[c].sum())},
            "checks": len(g), "failed": int(g.passed.eq(False).sum()), "skipped": int(g.passed.isna().sum()),
            "failed_checks": g[g.passed.eq(False)][["check", "column", "n_bad"]].to_dict("records")}
    QUALITY.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for name, g in res.groupby("dataset", sort=False):
        log.info("%-26s %3d checks  %3d failed  %d skipped", name, len(g), int(g.passed.eq(False).sum()), int(g.passed.isna().sum()))
    for r in failures(res.to_dict("records")):
        log.error("FAIL %s | %s | %s | n_bad=%d %s", r["dataset"], r["check"], r["column"], r["n_bad"], r["detail"])
    return res


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    sys.exit(1 if report().passed.eq(False).any() else 0)
