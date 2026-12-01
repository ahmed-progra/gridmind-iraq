"""Phase 06: the synthetic generator is reproducible, labelled and physically sane."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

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
