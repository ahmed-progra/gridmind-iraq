"""Phase 09: every delivered column is documented, and DATA_DICTIONARY.md matches the files."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import data_dictionary as dd  # noqa: E402

TEXT, TABLE = dd.build()


def test_every_column_documented() -> None:
    assert len(TABLE) == sum(len(s["columns"]) for s in dd.DATASETS.values())
    fields = ["unit", "description", "missing_means", "source", "transformation"]
    assert TABLE[fields].fillna("").ne("").all().all()


def test_committed_dictionary_is_current() -> None:
    if dd.load("ett_hourly") is None:
        pytest.skip("ett_hourly.csv is local only and not built yet: run src/data_pipeline.py first")
    assert dd.MD.read_text(encoding="utf-8") == TEXT, "run: python src/data_dictionary.py"
