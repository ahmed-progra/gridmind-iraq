r"""GridMind Iraq - Phase 09 data dictionary, generated from the actual output files.

Run from the workspace root (no -I: it imports the sibling modules):
    .venv\Scripts\python src\data_dictionary.py
Writes DATA_DICTIONARY.md (people) and data/data_dictionary.csv (code, e.g. GridCopilot tools).

dtype and example come from the files themselves; descriptions are reused from the code that
produces each column (feature_engineering.FEATURES, sensor_schema.json, forecasting baselines)
and from COLUMNS below for the cleaning outputs. A column without a description stops the build.
"""
from __future__ import annotations

import logging
import sys

import pandas as pd

from data_validation import DATASETS, ROOT, SENSOR_SCHEMA, _match, load
from feature_engineering import EVAL_EXCLUDE, FEATURES
from forecasting_dataset import BASELINES

MD, CSV = ROOT / "DATA_DICTIONARY.md", ROOT / "data" / "data_dictionary.csv"
log = logging.getLogger("dictionary")

COLUMNS = {  # cleaning outputs: column -> (unit, description)
    "date": ("local calendar day (Asia/Baghdad)", "the day the row describes"),
    "household_id": ("id", "anonymous Erbil home id from Erbi-Red 2 (130 homes, ids 1-149 with gaps)"),
    "energy_kwh": ("kWh/day", "electricity used by the home that day (meter reading resolution 0.002 kWh)"),
    "qa_zero": ("flag", "reading is exactly 0"),
    "qa_zero_run_7plus": ("flag", "part of a run of >= 7 zero days; cause unknown (the readings cannot show whether the home was vacant, disconnected or had a meter fault)"),
    "qa_fill_rule_match": ("flag", "value equals the mean of the same weekday one week before and after (the authors' undisclosed fill rule)"),
    "qa_off_0p002_grid": ("flag", "value is not a multiple of the 0.002 kWh meter resolution, so it was computed, not read"),
    "qa_possibly_filled": ("flag", "qa_fill_rule_match OR qa_off_0p002_grid"),
    "qa_iqr3_high": ("flag", "above Q3 + 3 x IQR of that home's whole series; rough whole-history marker, biased toward 2020 (not an outlier alarm)"),
    "eshed_house": ("id", "matching ESHED-38 home id (same physical home)"),
    "total_kwh": ("kWh/day", "WattWise target: total consumption of the 130 homes that day"),
    "homes": ("homes", "number of household rows that day (130; zeros and possible source fills count)"),
    "qa_homes_zero": ("homes", "homes with qa_zero that day"),
    "qa_homes_possibly_filled": ("homes", "homes with qa_possibly_filled that day"),
    "qa_homes_iqr3_high": ("homes", "homes with qa_iqr3_high that day"),
    "agree_pct": ("%", "share of shared days on which the ESHED and Erbil series agree within 0.005 kWh (matching evidence)"),
    "occupancy": ("people", "occupancy reported in the ESHED survey"),
    "floors": ("count", "floors reported in the ESHED survey"),
    "rooms": ("count", "rooms reported in the ESHED survey"),
    "windows": ("count", "windows reported in the ESHED survey"),
    "window_type": ("category", "window glazing: single or double ('sigle' in the raw file corrected to 'single')"),
    **{f"{a}_response": ("0/1", f"published 0/1 survey answer for {b}; the publisher does not define the coding (1 = owns it is likely, unconfirmed)")
       for a, b in [("washing_machine", "washing machine"), ("ac", "air conditioner"), ("fan", "fan"), ("microwave", "microwave"), ("tv", "TV")]},
    "era5_tmax_c": ("degC", "daily maximum 2 m air temperature"), "era5_tmin_c": ("degC", "daily minimum 2 m air temperature"),
    "era5_tmean_c": ("degC", "daily mean 2 m air temperature"), "era5_rh_mean_pct": ("%", "daily mean relative humidity"),
    "era5_rh_max_pct": ("%", "daily maximum relative humidity"), "era5_rh_min_pct": ("%", "daily minimum relative humidity"),
    "era5_dewpoint_c": ("degC", "daily mean 2 m dew point"),
    "nasa_tmean_c": ("degC", "daily mean 2 m air temperature (T2M)"), "nasa_rh_pct": ("%", "daily mean relative humidity (RH2M)"),
    "nasa_solar_kwh_m2_day": ("kWh/m2/day", "all-sky surface shortwave irradiation (ALLSKY_SFC_SW_DWN)"),
    "ghcnh_tmean_c": ("degC", "mean of all reported station temperatures that local day, weighting each report equally"),
    "ghcnh_tmax_c": ("degC", "highest reported station temperature that local day"),
    "ghcnh_tmin_c": ("degC", "lowest reported station temperature that local day"),
    "ghcnh_rh_mean_pct": ("%", "mean of all reported station relative humidity values that local day"),
    "ghcnh_reports": ("reports", "count of nonmissing temperature reports on the local day, including repeat reports within an hour"),
    "qa_ghcnh_full_day": ("flag", "at least 18 nonmissing temperature reports on the local day, irrespective of distinct hour or quality code"),
    "split": ("category", "chronological split: train / validation / test"),
    "eval_exclude": ("flag", f"1 = anomalous final day ({EVAL_EXCLUDE[0]} to {EVAL_EXCLUDE[1]}: 108 of 130 homes drop ~32% at once); scored in the primary evaluation, dropped in the secondary one"),
    "source": ("text", "publisher and licence of the series"),
}
# (column pattern, source, transformation) - first match wins
LINEAGE = [
    ("era5_*", "ERA5-Land via Open-Meteo (modelled)", "renamed from the Open-Meteo daily variable; values unchanged"),
    ("nasa_*", "NASA POWER daily point API (modelled)", "renamed from the POWER parameter; values unchanged"),
    ("ghcnh_*|qa_ghcnh_*", "NOAA GHCNh, ERBIL INTL station (measured)", "hourly UTC reports shifted +3 h to local time and aggregated per day"),
    ("household_id|energy_kwh", "Erbi-Red 2 (measured smart meters)", "copied unchanged from the raw extract"),
    ("qa_homes_*|total_kwh|homes", "computed from Erbi-Red 2", "daily sum / count over the 130 homes (Phase 03)"),
    ("qa_*", "computed (Phase 03 cleaning)", "flag over each home's whole series; QA only, never a model feature"),
    ("eshed_house|agree_pct", "computed (Phase 02 ESHED-to-Erbil matching)", "joined from reports/phase02/eshed_to_erbil_mapping.csv"),
    ("occupancy|floors|rooms|windows|window_type|*_response", "ESHED-38 survey", "joined to the matching Erbil home; window_type typo corrected"),
    ("wx_*", "ERA5-Land via Open-Meteo (modelled)", "Phase 05 build_features (same-day or lagged weather)"),
    ("lag_*|roll_*|day_of_week|is_friday|month|doy_*", "computed from total_kwh / calendar", "Phase 05 build_features: shift first, then roll (days <= t-1 only)"),
    ("baseline_*", "computed from total_kwh", "Phase 07 reference forecast (copy of lag_1 / lag_7 / roll_mean_7)"),
    ("split|eval_exclude", "computed", "Phase 05 split definition (feature_engineering.SPLITS, EVAL_EXCLUDE)"),
    ("date", "calendar", "local day; the household extract defines the period"),
]
INFO = {  # dataset -> (grain, producer, source summary)
    "clean_household_daily": ("one row per home per day", "src/data_cleaning.py", "Erbi-Red 2 + Phase 02 ESHED matching"),
    "clean_consumption": ("one row per day", "src/data_cleaning.py", "sum of clean_household_daily"),
    "household_attributes": ("one row per ESHED home", "src/data_cleaning.py", "ESHED-38 survey joined to Erbil ids"),
    "clean_weather": ("one row per local day", "src/data_cleaning.py", "ERA5-Land, NASA POWER, NOAA GHCNh"),
    "consumption_weather_daily": ("one row per day", "src/data_cleaning.py", "clean_consumption joined with clean_weather"),
    "engineered_dataset": ("one row per target day", "src/feature_engineering.py", "consumption_weather_daily"),
    "forecasting_ready": ("one row per target day", "src/forecasting_dataset.py", "engineered_dataset, retained features, warm-up dropped"),
    "synthetic_sensor_data": ("one row per asset per hour", "src/generate_sensor_data.py", "SYNTHETIC; ambient = real GHCNh Erbil airport"),
    "ett_hourly": ("one row per asset per hour", "src/generate_sensor_data.py", "ETDataset ETTh1/ETTh2 (China), local only"),
}


def describe(ds: str, col: str) -> dict:
    spec = DATASETS[ds]
    if col in FEATURES:
        _, unit, desc, avail = FEATURES[col]
        desc = f"{desc} (available at forecast time: {avail})"
    elif col in BASELINES:
        unit, desc = "kWh/day", f"baseline forecast: {BASELINES[col]}"
    elif ds in ("synthetic_sensor_data", "ett_hourly"):
        table = "synthetic_sensor_data" if ds.startswith("synthetic") else "real_ett_hourly"
        c = next(c for c in SENSOR_SCHEMA[table]["columns"] if col in c["name"].split(" / "))
        unit = c.get("unit") or "/".join(map(str, c.get("values", []))) or "text"
        desc = c.get("description") or {"anomaly_type": "kind of injected anomaly ('none' outside events)", "severity": "severity of the injected anomaly ('none' outside events)",
                                        "asset_id": "transformer id", "is_synthetic": "provenance flag", "source": "publisher and licence",
                                        "timestamp": "start of the hour"}[col]
    else:
        unit, desc = COLUMNS[col]
    if ds == "synthetic_sensor_data":
        src, how = "SYNTHETIC (src/generate_sensor_data.py)", "simulated; ambient_temp_c is real GHCNh, oil/hot spot from an experimental thermal model with assumed constants"
    elif ds == "ett_hourly":
        src, how = "ETDataset ETTh (real, China, CC BY-ND 4.0)", "renamed and stacked from ETTh1/ETTh2; values unchanged"
    else:
        src, how = next((s, h) for p, s, h in LINEAGE if _match(col, p))
    if _match(col, spec.get("nullable")):
        missing = "home is not one of the 38 ESHED homes" if col == "eshed_house" else "no station report that local day (ghcnh_reports = 0)"
    elif _match(col, spec.get("warmup")):
        missing = "not enough history yet (first days of the series only)"
    else:
        missing = "never missing (validated)"
    return {"unit": unit, "description": desc, "missing_means": missing, "source": src, "transformation": how}


def build() -> tuple[str, pd.DataFrame]:
    rows, md = [], ["# GridMind Iraq — Data Dictionary", "",
                    "Generated by `src/data_dictionary.py` from the actual files; do not edit by hand.",
                    "Machine-readable copy: `data/data_dictionary.csv`. Sources and licences: `DATA_SOURCES.md`;",
                    "keys, time conventions and contracts: `DATA_SCHEMA.md`.", "",
                    "| Dataset | Path | Rows × cols | Grain | Period | Provenance | Produced by |", "|---|---|---|---|---|---|---|"]
    sections = []
    for ds, spec in DATASETS.items():
        df = load(ds)
        grain, producer, summary = INFO[ds]
        period = " → ".join(spec["span"]) if "span" in spec else "— (survey, no time axis)"
        prov = "**SYNTHETIC**" if spec.get("synthetic") else "real"
        shape = "local only (not in git)" if df is None else f"{len(df):,} × {df.shape[1]}"
        md.append(f"| [{ds}](#{ds}) | `{spec['path']}` | {shape} | {grain} | {period} | {prov} | `{producer}` |")
        sections += ["", f"## {ds}", "", f"`{spec['path']}` · {grain} · key: `{' + '.join(spec['key'])}` · source: {summary}", "",
                     "| Column | Type | Unit | Example | Description | Missing means | Source | Transformation |",
                     "|---|---|---|---|---|---|---|---|"]
        for col in spec["columns"]:
            d = describe(ds, col)
            x = None if df is None else df[col].dropna()
            ex = "" if x is None or x.empty else (f"{x.iloc[0]:.6g}" if isinstance(x.iloc[0], float) else str(x.iloc[0])[:28])
            dtype = "" if df is None else str(df[col].dtype)
            rows.append({"dataset": ds, "column": col, "dtype": dtype, "example": ex, **d})
            sections.append("| " + " | ".join([f"`{col}`", dtype, d["unit"], ex, d["description"], d["missing_means"], d["source"], d["transformation"]])
                            .replace("\n", " ") + " |")
    return "\n".join(md + sections) + "\n", pd.DataFrame(rows)


def run() -> pd.DataFrame:
    text, table = build()
    MD.write_text(text, encoding="utf-8")
    table.to_csv(CSV, index=False)
    log.info("%d columns in %d datasets -> %s, %s", len(table), table.dataset.nunique(), MD.name, CSV.relative_to(ROOT).as_posix())
    return table


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    run()
    sys.exit(0)
