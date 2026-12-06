"""Raw data must never change.

1. Every file in data/raw/raw_manifest.csv and download_manifest.csv still has
   its recorded SHA-256.
2. The Erbil files shared with the team prototype are byte-identical to the
   hashes the prototype pins in its data/manifest.json. Runs when GRIDMIND_DATA
   points at the prototype's data folder (the same variable the prototype uses).
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
# raw paths that .gitignore keeps out of git (large originals, licence-restricted statistics)
LOCAL_ONLY = [line.strip().removeprefix("data/raw/") for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
              if line.strip().startswith("data/raw/")]
MANIFEST = []
for name in ("raw_manifest.csv", "download_manifest.csv"):  # snapshot + external downloads
    if (RAW / name).exists():
        with (RAW / name).open(encoding="utf-8", newline="") as f:
            MANIFEST += list(csv.DictReader(f))
SHARED_WITH_PROTOTYPE = {"erbil_household_daily.csv", "erbil_sample_daily.csv",
                         "erbil_station_daily.csv", "erbil_station_quality_flags.csv"}


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@pytest.mark.parametrize("row", MANIFEST, ids=[row["path"] for row in MANIFEST])
def test_raw_file_unchanged(row: dict[str, str]) -> None:
    path = RAW / row["path"]
    if not path.exists() and any(row["path"].startswith(p) for p in LOCAL_ONLY):
        pytest.skip("kept out of git (size or licence); only restorable from the original data package (scripts/snapshot_raw_data.py) or, if upstream bytes are unchanged, scripts/download_external.py")
    assert sha256(path) == row["sha256"], f"{row['path']} changed - raw data must stay byte-identical"


def test_matches_prototype_pins() -> None:
    data_dir = os.environ.get("GRIDMIND_DATA")
    if not data_dir:
        pytest.skip("set GRIDMIND_DATA to the prototype's data folder to run this check")
    pinned = json.loads((Path(data_dir) / "manifest.json").read_text(encoding="utf-8"))
    ours = {Path(row["path"]).name: row["sha256"] for row in MANIFEST}
    assert SHARED_WITH_PROTOTYPE <= set(pinned) & set(ours)
    for name in sorted(SHARED_WITH_PROTOTYPE):
        assert ours[name] == pinned[name], f"{name} differs from the bytes the prototype pins"
