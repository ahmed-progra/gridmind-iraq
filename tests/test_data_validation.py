"""Phase 08: every output passes validation, and each kind of fault is caught by the right check."""
from __future__ import annotations

import sys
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
    "unknown label": ("synthetic_sensor_data", lambda d: d.assign(status=d.status.replace("alarm", "ALARM")), "category"),
    "synthetic flag lost": ("synthetic_sensor_data", lambda d: d.assign(is_synthetic=0), "provenance"),
    "text in numeric column": ("synthetic_sensor_data", lambda d: d.assign(voltage_v=d.voltage_v.astype(str)), "dtype"),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_fault_is_caught(fault) -> None:
    name, corrupt, check = FAULTS[fault]
    clean = FC if name == "forecasting_ready" else SENS
    assert check in failed_checks(name, corrupt(clean.copy()))


def test_real_data_marked_synthetic_is_caught() -> None:
    assert "provenance" in failed_checks("clean_consumption", v.load("clean_consumption").assign(is_synthetic=1))
