"""Phase 07: the forecasting-ready dataset is complete, chronological and scored consistently."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import forecasting_dataset as fd  # noqa: E402

READY = fd.build()


def test_complete_and_chronological() -> None:
    assert READY.date.is_monotonic_increasing and READY.date.is_unique
    assert READY.date.diff().dropna().dt.days.eq(1).all(), "a day is missing"
    assert not READY.drop(columns=["split"]).isna().any().any()
    assert not [c for c in READY.columns if c.startswith("qa_")]


def test_splits_follow_each_other_without_overlap() -> None:
    order = READY.split.map({"train": 0, "validation": 1, "test": 2})
    assert order.is_monotonic_increasing and set(READY.split) == {"train", "validation", "test"}
    excluded = READY[READY.eval_exclude == 1]
    assert len(excluded) == 4 and excluded.split.eq("test").all() and excluded.date.max() == READY.date.max()


def test_baselines_are_past_values_only() -> None:
    y = READY.set_index("date")[fd.TARGET]
    r = READY.set_index("date")
    assert np.allclose(r.baseline_lag1.iloc[1:], y.shift(1).iloc[1:])
    assert np.allclose(r.baseline_lag7.iloc[7:], y.shift(7).iloc[7:])


def test_metrics_on_a_hand_checked_example() -> None:
    m = fd.evaluate([100, 200], [110, 180], reference=[100, 100])
    assert m["MAE_kWh"] == 15 and m["RMSE_kWh"] == pytest.approx(15.81, abs=.01)
    assert m["MAPE_pct"] == 10 and m["WAPE_pct"] == 10 and m["skill_vs_reference_pct"] == 70


@pytest.mark.parametrize("actuals", [[0, 1], [-1], [np.nan], [np.inf], []])
def test_mape_rejects_invalid_actuals(actuals) -> None:
    with pytest.raises(ValueError, match="positive actuals"):
        fd.mape(actuals, np.ones(len(actuals)))


def test_sensitivity_mask_marks_publisher_computed_days() -> None:
    m = pd.Series(fd.sensitivity_mask(READY).to_numpy(), index=READY.date)
    assert m.dtype == bool and len(m) == len(READY)
    assert m.groupby(READY.split.to_numpy()).sum().to_dict() == {"test": 9, "train": 20, "validation": 0}
    # 2024-11-30: 36.7% of the total is publisher-computed; it taints that day and the next day's lag_1
    assert m["2024-11-30"] and m["2024-12-01"] and not m["2024-12-02"]

def test_metrics_reject_shape_and_date_mismatches():
    for metric in (fd.mae, fd.rmse, fd.mape, fd.wape):
        with pytest.raises(ValueError, match="vectors"):
            metric([100, 200], [[10], [20]])
        with pytest.raises(ValueError, match="index"):
            metric(pd.Series([10, 20], index=[0, 1]), pd.Series([20, 10], index=[1, 0]))
    assert fd.evaluate([10], [11], reference=[10])["skill_vs_reference_pct"] is None
