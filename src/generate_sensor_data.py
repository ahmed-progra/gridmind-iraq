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
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
OUT = ROOT / "data" / "synthetic" / "sensors"
VERSION = "1.0"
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
    "voltage_noise_sd": (2.0, "V", "ASSUMED"), "frequency_noise_sd": (0.03, "Hz", "ASSUMED"), "temp_sensor_noise_sd": (0.5, "degC", "ASSUMED"),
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
    "frequency_deviation": (1, 3, "grid frequency away from 50 Hz"),
    "multi": (2, 6, "load surge with temperature spike and voltage sag together"),
}
SEVERITY = {1: "low", 2: "medium", 3: "high"}


def erbil_ambient(start: str, end: str) -> pd.Series:
    """Real hourly Erbil airport temperature (GHCNh, UTC -> UTC+3); gaps <= 6 h interpolated."""
    years = range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1)
    gh = pd.concat(pd.read_csv(RAW / f"weather/ghcnh_IZI0000ORER_{y}.psv", sep="|", usecols=["DATE", "temperature"],
                               low_memory=False) for y in years)
    t = pd.to_numeric(gh.temperature, errors="coerce")
    hourly = t.groupby((pd.to_datetime(gh.DATE) + pd.Timedelta(hours=3)).dt.floor("h")).mean()
    idx = pd.date_range(start, pd.Timestamp(end) + pd.Timedelta(hours=23), freq="h")
    amb = hourly.reindex(idx).interpolate(limit=6, limit_area="inside")
    # longer gaps: same hour on neighbouring days (documented fallback)
    amb = amb.fillna(amb.groupby(amb.index.hour).transform(lambda s: s.rolling(7, min_periods=1, center=True).mean()))
    return amb.ffill().bfill()


def daily_load_factor(idx: pd.DatetimeIndex) -> pd.Series:
    """Real Erbil daily consumption pattern, normalised to mean 1 over the period."""
    d = pd.read_csv(PROC / "electricity/clean_consumption.csv", parse_dates=["date"]).set_index("date").total_kwh
    days = idx.normalize()
    f = d.reindex(days.unique()).interpolate().ffill().bfill()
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


def schedule(n_hours: int, n_events: int, rng: np.random.Generator) -> list[tuple[str, int, int, int]]:
    """Non-overlapping (type, start, length, severity) events."""
    taken, events = np.zeros(n_hours, bool), []
    types = list(ANOMALIES)
    for _ in range(n_events * 20):
        if len(events) == n_events:
            break
        kind = types[rng.integers(len(types))]
        lo, hi, _ = ANOMALIES[kind]
        length = int(rng.integers(lo, hi + 1))
        start = int(rng.integers(24, n_hours - length - 1))
        if not taken[start - 12:start + length + 12].any():
            taken[start:start + length] = True
            events.append((kind, start, length, int(rng.integers(1, 4))))
    return events


def simulate_asset(asset: str, amb: pd.Series, factor: pd.Series, rng: np.random.Generator, n_events: int) -> pd.DataFrame:
    n = len(amb)
    rated_kw = P["rated_kva"] * P["power_factor"]
    mean_k = rng.uniform(*P["mean_loading_pu"])
    load = rated_kw * mean_k * factor.values * hourly_shape(amb.index.hour.values) * rng.lognormal(0, 0.08, n)
    events = schedule(n, n_events, rng)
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
    freq = P["nominal_frequency"] + rng.normal(0, P["frequency_noise_sd"], n) + f_add
    df = pd.DataFrame({
        "timestamp": amb.index, "asset_id": asset, "ambient_temp_c": amb.values.round(1),
        "oil_temp_c": oil.round(1), "hotspot_temp_c": hotspot.round(1), "load_kw": load.round(1),
        "loading_pu": k.round(3), "current_a": current.round(1), "voltage_v": voltage.round(1), "frequency_hz": freq.round(3),
        "anomaly_label": label, "anomaly_type": kind_col, "severity": sev_col,
        "anomaly_description": [ANOMALIES[t][2] if t != "none" else "normal operation" for t in kind_col],
    })
    dv, df_ = (df.voltage_v / P["lv_phase_voltage"] - 1).abs(), (df.frequency_hz - P["nominal_frequency"]).abs()
    L_ = LIMITS
    alarm = ((df.oil_temp_c > L_["oil_alarm_c"]) | (df.hotspot_temp_c > L_["hotspot_alarm_c"]) | (dv > L_["voltage_alarm_frac"])
             | (df_ > L_["freq_alarm_hz"]) | (df.loading_pu > L_["loading_alarm_pu"]))
    warn = ((df.oil_temp_c > L_["oil_warning_c"]) | (df.hotspot_temp_c > L_["hotspot_warning_c"]) | (dv > L_["voltage_warning_frac"])
            | (df_ > L_["freq_warning_hz"]) | (df.loading_pu > L_["loading_warning_pu"]))
    df.insert(10, "status", np.select([alarm, warn], ["alarm", "warning"], "normal"))
    df["is_synthetic"] = 1
    return df


def generate(assets: int = 10, start: str = "2024-01-01", end: str = "2024-12-31", seed: int = 42,
             events_per_asset: int = 15) -> tuple[pd.DataFrame, dict]:
    rng = np.random.default_rng(seed)
    amb = erbil_ambient(start, end)
    factor = daily_load_factor(amb.index)
    data = pd.concat([simulate_asset(f"TX-SYN-{i + 1:02d}", amb, factor, rng, events_per_asset) for i in range(assets)],
                     ignore_index=True)
    meta = {"generator": "src/generate_sensor_data.py", "version": VERSION, "seed": seed, "assets": assets,
            "start": start, "end": end, "events_per_asset": events_per_asset, "rows": len(data),
            "anomalous_rows": int(data.anomaly_label.sum()), "anomalous_share_pct": round(data.anomaly_label.mean() * 100, 2),
            "rows_by_anomaly_type": data.anomaly_type.value_counts().to_dict(),
            "events_by_type": data[data.anomaly_label == 1].groupby(["asset_id", "anomaly_type"])
            .apply(lambda g: (g.index.to_series().diff() != 1).sum()).groupby(level=1).sum().to_dict(),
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


def run(assets=10, start="2024-01-01", end="2024-12-31", seed=42, events_per_asset=15) -> None:
    """Write the synthetic sensor file + metadata, and the local-only real ETT file."""
    data, meta = generate(assets, start, end, seed, events_per_asset)
    OUT.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUT / "synthetic_sensor_data.csv", index=False)
    (OUT / "generation_metadata.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    log.info("synthetic: %d rows, %.2f%% anomalous -> %s", len(data), meta["anomalous_share_pct"], OUT.relative_to(ROOT).as_posix())
    ett = prepare_real_ett()
    (PROC / "equipment").mkdir(parents=True, exist_ok=True)
    ett.to_csv(PROC / "equipment/ett_hourly.csv", index=False)
    log.info("real ETT: %d rows -> data/processed/equipment/ett_hourly.csv (local only, CC BY-ND)", len(ett))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(message)s")
    ap = argparse.ArgumentParser(description="Generate synthetic transformer sensor data (and prepare real ETT).")
    ap.add_argument("--assets", type=int, default=10)
    ap.add_argument("--start", default="2024-01-01")
    ap.add_argument("--end", default="2024-12-31")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--events-per-asset", type=int, default=15)
    run(**vars(ap.parse_args()))
