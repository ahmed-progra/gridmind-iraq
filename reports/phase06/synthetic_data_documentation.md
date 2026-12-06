# Phase 06 — Synthetic Sensor Data Documentation

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
**Generator:** [`src/generate_sensor_data.py`](../../src/generate_sensor_data.py) (version 1.1) ·
**Tests:** [`tests/test_sensor_data.py`](../../tests/test_sensor_data.py) ·
**Output:** `data/synthetic/sensors/synthetic_sensor_data.csv` + `generation_metadata.json` ·
**Schema:** [sensor_schema.json](sensor_schema.json)

> **This is synthetic data.** It is for building and demonstrating GridGuard AI
> under controlled conditions. It is not a measurement of any real transformer,
> and results on it can never be presented as real-world fault-detection
> performance. Every row has `is_synthetic = 1`.

## 1. Phase status

**Completed.** The delivery contains 10 simulated transformer series. A separate preparation
step reshapes the two measured ETT series for local use. Tests cover seed replay,
labels, source coverage, threshold boundaries, shared frequency and local events.

## 2. How to regenerate

```powershell
.venv\Scripts\python src\generate_sensor_data.py --assets 10 --start 2024-01-01 --end 2024-12-31 --seed 42 --events-per-asset 15
```

With the same generator version, inputs, dependencies, options and seed, a
rerun reproduces the readings and metadata. The inclusive limits are 2020-01-01
through 2025-06-17. Every requested day must have a finite, positive consumption
total. The first 24 hours are a warm-up for event placement. A window too short
to fit any requested event produces zero labelled hours.

### 2.1 Choosing anomaly types and the anomalous share (added after Phase 11)

```powershell
.venv\Scripts\python src\generate_sensor_data.py --anomaly-types temp_spike,voltage_abnormal --target-anomalous-pct 5 --out logs\sensors-custom
```

Always pass `--out` (any folder outside `data/`) for a custom set: without it the generator overwrites the delivered files in `data/synthetic/sensors/`.

- `--anomaly-types`: a comma-separated subset of the 7 types in §4 (default:
  all). Unknown names are refused.
- `--target-anomalous-pct`: the share of each transformer's hours to label
  anomalous. It replaces `--events-per-asset`. Events are added until the
  target is reached, and the last event is shortened to fit, but never below
  its type's minimum length (§4).
- **The share actually generated** is logged and stored as
  `anomalous_share_pct` in `generation_metadata.json`, next to
  `target_anomalous_pct` and `anomaly_types_requested`.
- With default options and seed 42, version 1.1 preserves the 150 scheduled
  events and their labels from version 1.0. Its common frequency signal and
  local frequency readings differ.

Shares actually generated for the default year (10 transformers × 8,784 hours, seed 42):

| Types | Target | Generated (all assets) | Per transformer |
|---|---:|---:|---:|
| all 7 | 5% | 5.00% | 5.00% each |
| all 7 | 10% | 10.00% | 10.00% each |
| all 7 | 20% | 20.00% | 20.00% each |
| `temp_spike`, `voltage_abnormal` | 5% | 5.00% | 5.00% each |
| `current_abnormal` | 1% | 1.00% | 1.00% each |
| `temp_gradual` only | 2% | **1.83%** | 1.20–2.00% |

`temp_gradual` events last at least 72 hours, so a gap of less than 72 hours
left before the target cannot be filled. Such runs end at or slightly below the
target; the shortfall per transformer is under 72 hours. A target too high to
fit between the 12-hour gaps around events stops early. Always read the
generated share, not the target.

The validator and the pipeline expect the documented default run. For
experiments, add `--out <folder>` so the delivered files in
`data/synthetic/sensors/` are not overwritten.

## 3. How a reading is made (one asset, one hour)

1. **Ambient temperature** — the mean of Erbil airport observations in each
   local hour (UTC+3). Interior gaps up to six hours are linearly interpolated.
   Other gaps use the same local hour in a centered seven-day window, then
   forward or backward fill. Every simulated asset uses the same series.
2. **Load** — rated power (250 kVA × 0.9) × the asset's mean loading (random,
   0.35–0.6 per unit) × the **real Erbil daily consumption pattern** (so loads
   peak in winter, as the 130-home metered consumption series does) × an assumed hourly shape
   (evening peak ~20:00, morning bump ~08:00) × lognormal random variation
   (log standard deviation 0.08).
3. **Top-oil temperature** — a first-order thermal model using assumed
   IEC-style parameters. Each hourly step moves the oil one-third of the way
   toward *ambient + rise(load)* (60-minute step and 180-minute time constant),
   then the recorded channel adds sensor noise (σ 0.5 °C).
4. **Hot-spot temperature** — top-oil + 23 K × loading^1.6.
5. **Current** — 1,000 × active load in kW / (√3 × 400 V × 0.9), in amperes.
6. **Voltage** — 230 V, dropping 3% at full load, noise σ 2 V.
7. **Frequency** — every unit sees one common simulated frequency each hour.
   The shared hourly deviation around 50 Hz has assumed σ 0.028 Hz. Each meter
   then adds independent noise with σ 0.010 Hz. A `frequency_deviation` event
   adds a temporary offset to one meter. The label describes a local channel
   disturbance. The simulation has no grid-wide fault labels.
8. **Status** — computed from thresholds on the rounded readings.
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
| `frequency_deviation` | 1–3 h | local frequency channel offset of ±0.3 / 0.6 / 1.0 Hz | 21 | 46 |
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
| Status vs injection | uninjected hours: 81,971 normal, 1,707 warning, 17 alarm · injected hours: 3,864 normal, 135 warning, 146 alarm |

**What the last row means:** a threshold rule raises false warnings (mostly
December evenings, when winter peaks push some units above rated load) and misses
most injected anomalies (93% of anomalous hours look "normal" to the thresholds —
slow temperature drift in its early stage, and abnormal current, which has no
threshold). These counts measure agreement with the simulator's injection schedule.

Example (`figures/synthetic_example_gradual.png`): a high-severity cooling fault on
TX-SYN-01 in March 2024 builds over five days and then fades over several hours.

## 6. Assumptions and limits (read before using the data)

- **Assumed:** 250 kVA rating, power factor 0.9, the hourly load shape, noise
  levels, warning bands. **Recalled, not verified:** the IEC 60076-7 thermal
  constants. Each is listed with its status in `generation_metadata.json`.
- **Seasonality comes from the input.** Simulated summer loading follows lower metered consumption in the source households. Private generators could contribute to this pattern. The household data provide no generator or supply-hours records to test that explanation.
- **One profile shape for every asset**; real feeders differ (shops, mosques, pumps).
- **No DGA time series**: oil-gas analysis is periodic lab work, not hourly sensing.
- **Anomaly physics is simplified** (e.g. a current anomaly does not heat the windings).
- The labels are perfect by construction; real fault labels are rare and noisy.
- **Labels end when the injection ends, but injected heat does not.** Cooling-loss and load-surge events heat the oil through the 180-minute thermal model, so the first hours after an event are labelled `none` while still warmer than normal. Recomputed from the delivered CSV (event-free oil vs delivered oil, 2026-12-05): 216 normal-labelled hours carry more than 2 K of residual heat, 119 more than 5 K, maximum 28.9 K (an earlier audit estimate was 239 hours; the difference comes from rounding in the published loads). Score detectors with a few hours of tolerance after each event, or treat these hours as ambiguous.
- **Threshold detectors and labels are partly circular.** Injection sizes were chosen relative to the same published limits that `status` applies (for example voltage offsets of 8/12/18% against the 5%/10% bands). A threshold rule scored against `anomaly_label` therefore measures how the simulator was tuned, not field skill. Use these labels to test code paths, never as evidence of real detection performance.
- **Geographic origin of the external series:** the ETT transformers are in two separate counties in China (ETDataset, collected with Beijing Guowang Fuda Science & Technology Development Company and published by the Informer authors, arXiv:2012.07436), not Iraq; see [sensor_data_research.md](sensor_data_research.md).

## 7. Provenance rules

- Synthetic data lives only in `data/synthetic/`; real equipment data in
  `data/raw/equipment/` and (rebuilt, local only) `data/processed/equipment/`.
- `is_synthetic` is 1 on every synthetic row and 0 on every real row.
- Any merged table must keep `is_synthetic` and `asset_id` prefixes
  (`TX-SYN-…` synthetic, `ETT-…` real).

For a registry lookup, use `generation_metadata.json["asset_metadata"][asset_id]`.
It contains the assumed capacity in kVA, assumed power factor, sampled mean
loading and synthetic flag for each generated ID. Erbil is the location of the
weather and household consumption inputs. Transformer coordinates, commissioning dates,
operators, maintenance histories and actual feeder assignments are unknown.

## 8. Sensor evaluation handoff

The contract includes a proposed detector evaluation for the delivered 2024 run.
Its feature list, partitions and excluded columns are machine-readable.
[Sensor schema](sensor_schema.json)

| Partition | Assets | Inclusive local dates | Use |
|---|---|---|---|
| Training | TX-SYN-01 through 08 | Jan 1–Jun 30 | Fit the detector and preprocessing. For a normal-only detector, select uninjected hours in this partition only. |
| Validation | TX-SYN-01 through 08 | Jul 1–Sep 30 | Select features, model and alert threshold. |
| Future hours | TX-SYN-01 through 08 | Oct 1–Dec 31 | Evaluate the frozen detector on the same units later in time. |
| Unseen assets | TX-SYN-09 and 10 | Oct 1–Dec 31 | Evaluate the frozen detector separately. Reserve these units entirely from fitting and threshold selection. |

Use the seven recorded channels for ambient, oil, hot spot, load, current,
voltage and frequency. The asset ID and timestamp define the group and order.
Build trailing windows separately within each asset and partition, dropping
warm-up rows. Exclude an entire injected event if it straddles a partition
boundary and drop windows that would bridge the resulting gap.

The target is `anomaly_label`. Set aside `anomaly_type`, `severity` and
`anomaly_description` for evaluation. Each of them reveals injection labels.
`status` is a threshold baseline, `is_synthetic` is provenance, and
`loading_pu` duplicates load after scaling. Report hourly precision, recall
and PR-AUC, the fraction of entire events detected at least once, and false
alert episodes per normal asset-day (consecutive alert hours form an episode).
Give event counts per type alongside these metrics. Empty strata have no
estimable event recall.

A model can learn the generator's own equations. For example, normal current
is calculated directly from load, and a current event deliberately breaks
that relation. The hot-spot channel is computed from oil and loading. The
generator also normalizes demand over the simulated period and uses neighboring
observations to fill weather gaps. Both tests describe retrospective performance
on this simulator. Real detection claims require independent measured channels
and independently recorded fault or maintenance outcomes. The ETT series have
no fault labels, and the eight Babylon oil samples have no hourly telemetry.

## 9. Phase completion report (master prompt §12)

| Part | Summary |
|---|---|
| 1. Phase status | **Completed.** All five Phase 06 deliverables exist and were checked on 2026-12-05: the [research note](sensor_data_research.md), the [generator](../../src/generate_sensor_data.py), the [synthetic data](../../data/synthetic/sensors/synthetic_sensor_data.csv), this document and the [schema](sensor_schema.json). |
| 2. Work performed | Reviewed public equipment and sensor data ([research note](sensor_data_research.md)), built generator v1.1 (§3), injected seven anomaly types (§4), added the anomaly-type and anomalous-share options (§2.1), reshaped the two measured ETT series for local use and wrote the detector evaluation protocol (§8). |
| 3. Files created or modified | `src/generate_sensor_data.py`, `tests/test_sensor_data.py`, `data/synthetic/sensors/synthetic_sensor_data.csv`, `data/synthetic/sensors/generation_metadata.json`, `data/processed/equipment/ett_hourly.csv` (local only), `reports/phase06/sensor_data_research.md`, `reports/phase06/sensor_schema.json`, `reports/phase06/synthetic_data_documentation.md`, `reports/phase06/figures/synthetic_example_gradual.png`. |
| 4. Real results | 87,840 rows (10 assets × 8,784 hours) with no missing values, and 150 events covering 4,145 asset-hours (4.72%). The threshold rule calls 3,864 of those hours normal (§5). The validator passes 51 checks on the synthetic table and 32 on the ETT table, and `tests/test_sensor_data.py` has 25 passing tests (2026-12-05). |
| 5. Data quality findings | The labels are perfect by construction. Residual heat follows some events (216 normal-labelled hours above 2 K). Thresholds and injection sizes share the same limits. One load shape serves every asset. The ETT series come from China, carry no fault labels and are CC BY-ND (§6). |
| 6. Technical decisions | No public Iraqi transformer telemetry was found. The Iraqi sources are eight published Babylon oil samples and low-voltage supply traces from Duhok, so the transformer series are simulated. Load follows the real Erbil daily pattern and ambient follows Erbil airport, so the seasonality is local. The injected label is kept apart from the threshold status, so a detector can be compared with a simple baseline. A fixed seed makes runs repeatable. |
| 7. Remaining problems | The IEC 60076-7 thermal constants are recalled, not verified. No measured Iraqi transformer channels or fault records exist to validate the simulator. The unseen-asset partition has only two units. |
| 8. Next phase | Phase 07 builds the forecasting table. Within the project, PERSON 03 can train and test detectors with the §8 partitions. |
| 9. Integration status | PERSON 02 can show these rows with the synthetic badge (`is_synthetic = 1`, `TX-SYN-` IDs) and the threshold status. PERSON 03 can use [sensor_schema.json](sensor_schema.json) and the §8 protocol. Results on this data must never be presented as real-world detection performance. |
