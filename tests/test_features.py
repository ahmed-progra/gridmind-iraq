"""Phase 05: features use no future information."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from feature_engineering import FEATURES, TARGET, build_features  # noqa: E402

DAILY = pd.read_csv(ROOT / "data/processed/consumption_weather_daily.csv", parse_dates=["date"])


def test_truncation_does_not_change_past_features() -> None:
    """A feature that peeks at the future would change when later days are removed."""
    full = build_features(DAILY).set_index("date")
    cut = "2023-06-30"
    part = build_features(DAILY[DAILY.date <= cut]).set_index("date")
    cols = [c for c in FEATURES]
    pd.testing.assert_frame_equal(full.loc[:cut, cols], part[cols], check_dtype=False)


def test_target_derived_features_ignore_the_target_day() -> None:
    """Changing today's target must not change any of today's features."""
    day = pd.Timestamp("2023-03-15")
    bumped = DAILY.copy()
    bumped.loc[bumped.date == day, TARGET] += 10_000
    a = build_features(DAILY).set_index("date").loc[day, list(FEATURES)]
    b = build_features(bumped).set_index("date").loc[day, list(FEATURES)]
    assert np.allclose(a.astype(float), b.astype(float), equal_nan=True)


def test_no_quality_flags_and_known_splits() -> None:
    f = build_features(DAILY)
    assert not [c for c in f.columns if c.startswith("qa_")]
    assert f.groupby("split").size().to_dict() == {"test": 534, "train": 1096, "validation": 365}
    assert f.eval_exclude.sum() == 4
