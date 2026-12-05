"""Audit Erbil airport temperature coverage on the delivered local calendar days."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd  # noqa: E402
from catalog import load, station  # noqa: E402


def main() -> None:
    weather = load("clean_weather", ROOT, usecols=["date", "ghcnh_reports", "qa_ghcnh_full_day"]).set_index("date")
    observations = station(["temperature", "temperature_Quality_Code"],
                           weather.index.min().year, weather.index.max().year, ROOT)
    local = observations["local"]
    has_temperature = pd.to_numeric(observations["temperature"], errors="coerce").notna()
    local_hours = local.dt.floor("h")
    report_hours = local_hours[has_temperature]
    quality = pd.to_numeric(observations["temperature_Quality_Code"], errors="coerce")
    qc1_hours = local_hours[has_temperature & quality.eq(1)]
    coverage = pd.DataFrame({
        "temperature_reports": report_hours.groupby(report_hours.dt.normalize()).size(),
        "observed_hours": report_hours.groupby(report_hours.dt.normalize()).nunique(),
        "qc1_observed_hours": qc1_hours.groupby(qc1_hours.dt.normalize()).nunique(),
    }).reindex(weather.index).fillna(0).astype(int)
    reports = coverage["temperature_reports"]
    if not reports.eq(weather["ghcnh_reports"]).all() or not reports.ge(18).eq(weather["qa_ghcnh_full_day"]).all():
        raise ValueError("Raw temperature reports disagree with the delivered daily count or coverage flag")
    coverage.to_csv(ROOT / "reports/phase12/airport_temperature_coverage.csv", lineterminator="\n")
    print(f"{len(coverage)} local days, {reports.eq(0).sum()} with no temperature reports")
    print(f"{reports.ge(18).sum()} days with 18+ reports, {coverage.observed_hours.ge(18).sum()} with 18+ distinct hours, "
          f"{coverage.qc1_observed_hours.ge(18).sum()} with 18+ distinct quality-code-1 hours")
    print(f"{coverage.qc1_observed_hours.eq(24).sum()} days with 24 distinct quality-code-1 hours")


if __name__ == "__main__":
    main()
