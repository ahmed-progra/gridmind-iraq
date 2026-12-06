# GridMind Iraq — Technical Q&A for the Judges (data layer)

Answers for judges rehearsing the local handoff. [Owner’s two-minute demo](../phase12/owner_guide.md) · [Current verification record](../phase12/improvement_plan.md)

## A. The questions from the brief

**1. Where did you obtain your datasets?**
From published, citable sources:
- Erbi-Red 2 and ESHED-38 on Mendeley Data (DOIs, CC BY 4.0);
- ERA5-Land through Open-Meteo, NASA POWER, and NOAA's GHCNh record for Erbil
  International Airport;
- ETDataset for real transformer data.

The archived Erbil and ESHED Excel originals match the SHA-256 and size from Mendeley's versioned file API. The CSVs are local extracts with separate fingerprints. The raw manifest records source descriptions; the download manifest has URLs for Phase 01 downloads. The original download dates of three inherited sources are unknown. [Publisher evidence](../phase12/publisher_workbooks.json)

**2. Are your datasets real or synthetic?**
Consumption comes from meters. Airport weather is observed, while ERA5-Land and NASA POWER are modelled. Transformer sensor data are **synthetic**:
- they are kept in `data/synthetic/`;
- every row carries `is_synthetic = 1`;
- a validation rule fails if that label is missing or wrong.

ETT supplies measured oil temperatures and load channels from two Chinese transformers. It has no independent fault labels.

**3. Why did you choose these datasets?**
- Erbi-Red 2 is the only public multi-year, household-level, daily metered
  dataset from Iraq we found: 130 homes, 5.5 years.
- ERA5-Land was the closest model weather to the real airport station
  (MAE 1.03 °C), with no gaps.
- The source review found Iraqi electrical measurements and eight Babylon oil-analysis samples. It found no reusable Iraqi distribution-transformer series combining the requested hourly channels and independently labelled faults.

**4. How did you handle missing values?**
- The archive contains every home-day energy reading. Some readings may be publisher fills. Survey IDs are empty for homes outside the 38-home subset.
- ERA5 and NASA cover all days. The daily airport fields stay empty on nine days without temperature reports. The simulator separately fills hourly ambient gaps. Of 1,995 local days, 1,808 have at least 18 distinct quality-code-1 temperature hours. [Daily coverage](../phase12/airport_temperature_coverage.csv)
- The first 91 household days provide rolling history. The forecasting table begins after that warm-up.

**5. Why are these features relevant?**
The original Phase 05 comparison measured changes in validation error when feature groups were removed.
- In the original ridge fit, removing the rolling group raised MAE 7.78%, removing the lag group raised it 3.61%, and removing the calendar group raised it 3.08%.
- Seven features were dropped under the selection rule. Adding `lag_365` worsened the ridge MAE by 0.77% in its matched-date comparison.
- 32 of 39 were kept. Selection used the validation year only.

**6. How did you prevent data leakage?**
Four mechanisms:
- consumption features use readings through yesterday. Calendar features describe the known target date; same-day observed weather is a retrospective comparison only;
- quality flags, which look at future days, are banned from model inputs by a rule;
- the train / validation / test split is chronological;
- model selection uses development data. Earlier EDA saw all dates and identified the four-day sensitivity case.

`tests/test_features.py` checks truncation and shuffles future consumption and weather at 25 seeded development cutoffs. All previously computed features must remain exactly equal.
*If pressed:* see question B3.

**7. Why is daily forecasting appropriate?**
- The meters only provide daily readings, so we claim no hourly forecast.
- A next-day total is actionable: "tomorrow ~12% above this week's average".
- The records show a recurring three-day pattern with an 11–15% swing in 2020–2023. The cause is unknown.

**8. How did you verify data quality?**
- The source audit identified repeated embedded weather profiles and matched the 38 ESHED homes to homes already present in Erbi-Red 2.
- The current release passed 502 checks on units, types, keys, continuity, provenance, within-table relations and cross-file consistency. Tests inject 20 named faults and separately exercise missing files and invalid contracts. Earlier checks identified a survey typo and a schema type mismatch. [Validator results](../phase08/validation_report.md)

**9. Why did you generate synthetic sensor readings?**
- Our source search did not establish an open Iraqi distribution-transformer series with suitable hourly channels and fault labels.
- GridGuard needs labelled anomalies to be developed and evaluated.
- The synthetic data are anchored in reality: real Erbil airport temperatures,
  the real Erbil seasonal load pattern, and an experimental thermal model with unverified constants.
- 150 anomaly events of 7 types, with severity and ground truth.

**10. Can synthetic data represent real Iraqi electricity infrastructure?**
The simulator provides injection labels and an explicit set of assumptions. Rating, hourly load shape, noise and thermal constants are experimental. Version 1.1 uses one common simulated grid frequency per hour with local sensor noise and occasional injected local offsets. It derives load from the Erbil consumption pattern. A resulting correlation with those homes cannot independently validate a fault. Thresholds give normal status to 3,864 of 4,145 injected asset-hours (93.2%). Establishing field performance would require measurements and maintenance records from real equipment. [Sensor protocol](../phase06/synthetic_data_documentation.md) · [Generation metadata](../../data/synthetic/sensors/generation_metadata.json)

**11. What are the limitations of the available data?**
The 13 limitations in `DATA_HANDOFF.md` §3. The main ones:
- 130 homes in one city;
- metered consumption ≠ demand (generators, rationing);
- daily resolution;
- a 30.6% structural decline (full years 2020 → 2024);
- 1.2% of readings flagged as possible fills;
- synthetic sensors.

**12. How will the other AI modules consume your datasets?**
- Through stable file paths, or `load("forecasting_ready")` with dates parsed.
- With shared metrics (`evaluate`, `scoring_rows`).
- With a release validator for complete delivered files. Incremental API batches need their own validation policy.
- With a machine-readable dictionary for GridCopilot.

The handoff maps each proposed agent tool to its source data. Proposed forecast field names overlap the prototype API. Consumers must agree on identifiers and nullable fields. [Handoff](../../DATA_HANDOFF.md) · [Contracts](../../DATA_SCHEMA.md)

## B. Harder questions to expect

**B1. The reference model beats the baseline by only 6.6%. Is the forecast useful?**
On the same 365 days in 2023, MAE was 751.41 kWh for the expanding historical mean, 383.41 for the seven-day mean and 357.97 for the 28-input weather-free reference. The paired improvement over the seven-day mean was 25.44 kWh/day (95% block-bootstrap interval 4.69 to 46.34). An experimental model with six extra cycle lags reached 340.17 kWh. Both results depend on this sample and these development dates. PERSON 03 owns model selection and any final evaluation. [Matched comparisons](../phase12/forecast_experiments.md)

**B2. Why did consumption fall 30.6% (full years 2020 → 2024)? Won't that break the model?**
- The cause is not in the data. Candidates are tariffs, the Runaki 24-hour
  supply programme, solar and efficiency, and we claim none of them.
- Chronological splitting preserves the level change. Validation mean consumption was 14.1% below the training mean.
- The features follow the recent level (rolling means). The protocol adds a
  monthly expanding-window test.

**B3. Some readings look filled. Did that leak the future into your lags?**
Forward information is possible. The evidence quantifies flagged energy, while forecast bias remains unknown.
- 1.2% of household-days are *flagged* as possible fills (off the meter grid,
  or matching the publisher's fill rule). These are flags, not proven fills.
- About 13% of the flagged values (427 of 3,212) equal the average of the day
  before and the day after (within 0.005 kWh), so they may contain the next day.
- Measured: such neighbour-mean values make up 0.05% / 0.40% / 0.63% of
  yesterday's total in train / validation / test (mean of the daily shares). On individual days the share reaches 22.5%. This does not measure forecast bias.
- The future primary evaluation includes all 534 days. A separate possible-fill sensitivity would use 525 days. The four-day final-reading sensitivity would use 530. Both start with the same 534 days. These are eligible row counts.

**B4. Is the test period genuinely unseen?**
Earlier exploratory work reviewed all years. An earlier audit also evaluated a fitted reference and a naive baseline on the holdout, and an older demonstration used one held-out date. This completion computed performance on development dates only and moved the demonstration to 16 December 2023. A future score on the 534 dates must disclose that prior exposure. A fully blind validation would require subsequently collected data. [Forecasting protocol](../phase07/forecasting_data_report.md)

**B5. Why not drop the outliers?**
- They are investigated, not deleted. The 2020 "outliers" turned out to be an
  artefact of the decline.
- Flags (`qa_iqr3_high`, `qa_possibly_filled` …) let each consumer decide.
- Deleting readings would silently change the target.

**B6. How do you know the embedded station weather is bad?**
- 726 of its 735 daily profiles repeat exactly across years.
- Minimum exceeds maximum on 455 pressure rows.
- The authors attribute the series to the Ministry of Agriculture; the station identity and suspicious patterns were not independently resolved.

That degree of repetition undermines this series for daily modelling. We replaced it with ERA5-Land, checked
against the real airport.

**B7. ESHED-38 adds 38 homes. Why not use it?**
Because they are not new homes. The 38 ESHED homes are Erbil IDs 107–149
(equal within 0.005 kWh on most days). Adding them would double-count. We use
only their survey attributes.

**B8. Why ERA5-Land over NASA POWER?**
Both are close to the airport (MAE 1.03 vs 1.06 °C). ERA5-Land gives daily
max/min, humidity range and dew point on local days. NASA POWER stays as a
fallback, and the airport provides sampled station observations for comparison. These MAEs use the original ≥18-report filter.

**B9. Weather barely helps. Why keep it?**
- The 4 same-day weather features need a weather forecast in production.
  Without them (28 inputs), validation MAE is 358.0 kWh against 357.3 with
  them, so our default is weather-free.
- A test checks it: adding 25 to every weather value of the target day leaves
  the reference forecast unchanged.
- Weather remains available for seasonal analysis. The data do not establish its benefit for a longer forecast horizon.

**B10. Can someone else reproduce your results?**
The pipeline checks raw hashes, rebuilds the release tables, validates them and versions 17 outputs. A separate script rebuilds the 2022 and 2023 forecast comparisons. The local verification record identifies the tested environment and suite results. [Pipeline guide](../../pipeline_documentation.md) · [Completion record](../phase12/improvement_plan.md)

**B11. Why not a big-data stack, a feature store or deep learning?**
- The largest table has 260k rows, and pandas rebuilds everything in seconds.
- More infrastructure would add failure points, not accuracy.
- Simple models with honest baselines are the right test for 1,900 daily samples.

**B12. What about licences? Can this be public?**
- The core data are open (CC BY / CC0).
- Four context sources forbid or do not grant redistribution: Iraq Energy
  Monitor, IOM, COSIT and KRSO. They feed no delivered output and are not in the
  release tree. They stay local.
- The reshaped ETT file is never shared (CC BY-ND).

See `final_project_data_checklist.md` §4.

**B13. How would you get real data next?**
1. A pilot with a distribution company: transformer oil temperature, load,
   voltage, plus maintenance logs as labels.
2. Raw or hourly meter data from the Erbi-Red 2 authors.
3. Supply-hours data from the KRG Runaki programme.

The pipeline, validator and dictionary are built to take new sources by
adding a manifest entry and rules.

**B14. Does GridMind control the grid?**
No. It is decision support. Outputs are observations and predictions, never
confirmed faults, and every synthetic result is labelled as such.
