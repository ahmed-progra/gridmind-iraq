"""Phase 08: every output passes validation, and each kind of fault is caught by the right check."""
from __future__ import annotations

import sys
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import data_validation as v  # noqa: E402

RESULTS = v.run()
FC = v.load("forecasting_ready")
SENS = v.load("synthetic_sensor_data")


def test_all_outputs_pass() -> None:
    assert not v.failures(RESULTS), v.failures(RESULTS)
    assert {r["dataset"] for r in RESULTS} == set(v.DATASETS) | {"cross"}


def failed_checks(name, df) -> set[str]:
    return {r["check"] for r in v.failures(v.validate(name, df))}


FAULTS = {  # fault -> (dataset, corrupt, check that must fail)
    "missing day": ("forecasting_ready", lambda d: d.drop(index=100), "continuity"),
    "duplicate key": ("forecasting_ready", lambda d: pd.concat([d, d.iloc[[5]]]), "duplicates"),
    "value in Wh not kWh": ("forecasting_ready", lambda d: d.assign(total_kwh=d.total_kwh * 1000), "range"),
    "temperature in Kelvin": ("forecasting_ready", lambda d: d.assign(wx_tmean_c=d.wx_tmean_c + 273.15), "range"),
    "missing value": ("forecasting_ready", lambda d: d.assign(lag_7=d.lag_7.mask(d.index == 50)), "missing"),
    "QA flag leaks in": ("forecasting_ready", lambda d: d.assign(qa_zero=0), "leakage"),
    "column dropped": ("forecasting_ready", lambda d: d.drop(columns="roll_mean_7"), "columns"),
    "shuffled rows": ("forecasting_ready", lambda d: d.sample(frac=1, random_state=0), "continuity"),
    "look-ahead lag": ("forecasting_ready", lambda d: d.assign(lag_1=d.total_kwh), "relation"),
    "unparseable date": ("forecasting_ready", lambda d: d.assign(date=d.date.mask(d.index == 20, "impossible")), "dtype"),
    "non-midnight day": ("forecasting_ready", lambda d: d.assign(date=d.date.mask(d.index == 20, "2020-04-21 03:00")), "dtype"),
    "invalid relation dtype": ("forecasting_ready", lambda d: d.assign(lag_1=d.lag_1.astype(str)), "dtype"),
    "baseline drift": ("forecasting_ready", lambda d: d.assign(baseline_lag7=d.lag_7 + 1), "relation"),
    "fractional flag": ("synthetic_sensor_data", lambda d: d.assign(anomaly_label=0.5), "integer"),
    "physically inconsistent current": ("synthetic_sensor_data", lambda d: d.assign(current_a=d.current_a / 2), "relation"),
    "unknown label": ("synthetic_sensor_data", lambda d: d.assign(status=d.status.replace("alarm", "ALARM")), "category"),
    "synthetic flag lost": ("synthetic_sensor_data", lambda d: d.assign(is_synthetic=0), "provenance"),
    "text in numeric column": ("synthetic_sensor_data", lambda d: d.assign(voltage_v=d.voltage_v.astype(str)), "dtype"),
    "description contradicts label": ("synthetic_sensor_data", lambda d: d.assign(anomaly_description="normal operation"), "relation"),
    "one asset's ambient shifted": ("synthetic_sensor_data",
                                    lambda d: d.assign(ambient_temp_c=d.ambient_temp_c.mask(d.asset_id.eq("TX-SYN-03"), d.ambient_temp_c + 5)),
                                    "relation"),
}


@pytest.mark.parametrize("flag", ["qa_zero", "qa_possibly_filled", "qa_zero_run_7plus"])
def test_household_flag_must_follow_its_definition(flag) -> None:
    hh = v.load("clean_household_daily")
    broken = hh.assign(**{flag: 1 - hh[flag]})
    assert "relation" in failed_checks("clean_household_daily", broken)


def test_daily_flag_counts_must_equal_household_sums() -> None:
    data = {n: v.load(n) for n in ("clean_household_daily", "clean_consumption")}
    data["clean_consumption"] = data["clean_consumption"].assign(qa_homes_iqr3_high=0)
    assert any(r["column"] == "daily qa_homes_* = household flag sums" for r in v.failures(v.cross(data)))


@pytest.mark.parametrize("fault", FAULTS)
def test_fault_is_caught(fault) -> None:
    name, corrupt, check = FAULTS[fault]
    clean = FC if name == "forecasting_ready" else SENS
    assert check in failed_checks(name, corrupt(clean.copy()))


def test_real_data_marked_synthetic_is_caught() -> None:
    assert "provenance" in failed_checks("clean_consumption", v.load("clean_consumption").assign(is_synthetic=1))


def test_absent_required_outputs_fail_and_only_optional_output_skips() -> None:
    results = v.run({})
    failed = {r["dataset"] for r in v.failures(results) if r["check"] == "file"}
    assert failed == set(v.DATASETS) - {"ett_hourly"}
    assert next(r for r in results if r["dataset"] == "ett_hourly")["passed"] is None


def test_missing_all_key_columns_still_reports_failure() -> None:
    assert "columns" in failed_checks("clean_household_daily", pd.DataFrame({"energy_kwh": [1.0]}))


def test_contract_errors_are_reported_with_other_checks(tmp_path, monkeypatch) -> None:
    path = tmp_path / "data/processed/forecasting"
    path.mkdir(parents=True)
    schema = json.loads((ROOT / "data/processed/forecasting/forecasting_schema.json").read_text(encoding="utf-8"))
    next(c for c in schema["columns"] if c["name"] == "total_kwh")["unit"] = "Wh/day"
    (path / "forecasting_schema.json").write_text(json.dumps(schema), encoding="utf-8")
    monkeypatch.setattr(v, "ROOT", tmp_path)
    problems = {r["column"] for r in v.failures(v.run({"forecasting_ready": FC}))}
    assert {"complete forecasting schema matches the producer and CSV", "temporal_split_config.json"} <= problems


def test_shared_lookahead_is_detected_against_dated_sources() -> None:
    eng, fc = v.load("engineered_dataset"), FC.copy()
    for frame in [eng, fc]:
        day = frame.date.eq("2023-03-20")
        frame.loc[day, "lag_3"] = frame.loc[day, "total_kwh"]
        frame.loc[day, "roll_mean_3"] += 1
    issues = v.failures(v.cross({"engineered_dataset": eng, "forecasting_ready": fc,
                                 "consumption_weather_daily": v.load("consumption_weather_daily")}))
    assert [(r["column"], r["detail"]) for r in issues] == [
        ("target and all engineered features match dated source windows", "lag_3, roll_mean_3")]


def test_machine_contracts_reject_target_as_feature_and_wrong_sensitivity_counts(tmp_path, monkeypatch) -> None:
    folder = Path("data/processed/forecasting")
    (tmp_path / folder).mkdir(parents=True)
    schema_path = folder / "forecasting_schema.json"
    schema = json.loads((ROOT / schema_path).read_text(encoding="utf-8"))
    next(c for c in schema["columns"] if c["name"] == "total_kwh")["role"] = "feature"
    (tmp_path / schema_path).write_text(json.dumps(schema), encoding="utf-8")
    split_path = folder / "temporal_split_config.json"
    config = json.loads((ROOT / split_path).read_text(encoding="utf-8"))
    config["splits"]["test"]["sensitivity_days"] = 0
    (tmp_path / split_path).write_text(json.dumps(config), encoding="utf-8")
    clean = v.load("clean_consumption")
    monkeypatch.setattr(v, "ROOT", tmp_path)
    issues = {r["column"] for r in v.failures(v.cross({"forecasting_ready": FC, "clean_consumption": clean}))}
    assert {"complete forecasting schema matches the producer and CSV",
            "complete temporal split protocol matches dates, targets and daily QA"} <= issues


def test_sensor_contract_rejects_label_inputs_and_stale_event_totals(tmp_path, monkeypatch) -> None:
    schema_path = Path("reports/phase06/sensor_schema.json")
    meta_path = Path("data/synthetic/sensors/generation_metadata.json")
    for path in (schema_path, meta_path):
        (tmp_path / path).parent.mkdir(parents=True)
    schema = json.loads((ROOT / schema_path).read_text(encoding="utf-8"))
    schema["synthetic_sensor_data"]["evaluation_protocol_default_2024"]["feature_columns"].append("anomaly_type")
    (tmp_path / schema_path).write_text(json.dumps(schema), encoding="utf-8")
    metadata = json.loads((ROOT / meta_path).read_text(encoding="utf-8"))
    metadata["events_by_type"]["voltage_abnormal"] += 1
    (tmp_path / meta_path).write_text(json.dumps(metadata), encoding="utf-8")
    monkeypatch.setattr(v, "ROOT", tmp_path)
    issues = {r["column"] for r in v.failures(v.cross({"synthetic_sensor_data": SENS}))}
    assert {"sensor metadata totals and assets match the CSV",
            "sensor protocol separates telemetry, labels, time and unseen assets"} <= issues


def test_unreadable_optional_output_fails(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(v, "ROOT", tmp_path)
    path = tmp_path / v.DATASETS["ett_hourly"]["path"]
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    assert any(r["dataset"] == "ett_hourly" and "cannot read" in r["detail"] for r in v.failures(v.run()))
