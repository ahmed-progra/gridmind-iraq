"""Audit Erbil airport temperature coverage on the delivered local calendar days."""
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    weather = pd.read_csv(
        ROOT / "data/processed/weather/clean_weather.csv",
        usecols=["date", "ghcnh_reports", "qa_ghcnh_full_day"], parse_dates=["date"],
    ).set_index("date")
    observations = pd.concat(
        pd.read_csv(
            ROOT / f"data/raw/weather/ghcnh_IZI0000ORER_{year}.psv",
            sep="|", usecols=["DATE", "temperature", "temperature_Quality_Code"],
        )
        for year in range(weather.index.min().year, weather.index.max().year + 1)
    )
    local = pd.to_datetime(observations["DATE"], utc=True).dt.tz_convert("Asia/Baghdad").dt.tz_localize(None)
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
