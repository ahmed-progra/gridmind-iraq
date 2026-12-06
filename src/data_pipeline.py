r"""GridMind Iraq - Phase 10 data pipeline: raw files -> every validated, documented output, in one command.

Run from the workspace root (no -I: it imports the sibling modules in src/):
    .venv\Scripts\python src\data_pipeline.py                  # all steps, from the raw files
    .venv\Scripts\python src\data_pipeline.py --from features  # re-run from one step onward
    .venv\Scripts\python src\data_pipeline.py --list           # show the steps
Exit code 0 = every step ran and every validation rule passed; 1 = stopped (the log says where and why).
The last run's log is kept in logs/pipeline.log.

As a library (PERSON 03):
    from data_pipeline import run_pipeline, load
    run_pipeline()                     # or run_pipeline("validate")
    df = load("forecasting_ready")     # any dataset name in DATA_SCHEMA.md, dates parsed

Each step is a plain function in its own module (data_cleaning, feature_engineering,
forecasting_dataset, generate_sensor_data, data_validation, data_dictionary); this file
only checks the inputs, runs the steps in order, stops at the first problem and records
a SHA-256 manifest of the outputs (the dataset version).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import time
from pathlib import Path

import pandas as pd

from catalog import STATION_FILE

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFESTS = [RAW / "raw_manifest.csv", RAW / "download_manifest.csv"]
OUTPUT_MANIFEST = ROOT / "data" / "output_manifest.csv"
LOG = ROOT / "logs" / "pipeline.log"
RAW_INPUTS = [  # raw files the steps read (paths relative to data/raw, as in the manifests)
    "electricity/erbil_household_daily.csv", "electricity/erbil_sample_daily.csv", "electricity/eshed_household_profiles.csv",
    "weather/open_meteo_era5_land_erbil_daily_2020-01-01_2025-06-17.json", "weather/weather_Erbil.csv",
    *[STATION_FILE.format(year=y).removeprefix("data/raw/") for y in range(2020, 2026)], "equipment/ETTh1.csv", "equipment/ETTh2.csv"]
CONFIG_INPUTS = [  # decisions taken in earlier analysis phases, read as configuration
    "reports/phase02/eshed_to_erbil_mapping.csv",  # which ESHED home is which Erbil home
    "reports/phase05/feature_dictionary.csv",      # which features are retained
    "reports/phase06/sensor_schema.json"]          # sensor columns and allowed values
OUTPUT_FILES = ["data/data_dictionary.csv", "DATA_DICTIONARY.md",
                "reports/phase08/validation_results.csv", "reports/phase08/data_quality_report.json"]
OUTPUTS = ["data/processed", "data/synthetic", *OUTPUT_FILES]
log = logging.getLogger("pipeline")


class PipelineError(RuntimeError):
    """The pipeline cannot continue; the message says what to fix."""


def sha256(path: Path) -> str:
    """SHA-256 of the raw bytes (the convention of the raw manifests)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def content_digest(path: Path) -> str:
    """SHA-256 with CRLF read as LF, so the same output built on Windows and Linux gets the same version."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest_hashes() -> dict[str, str]:
    out = {}
    for m in MANIFESTS:
        out.update(pd.read_csv(m, encoding="utf-8-sig").set_index("path").sha256.to_dict())
    return out


# ---- steps (modules are imported inside each step: the validator reads files that earlier steps write) ----
def check_inputs(expected: dict[str, str] | None = None) -> int:
    """Required inputs exist, and every raw file present still has the SHA-256 recorded when it was obtained."""
    expected = manifest_hashes() if expected is None else expected
    problems = [f"missing required input: data/raw/{p}" for p in RAW_INPUTS if not (RAW / p).exists()]
    problems += [f"required input not in any raw manifest: data/raw/{p}" for p in RAW_INPUTS if p not in expected]
    problems += [f"missing configuration input: {p}" for p in CONFIG_INPUTS if not (ROOT / p).exists()]
    present = [p for p in expected if (RAW / p).exists()]
    problems += [f"SHA-256 mismatch (raw file changed): data/raw/{p}" for p in present if sha256(RAW / p) != expected[p]]
    if problems:
        raise PipelineError("raw inputs are not usable:\n  " + "\n  ".join(problems) +
                            "\n  restore the files from the original data package (scripts/snapshot_raw_data.py) or, if the upstream"
                            " bytes are unchanged, re-download them (scripts/download_external.py)")
    log.info("%d raw files match their recorded SHA-256; all %d required inputs present", len(present), len(RAW_INPUTS) + len(CONFIG_INPUTS))
    return len(present)


def clean() -> None:
    import data_cleaning
    data_cleaning.run()


def features() -> None:
    import feature_engineering
    feature_engineering.run()


def forecasting() -> None:
    import forecasting_dataset
    forecasting_dataset.run()


def sensors() -> None:
    import generate_sensor_data
    generate_sensor_data.run()  # the documented default run: 10 assets, 2024, seed 42


def validate() -> None:
    import data_validation
    res = data_validation.report()
    failed = int(res.passed.eq(False).sum())
    if failed:
        raise PipelineError(f"{failed} of {len(res)} validation checks failed (details above and in "
                            f"{data_validation.REPORT.relative_to(ROOT).as_posix()}); outputs must not be used")
    log.info("%d validation checks passed, %d skipped", int(res.passed.eq(True).sum()), int(res.passed.isna().sum()))


def dictionary() -> None:
    import data_dictionary
    data_dictionary.run()


def manifest() -> pd.DataFrame:
    """Write data/output_manifest.csv (the dataset version) and log what changed since the previous one."""
    from data_validation import DATASETS
    required = [spec["path"] for spec in DATASETS.values() if "optional" not in spec]
    required.extend(["data/processed/cleaning_log.json", "data/processed/forecasting/forecasting_schema.json",
                     "data/processed/forecasting/temporal_split_config.json", "data/synthetic/sensors/generation_metadata.json",
                     *OUTPUT_FILES])
    missing = [path for path in required if not (ROOT / path).is_file()]
    if missing:
        raise PipelineError(f"missing required outputs: {', '.join(missing)}")
    files = sorted(f for o in OUTPUTS for f in ((ROOT / o).rglob("*") if (ROOT / o).is_dir() else [ROOT / o]) if f.is_file())
    new = pd.DataFrame({"path": [f.relative_to(ROOT).as_posix() for f in files], "sha256": [content_digest(f) for f in files]})
    if OUTPUT_MANIFEST.exists():
        old = pd.read_csv(OUTPUT_MANIFEST).set_index("path").sha256
        changed = [p for p, h in zip(new.path, new.sha256) if old.get(p) != h]
        removed = sorted(set(old.index) - set(new.path))
        log.info("outputs vs previous version: %d identical, %d new or changed, %d removed",
                 len(new) - len(changed), len(changed), len(removed))
        for p in changed + removed:
            log.info("  %s %s", "removed" if p in removed else "changed", p)
    new.to_csv(OUTPUT_MANIFEST, index=False)
    log.info("recorded %d outputs in %s", len(new), OUTPUT_MANIFEST.relative_to(ROOT).as_posix())
    return new


STEPS = {  # executed in this order
    "inputs": (check_inputs, "check raw inputs exist and still match their SHA-256 manifests"),
    "clean": (clean, "load raw files, add QA flags, use local days, join consumption with weather"),
    "features": (features, "lag, rolling, calendar and weather features (days <= t-1 only)"),
    "forecasting": (forecasting, "forecasting-ready table, temporal split config, schema"),
    "sensors": (sensors, "synthetic transformer sensors + local real ETT file"),
    "validate": (validate, "run every validation rule; stop if any fails"),
    "dictionary": (dictionary, "regenerate DATA_DICTIONARY.md and data/data_dictionary.csv"),
    "manifest": (manifest, "record the SHA-256 of every output and report what changed"),
}


def _mark_unvalidated() -> None:
    """Set overall_pass to false until the validate step rewrites the report."""
    from data_validation import QUALITY
    if QUALITY.exists():
        summary = json.loads(QUALITY.read_text(encoding="utf-8"))
        summary["overall_pass"] = False
        QUALITY.write_text(json.dumps(summary, indent=1), encoding="utf-8")


def run_pipeline(start: str = "inputs") -> None:
    """Run the steps from `start` to the end; raises PipelineError at the first problem."""
    if start not in STEPS:
        raise PipelineError(f"unknown step {start!r}; steps are: {', '.join(STEPS)}")
    names = list(STEPS)[list(STEPS).index(start):]
    if "validate" not in names:  # dictionary/manifest must never record unvalidated outputs
        names.insert(0, "validate")
    elif names.index("validate") > 0:  # outputs are about to change: the old green badge no longer applies
        _mark_unvalidated()
    t0 = time.perf_counter()
    for name in names:
        fn, what = STEPS[name]
        log.info("[%s] %s", name, what)
        t = time.perf_counter()
        try:
            fn()
        except Exception as e:
            detail = str(e) if isinstance(e, PipelineError) else f"{type(e).__name__}: {e}"
            raise PipelineError(f"step '{name}' failed - {detail}") from e
        log.info("[%s] done in %.1f s", name, time.perf_counter() - t)
    log.info("pipeline finished: %d steps in %.1f s", len(names), time.perf_counter() - t0)


def load(name: str) -> pd.DataFrame:
    """A delivered dataset by name (see DATA_SCHEMA.md), with its date/time column parsed."""
    import catalog
    if name not in catalog.DATASETS:
        raise PipelineError(f"unknown dataset {name!r}; datasets are: {', '.join(catalog.DATASETS)}")
    if not catalog.path(name, ROOT).exists():
        raise PipelineError(f"{catalog.DATASETS[name][0]} does not exist: run the pipeline first")
    return catalog.load(name, ROOT)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Rebuild every GridMind Iraq data output from the raw files.")
    ap.add_argument("--from", dest="start", default="inputs", choices=list(STEPS), help="first step to run (default: all)")
    ap.add_argument("--list", action="store_true", help="list the steps and exit")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(f"{n:12} {what}" for n, (_, what) in STEPS.items()))
        return 0
    LOG.parent.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-5s %(name)-11s %(message)s", datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(), logging.FileHandler(LOG, mode="w", encoding="utf-8")], force=True)
    try:
        run_pipeline(a.start)
    except PipelineError as e:
        cause = e.__cause__
        log.error("STOPPED: %s", e, exc_info=None if cause is None or isinstance(cause, PipelineError) else cause)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
