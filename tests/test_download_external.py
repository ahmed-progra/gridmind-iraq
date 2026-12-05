"""Restoring an archived source must preserve the original pin, including on failure."""
import csv
import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import download_external as downloads


@pytest.mark.parametrize("remote_bytes", [b"original", b"revised upstream"])
def test_restore_preserves_manifest_and_checks_hash(tmp_path, monkeypatch, remote_bytes):
    manifest = tmp_path / "download_manifest.csv"
    rel = "weather/example.csv"
    source = (rel, "https://example.invalid/archive", "raw", "measured", "station", "sample", "")
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=downloads.FIELDS)
        writer.writeheader()
        writer.writerow({"path": rel, "sha256": hashlib.sha256(b"original").hexdigest()})
    original = manifest.read_bytes()
    monkeypatch.setattr(downloads, "MANIFEST", manifest)
    monkeypatch.setattr(downloads, "RAW", tmp_path)
    monkeypatch.setattr(downloads, "FILES", [source])
    monkeypatch.setattr(downloads, "fetch", lambda url, path: path.write_bytes(remote_bytes))
    if remote_bytes == b"original":
        assert downloads.main() == 0
        assert (tmp_path / rel).read_bytes() == b"original"
    else:
        assert downloads.main() == 1
        assert not (tmp_path / rel).exists()
    assert manifest.read_bytes() == original


def test_network_protocol_error_is_reported_not_raised(tmp_path, monkeypatch):
    import http.client
    monkeypatch.setattr(downloads, "MANIFEST", tmp_path / "download_manifest.csv")
    monkeypatch.setattr(downloads, "RAW", tmp_path)
    monkeypatch.setattr(downloads, "FILES", [("weather/x.csv", "https://example.invalid", "raw", "measured", "s", "l", "")])

    def broken(url, path):
        raise http.client.IncompleteRead(b"")
    monkeypatch.setattr(downloads, "fetch", broken)
    assert downloads.main() == 1
    assert not (tmp_path / "weather/x.csv").exists()


def test_snapshot_refuses_a_source_that_differs_from_the_recorded_hash(tmp_path, monkeypatch):
    import snapshot_raw_data as snap
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.csv").write_text("x\n1\n", encoding="utf-8")
    manifest = tmp_path / "raw_manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=snap.FIELDS)
        writer.writeheader()
        writer.writerow({"path": "electricity/a.csv", "sha256": "0" * 64})
    original = manifest.read_bytes()
    monkeypatch.setattr(snap, "MANIFEST", manifest)
    monkeypatch.setattr(snap, "RAW", tmp_path / "raw")
    monkeypatch.setattr(snap, "FILES", [("a.csv", "electricity/a.csv", "raw", "measured", "s", "l")])
    assert snap.snapshot(tmp_path / "pkg") == 1
    assert manifest.read_bytes() == original
    assert not (tmp_path / "raw/electricity/a.csv").exists()
