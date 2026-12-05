r"""GridMind Iraq - Phase 06 equipment data for GridGuard AI.

1. prepare_real_ett(): the real ETT transformer series (2 transformers, China,
   hourly) in a standard long layout. CC BY-ND 4.0: this reshaped copy must not
   be shared, so data/processed/equipment/ is git-ignored.
2. generate(): SYNTHETIC hourly readings for Iraqi distribution transformers.
   Every row has is_synthetic=1 and a ground-truth anomaly label.
   Grounded in real inputs where they exist:
   - ambient temperature = real hourly Erbil airport observations (NOAA GHCNh)
   - daily load level    = real Erbil household consumption pattern (Phase 03)
   - oil temperature     = IEC 60076-7 exponential top-oil model
   - status thresholds   = limits verified in Phase 01 section 7
   Assumed parameters are listed in PARAMS with their source/status.
   This data supports controlled experiments only; it can never show real-world
   fault-detection performance.

Run from the workspace root:
    .venv\Scripts\python -I src\generate_sensor_data.py [--assets 10] [--start 2024-01-01]
        [--end 2024-12-31] [--seed 42] [--events-per-asset 15]
        [--anomaly-types temp_spike,voltage_abnormal] [--target-anomalous-pct 5] [--out FOLDER]
--anomaly-types limits which anomaly types are injected (default: all 7).
--target-anomalous-pct replaces --events-per-asset: events are added per asset until that share
of its hours is anomalous (the last event is shortened to fit, never below its type's minimum
length). The share actually generated is logged and stored as anomalous_share_pct in
generation_metadata.json. Use the same version, inputs, options and seed to replay a run.
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
OUT = ROOT / "data" / "synthetic" / "sensors"
VERSION = "1.1"
SOURCE_START, SOURCE_END = "2020-01-01", "2025-06-17"
log = logging.getLogger("sensors")

# name: (value, unit, source / verification status)
PARAMS = {
    "rated_kva": (250, "kVA", "ASSUMED typical Iraqi 11/0.416 kV distribution transformer (seen in a search snippet, not verified)"),
    "power_factor": (0.9, "-", "ASSUMED"),
    "lv_line_voltage": (400, "V", "IEC 60038 230/400 V (Wikipedia only, Phase 01 section 7)"),
    "lv_phase_voltage": (230, "V", "IEC 60038 230/400 V (Wikipedia only, Phase 01 section 7)"),
    "nominal_frequency": (50.0, "Hz", "Iraq grid nominal 50 Hz (stated; tolerance band not verified)"),
    "top_oil_rise_rated": (55.0, "K", "IEC 60076-7 typical ONAN distribution value, recalled - NOT verified against the standard"),
    "loss_ratio_R": (5.0, "-", "IEC 60076-7 typical ONAN value, recalled - NOT verified"),
    "oil_exponent_x": (0.8, "-", "IEC 60076-7 typical ONAN value, recalled - NOT verified"),
    "winding_exponent_y": (1.6, "-", "IEC 60076-7 typical ONAN value, recalled - NOT verified"),
    "hotspot_gradient_rated": (23.0, "K", "IEC 60076-7 typical ONAN value, recalled - NOT verified"),
    "oil_time_constant": (180.0, "min", "IEC 60076-7 typical ONAN value, recalled - NOT verified"),
    "mean_loading_pu": ((0.35, 0.6), "per unit", "ASSUMED range across assets"),
    "hourly_load_shape": ("evening peak ~20:00, morning bump ~08:00, night trough", "-", "ASSUMED residential profile (no hourly Erbil data exists)"),
    "voltage_noise_sd": (2.0, "V", "ASSUMED"),
    "shared_frequency_sd": (0.028, "Hz", "ASSUMED standard deviation of the common hourly frequency variation"),
    "frequency_noise_sd": (0.01, "Hz", "ASSUMED independent frequency measurement noise per asset"),
    "temp_sensor_noise_sd": (0.5, "degC", "ASSUMED"),
}
P = {k: v[0] for k, v in PARAMS.items()}
# Status thresholds: verified limits (Phase 01 section 7) - warning bands are ASSUMED.
LIMITS = {"oil_alarm_c": 105, "oil_warning_c": 95, "hotspot_alarm_c": 120, "hotspot_warning_c": 110,
          "voltage_alarm_frac": 0.10, "voltage_warning_frac": 0.05, "freq_alarm_hz": 0.5, "freq_warning_hz": 0.2,
          "loading_alarm_pu": 1.5, "loading_warning_pu": 1.0}
# anomaly type: (min_hours, max_hours, description)
ANOMALIES = {
    "temp_gradual": (72, 240, "oil temperature drifting upward over days (e.g. cooling degradation)"),
    "temp_spike": (1, 3, "sudden oil/hot-spot temperature jump"),
    "voltage_abnormal": (1, 6, "voltage sag or swell"),
    "current_abnormal": (1, 4, "phase current inconsistent with metered load (overcurrent / imbalance)"),
    "load_change": (6, 48, "unexpected surge or collapse of load"),
    "frequency_deviation": (1, 3, "local frequency channel offset from the common simulated grid signal"),
    "multi": (2, 6, "load surge with temperature spike and voltage sag together"),
}
SEVERITY = {1: "low", 2: "medium", 3: "high"}


def erbil_ambient(start: str, end: str) -> pd.Series:
    """Real hourly Erbil airport temperature (GHCNh, UTC -> UTC+3); gaps <= 6 h interpolated."""
    first_utc = pd.Timestamp(start) - pd.Timedelta(hours=3)
    years = range(max(first_utc.year, pd.Timestamp(SOURCE_START).year), pd.Timestamp(end).year + 1)
    gh = pd.concat(pd.read_csv(RAW / f"weather/ghcnh_IZI0000ORER_{y}.psv", sep="|", usecols=["DATE", "temperature"],
                               low_memory=False) for y in years)
    t = pd.to_numeric(gh.temperature, errors="coerce")
    hourly = t.groupby((pd.to_datetime(gh.DATE) + pd.Timedelta(hours=3)).dt.floor("h")).mean()
    idx = pd.date_range(start, pd.Timestamp(end) + pd.Timedelta(hours=23), freq="h")
    observed = hourly.reindex(idx)
    missing = observed.isna()
    gap_size = missing.groupby(missing.ne(missing.shift()).cumsum()).transform("sum")
    amb = observed.interpolate(limit_area="inside").mask(missing & gap_size.gt(6))
    # longer gaps: same hour on neighbouring days (documented fallback)
    amb = amb.fillna(amb.groupby(amb.index.hour).transform(lambda s: s.rolling(7, min_periods=1, center=True).mean()))
    amb = amb.ffill().bfill()
    if not np.isfinite(amb).all():
        raise ValueError("requested period has insufficient finite Erbil ambient temperature observations")
    return amb


def daily_load_factor(idx: pd.DatetimeIndex) -> pd.Series:
    """Real Erbil daily consumption pattern, normalised to mean 1 over the period."""
    d = pd.read_csv(PROC / "electricity/clean_consumption.csv", parse_dates=["date"]).set_index("date").total_kwh
    days = idx.normalize()
    f = d.reindex(days.unique())
    if not (np.isfinite(f) & f.gt(0)).all():
        raise ValueError("requested period needs a finite, positive Erbil consumption total for every day")
    return pd.Series((f / f.mean()).reindex(days).values, index=idx)


def hourly_shape(hours: np.ndarray) -> np.ndarray:
    s = 1 + 0.30 * np.cos(2 * np.pi * (hours - 20) / 24) + 0.12 * np.cos(2 * np.pi * (hours - 8) / 12)
    return s / s.mean()


def top_oil(ambient: np.ndarray, k: np.ndarray, extra_rise: np.ndarray | float = 0.0) -> np.ndarray:
    """IEC 60076-7 exponential top-oil model, explicit hourly steps.
    extra_rise (K) models lost cooling: it heats and decays with the oil time constant."""
    rise = P["top_oil_rise_rated"] * ((1 + P["loss_ratio_R"] * k ** 2) / (1 + P["loss_ratio_R"])) ** P["oil_exponent_x"]
    target, a = ambient + rise + extra_rise, 60 / P["oil_time_constant"]
    oil = np.empty_like(target)
    oil[0] = target[0]
    for i in range(1, len(target)):
        oil[i] = oil[i - 1] + a * (target[i] - oil[i - 1])
    return oil


def schedule(n_hours: int, n_events: int, rng: np.random.Generator, types: list[str] | None = None,
             target_hours: int | None = None) -> list[tuple[str, int, int, int]]:
    """Non-overlapping (type, start, length, severity) events drawn from `types` (default: all).

    Default: n_events events. With target_hours: events until that many hours are labelled; the last
    event is shortened to fit, but never below its type's minimum length, so types with long minimums
    (temp_gradual: 72 h) can end slightly below the target. A target that does not fit stops early.
    """
    taken, events, used = np.zeros(n_hours, bool), [], 0
    types = list(ANOMALIES) if types is None else list(types)
    # Keep the initial 24-hour warm-up and two trailing hours used by the delivered schedule.
    available = n_hours - 26
    types = [kind for kind in types if ANOMALIES[kind][0] <= available]
    if not types:
        return []
    shortest = min(ANOMALIES[k][0] for k in types)
    for _ in range(n_events * 20 if target_hours is None else 20_000):  # ponytail: rejection sampling, fine below ~40%
        if (len(events) == n_events) if target_hours is None else target_hours - used < shortest:
            break
        kind = types[rng.integers(len(types))]
        lo, hi, _ = ANOMALIES[kind]
        length = int(rng.integers(lo, min(hi, available) + 1))
        if target_hours is not None:
            if target_hours - used < lo:
                continue
            length = min(length, target_hours - used)
        start = int(rng.integers(24, n_hours - length - 1))
        if not taken[start - 12:start + length + 12].any():
            taken[start:start + length] = True
            events.append((kind, start, length, int(rng.integers(1, 4))))
            used += length
    return events


def simulate_asset(asset: str, amb: pd.Series, factor: pd.Series, rng: np.random.Generator, n_events: int,
                   types: list[str] | None = None, target_hours: int | None = None, *,
                   grid_frequency: np.ndarray | None = None, mean_k: float | None = None) -> pd.DataFrame:
    n = len(amb)
    rated_kw = P["rated_kva"] * P["power_factor"]
    if mean_k is None:
        mean_k = rng.uniform(*P["mean_loading_pu"])
    load = rated_kw * mean_k * factor.values * hourly_shape(amb.index.hour.values) * rng.lognormal(0, 0.08, n)
    events = schedule(n, n_events, rng, types, target_hours)
    label, kind_col, sev_col = np.zeros(n, int), np.full(n, "none", object), np.full(n, "none", object)
    temp_add, cooling_loss = np.zeros(n), np.zeros(n)  # direct jump vs heat through the thermal model
    v_mult, i_mult, f_add = np.ones(n), np.ones(n), np.zeros(n)
    for kind, s, L, m in events:
        sl = slice(s, s + L)
        label[sl], kind_col[sl], sev_col[sl] = 1, kind, SEVERITY[m]
        sign = rng.choice([-1, 1])
        if kind == "temp_gradual":
            cooling_loss[sl] += np.linspace(0, [10, 18, 26][m - 1], L)
        elif kind == "temp_spike":
            temp_add[sl] += [12, 20, 30][m - 1]
        elif kind == "voltage_abnormal":
            v_mult[sl] *= 1 + sign * [0.08, 0.12, 0.18][m - 1]
        elif kind == "current_abnormal":
            i_mult[sl] *= [1.3, 1.6, 2.0][m - 1]
        elif kind == "load_change":
            load[sl] *= [1.5, 1.9, 2.4][m - 1] if sign > 0 else [0.5, 0.3, 0.1][m - 1]
        elif kind == "frequency_deviation":
            f_add[sl] += sign * [0.3, 0.6, 1.0][m - 1]
        elif kind == "multi":
            load[sl] *= [1.4, 1.7, 2.0][m - 1]
            temp_add[sl] += [10, 16, 24][m - 1]
            v_mult[sl] *= 1 - [0.07, 0.11, 0.15][m - 1]
    k = load / rated_kw
    oil = top_oil(amb.values, k, cooling_loss) + temp_add + rng.normal(0, P["temp_sensor_noise_sd"], n)
    hotspot = oil + P["hotspot_gradient_rated"] * k ** P["winding_exponent_y"]
    current = load * 1000 / (np.sqrt(3) * P["lv_line_voltage"] * P["power_factor"]) * i_mult
    voltage = (P["lv_phase_voltage"] * (1 - 0.03 * k) + rng.normal(0, P["voltage_noise_sd"], n)) * v_mult
    if grid_frequency is None:
        grid_frequency = P["nominal_frequency"] + rng.normal(0, P["shared_frequency_sd"], n)
    freq = grid_frequency + rng.normal(0, P["frequency_noise_sd"], n) + f_add
    df = pd.DataFrame({
        "timestamp": amb.index, "asset_id": asset, "ambient_temp_c": amb.values.round(1),
        "oil_temp_c": oil.round(1), "hotspot_temp_c": hotspot.round(1), "load_kw": load.round(1),
        "loading_pu": k.round(3), "current_a": current.round(1), "voltage_v": voltage.round(1), "frequency_hz": freq.round(3),
        "anomaly_label": label, "anomaly_type": kind_col, "severity": sev_col,
        "anomaly_description": [ANOMALIES[t][2] if t != "none" else "normal operation" for t in kind_col],
    })
    df.insert(10, "status", threshold_status(df))
    df["is_synthetic"] = 1
    return df


def threshold_status(df: pd.DataFrame) -> np.ndarray:
    """Apply strict thresholds to the published readings at their recorded precision."""
    dv = (df.voltage_v - P["lv_phase_voltage"]).abs().round(1)
    dhz = (df.frequency_hz - P["nominal_frequency"]).abs().round(3)
    def exceeds(level):
        return (df.oil_temp_c.gt(LIMITS[f"oil_{level}_c"]) | df.hotspot_temp_c.gt(LIMITS[f"hotspot_{level}_c"])
                | dv.gt(P["lv_phase_voltage"] * LIMITS[f"voltage_{level}_frac"])
                | dhz.gt(LIMITS[f"freq_{level}_hz"]) | df.loading_pu.gt(LIMITS[f"loading_{level}_pu"]))
    return np.select([exceeds("alarm"), exceeds("warning")], ["alarm", "warning"], "normal")


def generate(assets: int = 10, start: str = "2024-01-01", end: str = "2024-12-31", seed: int = 42,
             events_per_asset: int = 15, anomaly_types: list[str] | None = None,
             target_anomalous_pct: float | None = None) -> tuple[pd.DataFrame, dict]:
    """Synthetic sensor data. anomaly_types: subset of ANOMALIES (default all). target_anomalous_pct:
    share of each asset's hours to label anomalous; replaces events_per_asset when given."""
    for key, value, minimum in (("assets", assets, 1), ("events_per_asset", events_per_asset, 0), ("seed", seed, 0)):
        if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < minimum:
            raise ValueError(f"{key} must be an integer >= {minimum}")
    try:
        first, last = pd.Timestamp(start), pd.Timestamp(end)
        valid = (pd.notna(first) and pd.notna(last) and first.tz is None and last.tz is None and first == first.normalize() and last == last.normalize()
                 and pd.Timestamp(SOURCE_START) <= first <= last <= pd.Timestamp(SOURCE_END))
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise ValueError(f"start and end must be ordered local dates within {SOURCE_START} through {SOURCE_END}")
    start, end = first.date().isoformat(), last.date().isoformat()
    if anomaly_types is not None and (not anomaly_types or set(anomaly_types) - set(ANOMALIES) or len(set(anomaly_types)) != len(anomaly_types)):
        raise ValueError(f"anomaly_types must be a non-empty subset of {list(ANOMALIES)}, got {anomaly_types}")
    if target_anomalous_pct is not None and (isinstance(target_anomalous_pct, bool)
            or not isinstance(target_anomalous_pct, (int, float, np.number)) or not 0 < target_anomalous_pct < 100):
        raise ValueError(f"target_anomalous_pct must be between 0 and 100, got {target_anomalous_pct}")
    rng = np.random.default_rng(seed)
    amb = erbil_ambient(start, end)
    factor = daily_load_factor(amb.index)
    target_hours = None if target_anomalous_pct is None else round(len(amb) * target_anomalous_pct / 100)
    # A separate random stream preserves event schedules when the shared grid signal changes.
    grid_rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(1)[0])
    grid = P["nominal_frequency"] + grid_rng.normal(0, P["shared_frequency_sd"], len(amb))
    frames, asset_metadata = [], {}
    for number in range(1, assets + 1):
        asset = f"TX-SYN-{number:02d}"
        mean_k = rng.uniform(*P["mean_loading_pu"])
        frames.append(simulate_asset(asset, amb, factor, rng, events_per_asset, anomaly_types, target_hours,
                                     grid_frequency=grid, mean_k=mean_k))
        asset_metadata[asset] = {"rated_kva": P["rated_kva"], "assumed_power_factor": P["power_factor"],
                                 "sampled_mean_loading_pu": mean_k, "is_synthetic": 1}
    data = pd.concat(frames, ignore_index=True)
    event_starts = data.anomaly_label.eq(1) & (
        data.asset_id.ne(data.asset_id.shift()) | data.anomaly_type.ne(data.anomaly_type.shift()))
    if target_hours is None:
        placed = event_starts.groupby(data.asset_id).sum()
        if (short := placed[placed < events_per_asset]).any():
            log.warning("only %s of %d requested events fit for %s (no free room left); metadata events_by_type has the placed totals",
                        "/".join(map(str, short.unique())), events_per_asset, ", ".join(short.index))
    meta = {"generator": "src/generate_sensor_data.py", "version": VERSION, "seed": seed, "assets": assets,
            "start": start, "end": end, "events_per_asset": events_per_asset if target_hours is None else None,
            "anomaly_types_requested": list(anomaly_types or ANOMALIES), "target_anomalous_pct": target_anomalous_pct,
            "rows": len(data),
            "anomalous_rows": int(data.anomaly_label.sum()), "anomalous_share_pct": round(data.anomaly_label.mean() * 100, 2),
            "rows_by_anomaly_type": data.anomaly_type.value_counts().to_dict(),
            "events_by_type": data.loc[event_starts, "anomaly_type"].value_counts().sort_index().to_dict(),
            "asset_metadata": asset_metadata,
            "asset_context": "Synthetic residential load profile driven by Erbil-area data. Site, coordinates, and maintenance history are unknown.",
            "frequency_model": "One common simulated grid signal per hour, independent local sensor noise, and asset-specific injected channel offsets.",
            "inputs": {"ambient_temp_c": "data/raw/weather/ghcnh_IZI0000ORER_YYYY.psv, temperature in degC; local hour mean and gap filling",
                       "load_profile": "data/processed/electricity/clean_consumption.csv, total_kwh, normalized by the requested period mean"},
            "schema": "reports/phase06/sensor_schema.json",
            "status_counts": data.status.value_counts().to_dict(),
            "status_by_label": pd.crosstab(data.anomaly_label, data.status).to_dict("index"),
            "parameters": {k: {"value": v[0], "unit": v[1], "source": v[2]} for k, v in PARAMS.items()},
            "status_limits": LIMITS, "anomaly_types": {k: v[2] for k, v in ANOMALIES.items()}}
    return data, meta


def prepare_real_ett() -> pd.DataFrame:
    frames = []
    for n in (1, 2):
        e = pd.read_csv(RAW / f"equipment/ETTh{n}.csv", parse_dates=["date"])
        frames.append(e.rename(columns={"date": "timestamp", "OT": "oil_temp_c", **{c: f"load_{c.lower()}" for c in
                                        ("HUFL", "HULL", "MUFL", "MULL", "LUFL", "LULL")}}).assign(asset_id=f"ETT-{n}"))
    ett = pd.concat(frames, ignore_index=True)
    ett["is_synthetic"], ett["source"] = 0, "ETDataset ETTh (China, CC BY-ND 4.0)"
    return ett[["timestamp", "asset_id", "oil_temp_c"] + [c for c in ett if c.startswith("load_")] + ["is_synthetic", "source"]]


def run(assets=10, start="2024-01-01", end="2024-12-31", seed=42, events_per_asset=15, anomaly_types=None,
        target_anomalous_pct=None, out=OUT) -> None:
    """Write the synthetic sensor file + metadata (to `out`), and the local-only real ETT file."""
    data, meta = generate(assets, start, end, seed, events_per_asset, anomaly_types, target_anomalous_pct)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    # Publish the large CSV only after the writer has closed it. Windows readers can
    # hold the previous release open during a rebuild.
    temp = NamedTemporaryFile(dir=out, prefix=".sensors-", suffix=".tmp", delete=False)
    temp.close()
    staged = Path(temp.name)
    try:
        data.to_csv(staged, index=False)
        staged.replace(out / "synthetic_sensor_data.csv")
    finally:
        staged.unlink(missing_ok=True)
    (out / "generation_metadata.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    log.info("synthetic: %d rows, %.2f%% anomalous (target: %s) -> %s", len(data), meta["anomalous_share_pct"],
             "none" if target_anomalous_pct is None else f"{target_anomalous_pct}%", out.as_posix())
    ett = prepare_real_ett()
    ett_path = PROC / "equipment/ett_hourly.csv" if out.resolve() == Path(OUT).resolve() else out / "ett_hourly.csv"
    ett_path.parent.mkdir(parents=True, exist_ok=True)
    ett.to_csv(ett_path, index=False)
    log.info("real ETT: %d rows -> %s (local only, CC BY-ND)", len(ett), ett_path.as_posix())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    ap = argparse.ArgumentParser(description="Generate synthetic transformer sensor data (and prepare real ETT).")
    ap.add_argument("--assets", type=int, default=10)
    ap.add_argument("--start", default="2024-01-01")
    ap.add_argument("--end", default="2024-12-31")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--events-per-asset", type=int, default=15)
    ap.add_argument("--anomaly-types", type=lambda s: s.split(","), default=None,
                    help=f"comma-separated subset of: {','.join(ANOMALIES)} (default: all)")
    ap.add_argument("--target-anomalous-pct", type=float, default=None,
                    help="share of hours to make anomalous, e.g. 5; replaces --events-per-asset")
    ap.add_argument("--out", default=OUT, help="folder for the synthetic files (default: the delivered data/synthetic/sensors)")
    run(**vars(ap.parse_args()))
