"""Phase 06: the synthetic generator is reproducible, labelled and physically sane."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import generate_sensor_data as sensors  # noqa: E402
from generate_sensor_data import ANOMALIES, generate, prepare_real_ett  # noqa: E402

SMALL = dict(assets=2, start="2024-07-01", end="2024-07-20", events_per_asset=3)


def test_same_seed_same_data_different_seed_different_data() -> None:
    a, ma = generate(seed=7, **SMALL)
    b, mb = generate(seed=7, **SMALL)
    c, _ = generate(seed=8, **SMALL)
    pd.testing.assert_frame_equal(a, b)
    assert a.to_csv(index=False) == b.to_csv(index=False)
    assert ma == mb
    assert not a.equals(c)


def test_labels_and_provenance() -> None:
    d, meta = generate(seed=1, **SMALL)
    assert d.is_synthetic.eq(1).all() and not d.isna().any().any()
    assert (d.anomaly_label == 1).eq(d.anomaly_type != "none").all()
    assert set(d.anomaly_type) - {"none"} <= set(ANOMALIES)
    assert len(d) == 2 * 20 * 24 and meta["seed"] == 1


def test_normal_rows_are_physically_plausible() -> None:
    d, _ = generate(seed=3, **SMALL)
    n = d[d.anomaly_label == 0]
    assert (n.oil_temp_c > n.ambient_temp_c - 3).all()          # oil is not colder than the air (sensor noise aside)
    assert n.voltage_v.between(200, 260).all()
    assert n.frequency_hz.between(49.5, 50.5).all()
    assert (n.hotspot_temp_c >= n.oil_temp_c).all()


def test_real_ett_layout() -> None:
    e = prepare_real_ett()
    assert len(e) == 2 * 17_420 and set(e.asset_id) == {"ETT-1", "ETT-2"} and e.is_synthetic.eq(0).all()


def test_chosen_types_and_target_share_are_respected() -> None:
    d, meta = generate(seed=5, assets=2, start="2024-01-01", end="2024-02-29",
                       anomaly_types=["temp_spike", "voltage_abnormal"], target_anomalous_pct=4)
    assert set(d.anomaly_type) - {"none"} == {"temp_spike", "voltage_abnormal"}
    assert d.groupby("asset_id").anomaly_label.sum().eq(round(60 * 24 * 0.04)).all()  # 58 of 1,440 hours, exactly
    assert meta["anomalous_share_pct"] == round(d.anomaly_label.mean() * 100, 2) == 4.03
    assert meta["target_anomalous_pct"] == 4 and meta["events_per_asset"] is None


def test_long_minimum_type_ends_at_or_just_below_target() -> None:
    d, _ = generate(seed=5, assets=2, start="2024-01-01", end="2024-03-31", anomaly_types=["temp_gradual"],
                    target_anomalous_pct=10)
    target = round(91 * 24 * 0.10)  # 218 hours; temp_gradual events last at least 72 h
    assert d.groupby("asset_id").anomaly_label.sum().between(target - 71, target).all()


@pytest.mark.parametrize("bad", [dict(anomaly_types=["no_such_type"]), dict(anomaly_types=[]),
                                 dict(target_anomalous_pct=0), dict(target_anomalous_pct=100),
                                 dict(start="2019-12-31"), dict(end="2025-06-18"), dict(start="2024-08-01"),
                                 dict(start="invalid"), dict(start="2024-07-02 12:00"), dict(assets=0),
                                 dict(assets=1.5), dict(events_per_asset=-1), dict(target_anomalous_pct=np.nan)])
def test_bad_settings_are_rejected(bad) -> None:
    with pytest.raises(ValueError):
        generate(seed=1, **{**SMALL, **bad})


def test_shared_frequency_and_asset_local_offsets() -> None:
    d, meta = generate(seed=11, **{**SMALL, "events_per_asset": 6}, anomaly_types=["frequency_deviation"])
    freq = d.pivot(index="timestamp", columns="asset_id", values="frequency_hz")
    flags = d.pivot(index="timestamp", columns="asset_id", values="anomaly_label")
    normal = freq[flags.sum(axis=1).eq(0)]
    assert normal.corr().iloc[0, 1] > 0.75
    one_event = freq[flags.sum(axis=1).eq(1)]
    assert not one_event.empty and one_event.max(axis=1).sub(one_event.min(axis=1)).gt(0.20).all()
    assert set(meta["asset_metadata"]) == set(freq)
    assert all(0.35 <= record["sampled_mean_loading_pu"] <= 0.6 for record in meta["asset_metadata"].values())


@pytest.mark.parametrize("events, date", [(0, "2020-01-01"), (1, "2025-06-17")])
def test_short_window_reports_actual_events_at_coverage_limits(events, date) -> None:
    d, meta = generate(assets=1, start=date, end=date, events_per_asset=events)
    assert len(d) == 24 and not d.isna().any().any()
    assert meta["events_by_type"] == {} and meta["anomalous_rows"] == 0


def test_missing_source_day_is_rejected(tmp_path, monkeypatch) -> None:
    proc = tmp_path / "data/processed"
    (proc / "electricity").mkdir(parents=True)
    (proc / "electricity/clean_consumption.csv").write_text("date,total_kwh\n2024-01-01,100\n", encoding="utf-8")
    monkeypatch.setattr(sensors, "PROC", proc)
    with pytest.raises(ValueError, match="every day"):
        sensors.daily_load_factor(pd.date_range("2024-01-01", periods=48, freq="h"))


def test_status_boundaries_use_reported_precision() -> None:
    df = pd.DataFrame({"oil_temp_c": 40, "hotspot_temp_c": 55, "loading_pu": 0.5,
                       "voltage_v": [241.5, 253.0, 253.1, 230., 230.], "frequency_hz": [50., 50., 50., 50.2, 50.501]})
    assert list(sensors.threshold_status(df)) == ["normal", "warning", "alarm", "normal", "alarm"]


def test_out_folder_keeps_delivered_ett_untouched_and_shortfall_is_logged(tmp_path, caplog) -> None:
    delivered = sensors.PROC / "equipment/ett_hourly.csv"
    before = delivered.stat().st_mtime_ns if delivered.exists() else None
    with caplog.at_level("WARNING", logger="sensors"):
        sensors.run(assets=1, start="2023-01-01", end="2023-03-31", events_per_asset=120, out=tmp_path)
    assert (tmp_path / "ett_hourly.csv").exists() and (tmp_path / "synthetic_sensor_data.csv").exists()
    assert (delivered.stat().st_mtime_ns if delivered.exists() else None) == before
    assert "requested events fit" in caplog.text
