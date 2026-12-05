# Phase 06 — Sensor & Equipment Data Research

**Project:** GridMind Iraq · **Role:** PERSON 01 · **Date:** 2026-12-01
Builds on Phase 01 §4/§7 (dataset research) and Phase 02 §4 (audit).

## 1. What GridGuard AI needs

Readings over time from electrical equipment — temperature, voltage, current,
load, frequency — with enough history to learn "normal" and, ideally, labelled
abnormal periods to evaluate detection.

## 2. Real data found and what it can (and cannot) do

| Dataset | What it is | Verdict |
|---|---|---|
| **ETT** (ETDataset, China) | 2 real transformers, hourly and 15-min, 2016-07 → 2018-06: oil temperature + 6 load channels; no gaps (Phase 02 §4) | **Used** — real thermal behaviour for "expected oil temperature given load" models. No ambient temperature, voltage, current, frequency or anomaly labels; load channels undocumented; Chinese climate (oil 0.8–49.6 °C, 1st–99th percentile). CC BY-ND 4.0 → our reshaped copy stays local. |
| **Babylon DGA samples** (Iraq) | 8 published oil-gas analyses with fault classes | **Reference only** — an Iraqi source and a good demo, but 8 rows (2 near-duplicates) cannot train or evaluate a model. |
| Katser FDD & RUL (Kaggle, CC0) | 3,000 labelled DGA trend series | Not downloaded — Kaggle needs a signed-in account. Optional future addition. |
| Kaggle "Distributed Transformer Monitoring" | 15-min V/I/temperature with alarm flags — closest schema match | **Not used** — licence "Data files © Original Authors" grants no reuse rights. |
| DPU-ALDOSKI (Duhok, Iraq) | real low-voltage voltage/frequency/power-factor traces | Not used for generation; its authors' "acceptable" ranges (200–240 V, 48–52 Hz) cross-check our voltage/frequency assumptions. |
| IEEE DataPort transformer sets | thermal / DGA data | Subscription only. |

The source review found no reusable local series with all five requested hourly channels and independently recorded fault labels. GridGuard therefore uses a labelled simulator for development and separate measured ETT series for descriptive checks. Field evaluation requires real local telemetry and maintenance outcomes.

## 3. Real inputs used by the synthetic generator

| Input | Source | Status |
|---|---|---|
| Hourly ambient temperature, 2024 | NOAA GHCNh, Erbil International Airport (measured; −4 … 46 °C) | real |
| Daily load level and its winter peak | Erbil 130-home daily totals (Phase 03) | real |
| Top-oil limit 105 °C, hot-spot 120 °C (normal cyclic) | IEC 60076-7 via open secondary source (Phase 01 §7) | verified (secondary) |
| Normal ambient design ≤ 40 °C | IEC 60076-1/-2 via secondary source | verified (secondary) — Erbil exceeds it in summer |
| LV 230/400 V, ±10 % | IEC 60038 | Wikipedia only |
| Top-oil model shape and ONAN constants (55 K, R = 5, x = 0.8, y = 1.6, 23 K, 180 min) | IEC 60076-7 typical values | **experimental assumptions recalled from typical values, unverified against the standard** |
| 250 kVA rating, power factor 0.9, hourly load shape, noise levels | — | **assumed** |

## 4. What would make the data real

1. A partnership with the KRG Ministry of Electricity or an Erbil distribution
   directorate for SCADA/IoT transformer readings (even one year of a few units).
2. A labelled maintenance log for those units, to evaluate detection honestly.
3. The IEC 60076-7 standard itself, to replace the recalled thermal constants.
4. The Katser DGA set (manual download) for gas-trend anomaly experiments.
