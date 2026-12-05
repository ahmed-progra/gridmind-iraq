"""Read-only demonstration of one validation forecast and one experimental sensor row."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from catalog import load, path
from reference_forecast import forecast

ROOT = Path(__file__).resolve().parents[1]
DEMO_DATE = "2023-12-16"


def demo() -> dict:
    """Trace the day's 130 source rows to the chart and the sensor row to its generator."""
    household = pd.read_csv(ROOT / "data/raw/electricity/erbil_household_daily.csv", encoding="utf-8-sig")
    clean = load("clean_household_daily", ROOT, parse_time=False)
    columns = ["household_id", "energy_kwh"]
    raw_day = household.loc[household.date == DEMO_DATE, columns].sort_values("household_id")
    clean_day = clean.loc[clean.date == DEMO_DATE, columns].sort_values("household_id")
    pd.testing.assert_frame_equal(raw_day.reset_index(drop=True), clean_day.reset_index(drop=True))
    totals = load("clean_consumption", ROOT, parse_time=False)
    total = totals.loc[totals.date == DEMO_DATE].squeeze()
    if len(raw_day) != 130 or raw_day.household_id.nunique() != 130:
        raise ValueError("Expected exactly one reading from each of 130 homes")
    if not math.isclose(raw_day.energy_kwh.sum(), total.total_kwh, abs_tol=1e-6):
        raise ValueError("Source readings do not reproduce the delivered total")
    record = forecast(DEMO_DATE)
    if record["actual_kwh"] != round(float(total.total_kwh), 1):
        raise ValueError("Forecast record uses a different target total")

    sensors = path("synthetic_sensor_data", ROOT).parent
    row = load("synthetic_sensor_data", ROOT, parse_time=False, nrows=1).iloc[0]
    metadata = json.loads((sensors / "generation_metadata.json").read_text(encoding="utf-8"))
    if row.is_synthetic != 1 or not row.asset_id.startswith("TX-SYN-"):
        raise ValueError("Synthetic row lost its provenance")
    return {
        "consumption": {"population": "130 Erbil households", "unit": "kWh/day",
                        "split": "validation", "source_total_kwh": float(total.total_kwh), **record},
        "equipment": {"asset_id": row.asset_id, "hour_start_local": row.timestamp,
                      "timezone": "Asia/Baghdad", "oil_temp_c": float(row.oil_temp_c),
                      "threshold_status": row.status, "injected_label": int(row.anomaly_label),
                      "is_synthetic": True, "generator_seed": metadata["seed"]},
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2, ensure_ascii=False))
