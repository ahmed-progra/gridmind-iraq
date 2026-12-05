r"""Download the external datasets selected in Phase 01 into data/raw/ and record
them in data/raw/download_manifest.csv (URL, SHA-256, size, licence, access time).

Usage, from the workspace root:
    .venv\Scripts\python -I scripts\download_external.py

Re-running is safe: files already downloaded are skipped. A file whose bytes no
longer match its manifest hash stops the run instead of being overwritten.
Files over ~50 MB go to data/raw/source_files/ (kept out of git, locked by hash).
"""
from __future__ import annotations

import csv
import hashlib
import http.client
import logging
import sys
from tempfile import NamedTemporaryFile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "download_manifest.csv"
FIELDS = ["path", "domain", "kind", "nature", "source", "licence", "url", "sha256", "bytes", "accessed_utc"]
log = logging.getLogger("download")

OPEN_METEO = ("https://archive-api.open-meteo.com/v1/archive?latitude=36.19&longitude=44.01"
              "&start_date=2020-01-01&end_date=2025-06-17&daily=temperature_2m_max,temperature_2m_min,"
              "temperature_2m_mean,relative_humidity_2m_mean,relative_humidity_2m_max,relative_humidity_2m_min,"
              "dew_point_2m_mean&timezone=Asia%2FBaghdad&models=era5_land")
GHCNH = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year/{y}/psv/GHCNh_IZI0000ORER_{y}.psv"
ETT = "https://raw.githubusercontent.com/zhouhaoyi/ETDataset/main/ETT-small/{n}.csv"
SEWA = "https://data.mendeley.com/public-files/datasets/4rjc87zrd3/files/af9a2bce-89f3-44f2-ad37-0692efde0525/file_downloaded"

# (destination under data/raw, url, kind, nature, source, licence, publisher sha256 or "")
FILES = [
    ("weather/open_meteo_era5_land_erbil_daily_2020-01-01_2025-06-17.json", OPEN_METEO, "original_source", "modelled",
     "Open-Meteo Historical Weather API, ECMWF ERA5-Land (models=era5_land), Erbil 36.19N 44.01E, Asia/Baghdad days",
     "CC BY 4.0 (Open-Meteo; attribution link required); free API non-commercial", ""),
    *[(f"weather/ghcnh_IZI0000ORER_{y}.psv", GHCNH.format(y=y), "original_source", "measured",
       "NOAA NCEI GHCNh v1, station IZI0000ORER ERBIL INTL (DOI 10.25921/jp3d-3v19)",
       "CC0-1.0 per AWS Open Data registry; NOAA requests attribution", "") for y in range(2020, 2026)],
    *[(f"equipment/{n}.csv", ETT.format(n=n), "original_source", "measured",
       "ETDataset (Zhou et al., Informer, AAAI 2021), github.com/zhouhaoyi/ETDataset",
       "CC BY-ND 4.0 (no modified copies may be shared)", "") for n in ("ETTh1", "ETTh2", "ETTm1", "ETTm2")],
    ("electricity/sewa_demand_2020_2021_checked.xlsx", SEWA, "original_source", "measured",
     "SEWA Electricity Demand Forecasting 2020-2021, Mendeley Data 4rjc87zrd3 v2 (Sharjah, UAE; not Iraq)",
     "CC BY 4.0", "10a0abc1f6756debd826dd242cb5cef010bff13f05799eee8d911b1d91791e61"),
    ("source_files/eia930_ERCO.xlsx", "https://www.eia.gov/electricity/gridmonitor/knownissues/xls/ERCO.xlsx",
     "original_source", "official", "U.S. EIA Hourly Electric Grid Monitor (EIA-930), balancing authority ERCOT (Texas; not Iraq)",
     "U.S. public domain; EIA asks for acknowledgement", ""),
    ("source_files/ember_generation_yearly_global.csv",
     "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv",
     "original_source", "compilation", "Ember yearly electricity data (all countries; Iraq rows used)", "CC BY 4.0", ""),
]


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "gridmind-data-pipeline/1.0"})
    with urllib.request.urlopen(req, timeout=300) as resp, dest.open("wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    previous = {}
    if MANIFEST.exists():
        with MANIFEST.open(encoding="utf-8-sig", newline="") as f:
            previous = {r["path"]: r for r in csv.DictReader(f)}
    rows = dict(previous)
    errors = []
    for rel, url, kind, nature, source, licence, expected in FILES:
        dest, old = RAW / rel, previous.get(rel)
        pins = {h for h in (expected, old["sha256"] if old else None) if h}
        if dest.exists():
            if not old or pins != {sha256(dest)}:
                errors.append(f"{rel}: untracked or changed existing file; original preserved")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            with NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
                staged = Path(temp.name)
            try:
                fetch(url, staged)
                digest = sha256(staged)
                if pins and pins != {digest}:
                    raise ValueError("download differs from the pinned bytes")
                # Exclusive creation keeps any file another process has just restored.
                dest.hardlink_to(staged)
                if not old:
                    rows[rel] = {"path": rel, "domain": rel.split("/")[0], "kind": kind, "nature": nature,
                                 "source": source, "licence": licence, "url": url, "sha256": digest,
                                 "bytes": dest.stat().st_size,
                                 "accessed_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
            finally:
                staged.unlink(missing_ok=True)
        except (OSError, ValueError, http.client.HTTPException) as exc:
            errors.append(f"{rel}: {exc}")
    if rows != previous:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=MANIFEST.parent,
                                delete=False) as temp:
            staged_manifest = Path(temp.name)
            writer = csv.DictWriter(temp, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows.values())
        try:
            staged_manifest.replace(MANIFEST)
        finally:
            staged_manifest.unlink(missing_ok=True)
    for message in errors:
        log.error(message)
    log.info("%d files recorded; %d problem(s)", len(rows), len(errors))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
