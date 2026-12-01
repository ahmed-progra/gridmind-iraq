"""Phase 06: the synthetic generator is reproducible, labelled and physically sane."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from generate_sensor_data import ANOMALIES, generate, prepare_real_ett  # noqa: E402

SMALL = dict(assets=2, start="2024-07-01", end="2024-07-20", events_per_asset=3)


def test_same_seed_same_data_different_seed_different_data() -> None:
    a, _ = generate(seed=7, **SMALL)
    b, _ = generate(seed=7, **SMALL)
    c, _ = generate(seed=8, **SMALL)
    pd.testing.assert_frame_equal(a, b)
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
                                 dict(target_anomalous_pct=0), dict(target_anomalous_pct=100)])
def test_bad_settings_are_rejected(bad) -> None:
    with pytest.raises(ValueError):
        generate(seed=1, **{**SMALL, **bad})
