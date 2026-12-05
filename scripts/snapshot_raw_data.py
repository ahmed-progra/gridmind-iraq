r"""Snapshot GridMind Iraq raw data into data/raw/ and write a SHA-256 manifest.

Why: raw data must never change once analysis starts. Each file is copied (never
moved) from the earlier collection package, fingerprinted with SHA-256 and
recorded with its source, licence and provenance labels, so every later report
can prove it used exactly these bytes.

Usage, from the workspace root:
    .venv\Scripts\python -I scripts\snapshot_raw_data.py --source "<...>\Codex\2026-11-26\i-x20"

Re-running is safe: files identical to their source are skipped. If a raw copy's
bytes differ from its source, the run stops (exit code 1) instead of overwriting.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "raw_manifest.csv"
FIELDS = ["path", "domain", "kind", "nature", "source", "licence", "sha256", "bytes",
          "rows", "columns", "source_path", "copied_utc"]
log = logging.getLogger("snapshot")

# Provenance exactly as recorded by the earlier package (sources.csv,
# provenance.csv and the scripts that built each file). Phase 01 re-verifies it.
PKG = "outputs/GridMind_Expanded"
D, A = f"{PKG}/data", f"{PKG}/additional_data"
ERBIL = "Erbi-Red 2 v1, Jaf & Hamarash, Mendeley Data, DOI 10.17632/hppjx6bmw3.1"
ESHED = "ESHED-38 v2, Jaf & Hamarash, Mendeley Data, data.mendeley.com/datasets/dkts3x2yh5/2"
NASA = "NASA POWER daily point API (community RE)"
EIA = "U.S. EIA international data, electricity_annual.csv"
COSIT = "Iraq Statistics and GIS Authority (COSIT), cosit.gov.iq"
IEM = "Iraq Energy Monitor API (iraqem.com), citing MOE Annual Statistical Reports"
IOM = "IOM DTM Iraq Return Index rounds 3-23 (iraqdtm.iom.int)"
OIL = "Alsobhani, Alwash & Abdul Rahaim, IJIES 19(1) 2026, DOI 10.22266/ijies2026.0131.39, Table 3"
PRIOR = "earlier Codex session package (2026-11-27/29)"
CC_BY, CC_BY_SA, NR = "CC BY 4.0 (as recorded)", "CC BY-SA 4.0 (as recorded)", "not recorded"

# kind:   original_source | extract | derived | transcribed | prior_doc
# nature: measured | official | modelled | survey | compilation | unknown_origin | computed | documentation
FILES = [  # (source path under --source, destination under data/raw, kind, nature, source, licence)
    (f"{D}/erbil_household_daily.csv", "electricity/erbil_household_daily.csv", "extract", "measured", ERBIL, CC_BY),
    (f"{D}/erbil_sample_daily.csv", "electricity/erbil_sample_daily.csv", "derived", "measured",
     f"{ERBIL}; daily sum of the 130 homes", CC_BY),
    (f"{A}/eshed_daily.csv", "electricity/eshed_daily.csv", "extract", "measured", ESHED, CC_BY),
    (f"{A}/eshed_household_profiles.csv", "electricity/eshed_household_profiles.csv", "extract", "survey", ESHED, CC_BY),
    *[(f"{D}/weather_{city}.csv", f"weather/weather_{city}.csv", "extract", "modelled", NASA, NR)
      for city in ("Erbil", "Baghdad", "Basra", "Mosul")],
    (f"{D}/erbil_station_daily.csv", "weather/erbil_station_daily.csv", "derived", "unknown_origin",
     f"{ERBIL}; 19 embedded weather columns", CC_BY),
    (f"{D}/erbil_station_quality_flags.csv", "weather/erbil_station_quality_flags.csv", "derived", "computed", PRIOR, "n/a"),
    (f"{D}/transformer_oil_samples.csv", "equipment/transformer_oil_samples.csv", "transcribed", "unknown (prepared samples)", OIL, CC_BY_SA),
    (f"{D}/eia_iraq_electricity.csv", "statistics/eia_iraq_electricity.csv", "extract", "official", EIA, NR),
    (f"{D}/eia_national_trends.csv", "statistics/eia_national_trends.csv", "derived", "official", EIA, NR),
    (f"{A}/eia_federal_generation_2023.csv", "statistics/eia_federal_generation_2023.csv", "transcribed", "official",
     "U.S. EIA Iraq country analysis, Table 1", NR),
    (f"{D}/official_sector_indicators.csv", "statistics/official_sector_indicators.csv", "extract", "official", COSIT, NR),
    (f"{D}/official_table_index.csv", "statistics/official_table_index.csv", "derived", "documentation", COSIT, NR),
    (f"{D}/distribution_balances.csv", "statistics/distribution_balances.csv", "extract", "official", COSIT, NR),
    (f"{D}/gridmap_2022.csv", "statistics/gridmap_2022.csv", "derived", "official", COSIT, NR),
    (f"{D}/quarterly_generation_imports.csv", "statistics/quarterly_generation_imports.csv", "transcribed", "official",
     f"{COSIT}; 2025-Q1/Q3 national-accounts reports, Table 8", NR),
    (f"{A}/governorate_load_supply.csv", "statistics/governorate_load_supply.csv", "extract", "compilation", IEM, NR),
    (f"{A}/plant_generation.csv", "statistics/plant_generation.csv", "extract", "compilation", IEM, NR),
    (f"{A}/private_generators_2021.csv", "statistics/private_generators_2021.csv", "transcribed", "official",
     "Kurdistan Region Statistics Office (KRSO) PDF, Table 16; hand-typed, PDF not kept", NR),
    (f"{A}/location_electricity_survey.csv", "statistics/location_electricity_survey.csv", "extract", "survey", IOM, NR),
    (f"{A}/survey_rounds.csv", "statistics/survey_rounds.csv", "extract", "documentation", IOM, NR),
    (f"{A}/survey_codebooks.csv", "statistics/survey_codebooks.csv", "extract", "documentation", IOM, NR),
    (f"{A}/survey_by_governorate.csv", "statistics/survey_by_governorate.csv", "derived", "survey", IOM, NR),
    (f"{D}/iraq_governorates.geojson", "statistics/iraq_governorates.geojson", "extract", "compilation",
     "geoBoundaries simplified ADM1 (2022)", "CC0 1.0 (as recorded)"),
    (f"{D}/erbil_daily_with_weather.csv", "prior_session/erbil_daily_with_weather.csv", "derived", "computed",
     f"{PRIOR}; Erbil daily totals joined to NASA POWER", "n/a"),
    (f"{A}/household_overlap_audit.csv", "prior_session/household_overlap_audit.csv", "derived", "computed", PRIOR, "n/a"),
    (f"{A}/provenance.csv", "prior_session/provenance.csv", "prior_doc", "documentation", PRIOR, "n/a"),
    *[(f"{PKG}/{name}", f"prior_session/{name}", "prior_doc", "documentation", PRIOR, "n/a")
      for name in ("sources.csv", "inventory.csv", "expanded_inventory.json", "boundary_metadata.json",
                   "agent_dictionary.json", "expanded_agent_dictionary.json", "START_HERE.md", "VERIFICATION.md")],
    # Original downloads: large, kept out of git (see .gitignore), locked by hash here.
    ("work/erbil.xlsx", "source_files/erbil.xlsx", "original_source", "measured", ERBIL, CC_BY),
    ("work/expand/eshed_verified.xlsx", "source_files/eshed_verified.xlsx", "original_source", "measured", ESHED, CC_BY),
    ("work/audit/transformer_oil_samples.pdf", "source_files/transformer_oil_samples.pdf", "original_source", "unknown (prepared samples)",
     OIL, CC_BY_SA),
    *[(f"work/audit/quarterly_generation_imports2025-{q}.pdf", f"source_files/quarterly_generation_imports2025-{q}.pdf",
       "original_source", "official", f"{COSIT}; 2025-{q} national-accounts report", NR) for q in ("Q1", "Q3")],
]
WORKBOOKS = f"{PKG}/official_workbooks"  # 18 unmodified COSIT originals, listed at run time


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def csv_shape(path: Path) -> tuple[str, str]:
    """(data rows, columns) for a CSV file; blanks for any other file type."""
    if path.suffix != ".csv":
        return "", ""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        return str(sum(1 for _ in reader)), str(len(header))


def snapshot(source: Path) -> int:
    entries = FILES + [
        (f"{WORKBOOKS}/{p.name}", f"statistics/official_workbooks/{p.name}", "original_source", "official", COSIT, NR)
        for p in sorted((source / WORKBOOKS).glob("*.xlsx"))
    ]
    previous: dict[str, dict[str, str]] = {}
    if MANIFEST.exists():
        with MANIFEST.open(encoding="utf-8", newline="") as f:
            previous = {row["path"]: row for row in csv.DictReader(f)}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows, errors, copied = [], [], 0
    for src_rel, dest_rel, kind, nature, origin, licence in entries:
        src, dest = source / src_rel, RAW / dest_rel
        if not src.is_file():
            errors.append(f"missing in source package: {src_rel}")
            continue
        digest = sha256(src)
        pinned = previous.get(dest_rel, {}).get("sha256")
        if pinned and pinned != digest:  # the manifest is the lock: a different source package must not replace it
            errors.append(f"{src_rel}: source differs from the recorded SHA-256 - refusing to re-lock")
            continue
        if dest.exists():
            if sha256(dest) != digest:
                errors.append(f"{dest_rel}: raw copy differs from its source - refusing to overwrite")
                continue
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            if sha256(dest) != digest:
                errors.append(f"{dest_rel}: copy does not match its source")
                continue
            copied += 1
            log.info("copied  %s", dest_rel)
        n_rows, n_cols = csv_shape(dest)
        rows.append({
            "path": dest_rel, "domain": dest_rel.split("/")[0], "kind": kind, "nature": nature,
            "source": origin, "licence": licence, "sha256": digest, "bytes": dest.stat().st_size,
            "rows": n_rows, "columns": n_cols, "source_path": f"{source.name}/{src_rel}",
            "copied_utc": previous.get(dest_rel, {}).get("copied_utc") or now,
        })
    if errors:
        for message in errors:
            log.error(message)
        log.error("manifest NOT written: fix the %d problem(s) above", len(errors))
        return 1
    with MANIFEST.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    log.info("%d files: %d copied, %d already identical -> %s",
             len(rows), copied, len(rows) - copied, MANIFEST.relative_to(ROOT).as_posix())
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Snapshot GridMind Iraq raw data with a SHA-256 manifest.")
    parser.add_argument("--source", required=True, type=Path,
                        help="the earlier data package folder (the one containing outputs/ and work/)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    return snapshot(args.source.resolve())


if __name__ == "__main__":
    sys.exit(main())
