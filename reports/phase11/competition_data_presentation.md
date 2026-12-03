# GridMind Iraq — Data Layer Presentation (PERSON 01)

A 6-minute section of the team presentation, with a 2-minute live demo.
Every number below comes from the delivered data. Charts already exist in the
repository; paths are given per slide.

## 30-second pitch

> Iraq's grid problems are well known; trustworthy data about them is not. We
> found the best public data, 5.5 years of daily meters from 130 homes in Erbil,
> and we did not take it on trust. We audited it, caught a fake weather series
> and 38 duplicated homes, and turned it into a forecasting dataset that cannot
> see the future. Our weather-free reference forecast beats the best simple rule
> by 6.6%, and we even measured the small leak that readings flagged as possible
> fills may carry. For
> transformers, where no Iraqi data exist, we built a clearly labelled synthetic
> benchmark where fixed alarm thresholds miss 93% of anomalous hours. One command
> rebuilds everything in about 15 seconds, byte for byte, and 441 automatic checks
> guard it.

## Slides

### 1. The data problem
- **Message:** AI for Iraq's grid is limited by data, not by algorithms.
- **On slide:** "No public hourly grid data · no public transformer telemetry ·
  household meters only daily".
- **Say:** We spent the first phases finding out what is real, not building models.

### 2. What we use, and what it really is
- **On slide:** the source table: real (meters, airport station), modelled
  (ERA5-Land), synthetic (sensors).
- **Visual:** a three-colour badge legend (real / modelled / synthetic), the same
  badges used in the dashboard.
- **Say:**
  - 36 sources were checked.
  - Every file is fingerprinted and has a licence.
  - Synthetic data are never mixed in unlabelled.

### 3. What the audit caught
- **On slide:**
  - "Embedded station weather: 726 of 735 days repeat across years → rejected";
  - "ESHED-38 = the same 38 homes → used only for survey attributes";
  - "1.2% of readings flagged as possible fills (off the meter grid or matching
    the publisher's fill rule) → kept unchanged, flagged, not deleted".
- **Visual:** `reports/phase02/figures/weather_sources_2023.png`
- **Say:** Had we trusted the files, the model would have learned fake weather
  and double-counted homes.

### 4. What Erbil's consumption tells us
- **On slide:** "−30.6% from 2020 to 2024, full years (3,803 → 2,639 kWh/day;
  117 of 130 homes) · winter peak, 1.64× summer · Friday +7% · hotter summer
  days = less metered use".
- **Visuals:** `reports/phase04/eda_charts/01_consumption_over_time.png`,
  `03_monthly_profile_by_year.png`
- **Say:** Metered is not needed. Summer cooling partly runs on private
  generators, so the grid never sees it. We report patterns, not unproven causes.

### 5. A forecasting dataset that cannot cheat
- **On slide:**
  - "Features use only yesterday and before";
  - "Chronological split: train 2020–22 · validate 2023 · test 2024–mid-2025,
    scored on all 534 days";
  - "Proof: scrambled the future at 25 cut-offs → 0 change in past features".
- **Visual:** a timeline bar of the three splits.
- **Say:** The test year was never used for a modelling decision.

### 6. Honest baselines, no weather needed
- **On slide:** "2023 validation, MAE: mean of last 7 days 383.4 kWh · ridge on
  28 weather-free inputs **358.0 kWh (6.6% better)** · adding same-day weather
  357.3 kWh".
- **Visual:** `reports/phase05/figures/permutation_importance.png`
- **Say:**
  - We compare against the toughest simple rule.
  - Weather buys only 0.6 kWh and would need a weather forecast in production,
    so our default model uses none. A test proves that changing the target
    day's weather cannot change its forecast.
  - The final test score covers all 534 test days, anomalous ones included.
  - Readings flagged as possible fills may carry a small leak, at most
    ~9 kWh/day on average. We also give the score without the 9 test days most
    affected.

### 7. GridGuard: synthetic, and proud of the label
- **On slide:** "10 transformers · 87,840 hours · real Erbil temperatures · IEC
  thermal model · 150 labelled anomalies · thresholds miss 93% of anomalous hours".
- **Visual:** `reports/phase06/figures/synthetic_example_gradual.png`
- **Say:** No public Iraqi transformer data exist. This is a benchmark with known
  truth, not proof of field performance. Real telemetry is priority 1.

### 8. One command, 441 checks
- **On slide:** `python src/data_pipeline.py` → "8 steps · ~15 s · 17 outputs ·
  byte-identical rebuild from a fresh clone".
- **Visual:** the flow diagram from `pipeline_documentation.md` §1.
- **Say:** If a raw file changes, or any of 441 rules fails, it stops.

### 9. Built for the team
- **On slide:** "PERSON 03: `load()`, shared metrics, validator, output contract ·
  PERSON 02: KPIs, data-health badge, SYNTHETIC badge · GridCopilot:
  177-column machine-readable dictionary".
- **Say:** The data behind each agent tool is mapped.

### 10. Limits and next steps
- **On slide:**
  - "130 homes in one city · daily only · synthetic sensors";
  - "Next: real transformer pilot · hourly meters · supply hours · archived
    weather forecasts".
- **Say:** We would rather show judges our limits than have them find them.

## Live demo (2 minutes)

Run from the repository root in a terminal opened beforehand, with fonts
enlarged.

```powershell
.venv\Scripts\python src\data_pipeline.py --list
```
Show the 8 steps.

```powershell
.venv\Scripts\python src\data_pipeline.py
```
Point at three log lines: "75 raw files match their recorded SHA-256", "all 441
validation checks passed", "17 identical, 0 new or changed" (about 15 seconds).

```powershell
.venv\Scripts\python -m pytest -q
```
Show "120 passed".

```powershell
.venv\Scripts\python src\reference_forecast.py --target 2024-01-01
```
Show one real forecast, issued with data up to 31 December 2023: forecast
**3,269.0 kWh**, baseline 3,393.8, actual 2,836.8. Then show the same day on the
dashboard (PERSON 02): the three numbers must match.

To show protection, open `reports/phase08/validation_results.csv` filtered to
`provenance`: every synthetic row is labelled and checked.

**Fallback if anything misbehaves on the day:** show `logs/pipeline.log`, written
by the last rehearsal run, and the committed `data/output_manifest.csv`.
**Never edit raw files live.** The pipeline would refuse to run, which proves
the point but costs the demo slot.

## Numbers to know by heart

| Fact | Value |
|---|---|
| Homes, days, period | 130 · 1,995 · 2020-01-01 → 2025-06-17 |
| Decline 2020 → 2024 (full years) | −30.6% (3,803 → 2,639 kWh/day); 117 of 130 homes |
| Winter/summer ratio | 1.20 (2020) → 1.64 (2024) |
| Temperature correlation | r = −0.63 |
| Forecast table | 1,904 days × 39 columns, 32 features (28 weather-free) |
| Splits (days) | train 1,005 · validation 365 · test 534 (all scored; 530 without the 4 anomalous days) |
| Validation MAE | baseline 383.4 · 28 weather-free inputs 358.0 (+6.6%) · with weather 357.3 kWh |
| Reference forecast, 2024-01-01 | 3,269.0 kWh (baseline 3,393.8, actual 2,836.8) |
| Synthetic sensors | 87,840 rows · 150 events · 4.72% anomalous · thresholds miss 93% of anomalous hours |
| Validation rules | 441, all passing |
| Rebuild | 8 steps, ~15 s, 17 outputs, byte-identical |

## Wording rules on stage

- Say "**130 Erbil households, daily**", never "Iraq's demand".
- Say "**synthetic**" every time sensor results are shown.
- Say "**consumption**" (metered), not "demand" (needed).
- Say "**flagged as possible fills**", not "filled" or "computed": the flags are
  suspicions, not proof.
- Do not name a cause for the decline; say "the data cannot tell us why".
- Credit the sources: Erbi-Red 2 (Jaf & Hamarash), Open-Meteo / ERA5-Land, NOAA GHCNh.
