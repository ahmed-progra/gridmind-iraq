"""Phase 10: the pipeline checks its inputs, stops loudly at the first problem, and versions its outputs."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import data_pipeline as dp  # noqa: E402


def test_raw_inputs_pass_and_problems_are_reported() -> None:
    good = dp.manifest_hashes()
    assert dp.check_inputs(good) >= len(dp.RAW_INPUTS)
    tampered = {**good, dp.RAW_INPUTS[0]: "0" * 64}
    with pytest.raises(dp.PipelineError, match="SHA-256 mismatch"):
        dp.check_inputs(tampered)
    unrecorded = {p: h for p, h in good.items() if p != dp.RAW_INPUTS[-1]}
    with pytest.raises(dp.PipelineError, match="not in any raw manifest"):
        dp.check_inputs(unrecorded)


def test_failures_stop_the_pipeline_with_the_step_name(monkeypatch) -> None:
    def boom():
        raise ValueError("bad value")
    monkeypatch.setitem(dp.STEPS, "manifest", (boom, "test"))
    with pytest.raises(dp.PipelineError, match="step 'manifest' failed - ValueError: bad value"):
        dp.run_pipeline("manifest")
    import data_validation
    monkeypatch.setattr(data_validation, "report", lambda: pd.DataFrame({"passed": [True, False]}))
    with pytest.raises(dp.PipelineError, match="1 of 2 validation checks failed"):
        dp.validate()
    with pytest.raises(dp.PipelineError, match="unknown step"):
        dp.run_pipeline("nope")
    assert dp.main(["--list"]) == 0


def test_outputs_on_disk_are_the_recorded_version() -> None:
    recorded = pd.read_csv(dp.OUTPUT_MANIFEST)
    for path, digest in zip(recorded.path, recorded.sha256):
        if (ROOT / path).exists():  # ett_hourly is local only
            assert dp.content_digest(ROOT / path) == digest, f"{path} differs from data/output_manifest.csv"


def test_version_hash_ignores_line_endings(tmp_path) -> None:
    (tmp_path / "a").write_bytes(b'{\n "x": 1\n}\n')
    (tmp_path / "b").write_bytes(b'{\r\n "x": 1\r\n}\r\n')
    assert dp.content_digest(tmp_path / "a") == dp.content_digest(tmp_path / "b")


def test_load_parses_time_and_rejects_unknown_names() -> None:
    df = dp.load("forecasting_ready")
    assert pd.api.types.is_datetime64_any_dtype(df.date) and len(df) == 1904
    with pytest.raises(dp.PipelineError, match="unknown dataset"):
        dp.load("nope")
