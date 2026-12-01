# Phase 06 — Synthetic Sensor Data Documentation

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Generator:** [`src/generate_sensor_data.py`](../../src/generate_sensor_data.py) (version 1.0) ·
**Tests:** [`tests/test_sensor_data.py`](../../tests/test_sensor_data.py) ·
**Output:** `data/synthetic/sensors/synthetic_sensor_data.csv` + `generation_metadata.json` ·
**Schema:** [sensor_schema.json](sensor_schema.json)

> **This is synthetic data.** It is for building and demonstrating GridGuard AI
> under controlled conditions. It is not a measurement of any real transformer,
> and results on it can never be presented as real-world fault-detection
> performance. Every row has `is_synthetic = 1`.

## 1. Phase status

**Completed.** Real ETT data prepared (local only, licence), synthetic data
generated and documented, 4 tests passing (reproducibility, labels, physical
plausibility, real-data layout).

## 2. How to regenerate

```powershell
.venv\Scripts\python -I src\generate_sensor_data.py --assets 10 --start 2024-01-01 --end 2024-12-31 --seed 42 --events-per-asset 15
```

All options are configurable (number of assets, period, seed, number of anomaly
events). The same seed always gives byte-identical data (tested). The period must
fall inside 2020–2025, where real Erbil weather and consumption exist.

## 3. How a reading is made (one asset, one hour)

1. **Ambient temperature** — the real Erbil airport reading for that hour
   (UTC → UTC+3; gaps ≤ 6 h interpolated, longer gaps filled with the same hour
   of neighbouring days).
2. **Load** — rated power (250 kVA × 0.9) × the asset's mean loading (random,
   0.35–0.6 per unit) × the **real Erbil daily consumption pattern** (so loads
   peak in winter, as Erbil's metered demand does) × an assumed hourly shape
   (evening peak ~20:00, morning bump ~08:00) × random variation (±8%).
3. **Top-oil temperature** — the IEC 60076-7 exponential model: the oil heads
   towards *ambient + rise(load)* with a 180-minute time constant, so it lags
   load changes like real oil. Plus sensor noise (σ 0.5 °C).
4. **Hot-spot temperature** — top-oil + 23 K × loading^1.6.
5. **Current** — from load: P / (√3 × 400 V × 0.9).
6. **Voltage** — 230 V, dropping 3% at full load, noise σ 2 V.
7. **Frequency** — 50 Hz, noise σ 0.03 Hz.
8. **Status** — derived only from thresholds (verified limits; warning bands assumed):
   *alarm* if top-oil > 105 °C, hot-spot > 120 °C, voltage off by > 10%,
   frequency off by > 0.5 Hz or loading > 1.5 pu; *warning* at > 95 °C, > 110 °C,
   5%, 0.2 Hz or 1.0 pu.

`anomaly_label` is the **ground truth of what was injected**; `status` is what a
simple threshold rule would say. They deliberately disagree sometimes (§5).

## 4. Injected anomalies

Events never overlap; each has a type, a length and a severity (low / medium / high).

| Type | Length | Effect (low / medium / high) | Events | Labelled hours |
|---|---|---|---:|---:|
| `temp_gradual` | 72–240 h | lost cooling: extra heat rising to +10 / 18 / 26 K, entering through the thermal model, so it builds and fades with the oil's time constant | 20 | 3,416 |
| `temp_spike` | 1–3 h | sudden +12 / 20 / 30 K jump in top-oil and hot-spot | 28 | 55 |
| `voltage_abnormal` | 1–6 h | sag or swell of 8 / 12 / 18% | 18 | 61 |
| `current_abnormal` | 1–4 h | current ×1.3 / 1.6 / 2.0 while metered load is unchanged | 27 | 59 |
| `load_change` | 6–48 h | surge ×1.5 / 1.9 / 2.4 or collapse to ×0.5 / 0.3 / 0.1 (heats or cools the oil) | 18 | 426 |
| `frequency_deviation` | 1–3 h | ±0.3 / 0.6 / 1.0 Hz | 21 | 46 |
| `multi` | 2–6 h | load surge + temperature jump + voltage sag together | 18 | 82 |
| **total** | | | **150** | **4,145 (4.72% of 87,840 rows)** |

## 5. Quality checks on the generated data (default run, seed 42)

| Check | Result |
|---|---|
| Rows | 87,840 = 10 assets × 8,784 hours (2024 is a leap year) |
| Missing values | 0 |
| Normal rows: ambient | −4.0 … 46.0 °C (real Erbil) |
| Normal rows: top-oil | median 47.4 °C; 1st–99th percentile 25.4–72.2 °C; max 96.6 °C |
| Normal rows: voltage / frequency | 220.6–232.0 V; 49.93–50.07 Hz (1st–99th percentile) |
| Seasonal behaviour | loading highest in December (mean 0.7 pu), lowest in summer (0.3 pu) — following the real Erbil pattern |
| Status vs truth | normal hours: 81,969 normal, 1,709 warning, 17 alarm · anomalous hours: 3,864 normal, 135 warning, 146 alarm |

**What the last row means:** a threshold rule raises false warnings (mostly
December evenings, when winter peaks push some units above rated load) and misses
most injected anomalies (93% of anomalous hours look "normal" to the thresholds —
slow temperature drift in its early stage, and abnormal current, which has no
threshold). This is exactly the gap GridGuard AI must close, and it gives an
honest, non-trivial benchmark.

Example (`figures/synthetic_example_gradual.png`): a high-severity cooling fault on
TX-SYN-01 in March 2024 builds over five days and then fades over several hours.

## 6. Assumptions and limits (read before using the data)

- **Assumed:** 250 kVA rating, power factor 0.9, the hourly load shape, noise
  levels, warning bands. **Recalled, not verified:** the IEC 60076-7 thermal
  constants. Each is listed with its status in `generation_metadata.json`.
- **Summer loading is low** because Erbil's *metered* demand is low in summer
  (cooling partly runs on private generators). Real transformers serving homes
  without generators could be hotter in summer.
- **One profile shape for every asset**; real feeders differ (shops, mosques, pumps).
- **No DGA time series**: oil-gas analysis is periodic lab work, not hourly sensing.
- **Anomaly physics is simplified** (e.g. a current anomaly does not heat the windings).
- The labels are perfect by construction; real fault labels are rare and noisy.

## 7. Provenance rules

- Synthetic data lives only in `data/synthetic/`; real equipment data in
  `data/raw/equipment/` and (rebuilt, local only) `data/processed/equipment/`.
- `is_synthetic` is 1 on every synthetic row and 0 on every real row.
- Any merged table must keep `is_synthetic` and `asset_id` prefixes
  (`TX-SYN-…` synthetic, `ETT-…` real).
