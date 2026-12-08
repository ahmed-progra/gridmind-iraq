# Demonstrating the PERSON 01 data layer

## What I built

“I prepared the data that my teammates can use to forecast tomorrow’s total electricity consumption for 130 Erbil households. I can trace a number on a chart back to the source readings. I also prepared labelled, experimental transformer readings so the team can develop anomaly workflows while it seeks suitable local telemetry.”

## Two minutes on the demo laptop

| Time | Do this | What to point out |
|---|---|---|
| 0:00–0:30 | Open the [validation chart](validation_actual_vs_predicted.png). | Each point is one day in 2023. Actual, prediction and the previous-seven-day average use the same dates and units. |
| 0:30–1:00 | From the repository root, run the command below. | On 16 December 2023 the 130 source readings sum to **2,741.886 kWh**. The daily reference issued at the end of 15 December gives **2,816.7 kWh**. The baseline gives **2,483.0 kWh**. This daily refit is distinct from the fixed model used for the year-long chart. |
| 1:00–1:30 | Read the equipment portion of that command's output. | The asset ID begins TX-SYN, the time is local, the temperature is in °C, and the synthetic flag travels with the reading. A threshold status and an injected label describe different things. |
| 1:30–2:00 | Open the [validation metrics](validation_metrics.csv) and the [PowerPoint](gridmind_person01.pptx). | The original reference lowered mean absolute error from **383.41** to **357.97 kWh**. Adding lags at multiples of three days lowered it to **340.17 kWh** on these same development dates. The final 534 days are reserved. |

```powershell
.venv\Scripts\python.exe src\owner_demo.py
```

For a full rehearsal, use `.venv\Scripts\python.exe src\data_pipeline.py`, then `.venv\Scripts\python.exe src\forecast_experiments.py`, then `.venv\Scripts\python.exe -m pytest -q`. With the team prototype available, set `GRIDMIND_DATA` to its data folder first. The [README](../../README.md) gives setup instructions.

## Three questions judges can fairly ask

**Does this predict Iraq’s grid demand?** The meters describe electricity delivered to a sample of 130 households in Erbil. They do not measure unmet demand or private generator output. Forecast frequency and population follow the underlying evidence.

**How do we know the improvement will persist?** We measured the paired errors on the same 365 validation days with a fixed training cutoff. The 2023 reference improved by 25.44 kWh/day over the seven-day mean. A 14-day paired block bootstrap gives a 95% interval of 4.69–46.34 kWh/day for that difference. This interval describes variation within the development comparison. Feature choices used development evidence. A recovered earlier audit evaluated baselines and a reference ridge on the reserved dates. This project did not repeat or use those scores. A genuinely blind estimate would require fresh, later data or an independently held sample.

**Can this diagnose an Iraqi transformer fault?** The sensors are generated from documented assumptions with injected labels and a seed. The local demo shows what an observation and its metadata look like. Field performance needs independently labelled real equipment data. Correlation with Erbil consumption is partly a generator input and cannot independently validate a fault or its cause.

## Where my teammates would start

PERSON 02 can plot the four chart columns listed in the [handoff](../../DATA_HANDOFF.md) and keep the synthetic badge on sensor views. PERSON 03 can load the daily forecasting table, feature roles, validation comparator, and sensor split protocol. The local acceptance checks exercise these files. Teammate acceptance and distribution are separate owner decisions.

## Handoff meeting with PERSON 02 and PERSON 03 (15 minutes)

| Time | Topic | Open with | Leave the meeting with |
|---|---|---|---|
| 0–3 | Run it once together | The two-minute demo above, on their laptop after `git clone` and the README setup | Both see the same three numbers (2,741.886 / 2,816.7 / 2,483.0 kWh) |
| 3–6 | PERSON 03: what to load | [Handoff §1.1–1.2](../../DATA_HANDOFF.md): files, target, features, splits | The 534 reserved days are scored once, by PERSON 03, with the §1.2 protocol |
| 6–9 | PERSON 02: what to show | [Handoff §2.1–2.5](../../DATA_HANDOFF.md): labels, KPIs, periods, forecast record, data-health badge | The SYNTHETIC badge stays on every sensor view |
| 9–12 | Work that is theirs, not PERSON 01's | [Audit plan §5](audit_findings_and_plan.md): forecast uncertainty, forecasting "tomorrow", partial batches, alerts and tickets, training-cutoff field | An owner for each item |
| 12–15 | Agree the contracts | [Handoff §4](../../DATA_HANDOFF.md): record fields, stable paths, prototype comparison | Agreed changes go through `DATA_SCHEMA.md`; anything unagreed stays as proposed |

After the meeting, write the owners next to each line of audit plan §5.
