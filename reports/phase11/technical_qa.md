# GridMind Iraq — Technical Q&A for the Judges (data layer)

Short, factual answers with the evidence behind them. **If pressed** gives the
honest caveat, so it never comes out in front of the judges as a surprise.
Numbers are from the delivered data (2026-12-01).

## A. The questions from the brief

**1. Where did you obtain your datasets?**
From published, citable sources:
- Erbi-Red 2 and ESHED-38 on Mendeley Data (DOIs, CC BY 4.0);
- ERA5-Land through Open-Meteo, NASA POWER, and NOAA's GHCNh record for Erbil
  International Airport;
- ETDataset for real transformer data.

Every file has a SHA-256 fingerprint, a licence and a source URL in
`data/raw/*_manifest.csv`. 36 candidates were researched before choosing
(`reports/phase01/`).
*If pressed:* the Erbil files came through an earlier data package whose
download date was not recorded. Their contents match the published files
byte for byte.

**2. Are your datasets real or synthetic?**
Consumption and weather are **real**. Transformer sensor data are **synthetic**:
- they are kept in `data/synthetic/`;
- every row carries `is_synthetic = 1`;
- a validation rule fails if that label is missing or wrong.

A real transformer dataset (ETT, from China) is kept as a reality check.

**3. Why did you choose these datasets?**
- Erbi-Red 2 is the only public multi-year, household-level, daily metered
  dataset from Iraq we found: 130 homes, 5.5 years.
- ERA5-Land was the closest model weather to the real airport station
  (MAE 1.03 °C), with no gaps.
- Nothing public provides Iraqi transformer telemetry. That is why the sensors
  had to be synthetic.

**4. How did you handle missing values?**
- The household data have none. The pipeline asserts it.
- Weather: ERA5 and NASA are complete. The airport station has 9 days without
  reports; those are left empty, declared as allowed, and never filled.
- Features: the first 91 days lack history for the 91-day mean, so they are
  dropped, not imputed.
- Nothing is invented to fill a gap.

**5. Why are these features relevant?**
Each one was tested, not assumed:
- Removing the rolling means raises MAE 7.8%, lags 3.6%, calendar 3.1%.
- Seven features that added nothing were dropped, including `lag_365` (made
  MAE 0.8% worse) and the past-weather group.
- 32 of 39 were kept. Selection used the validation year only.

**6. How did you prevent data leakage?**
Four mechanisms:
- every feature for day *t* uses only days ≤ *t−1* (shift, then roll);
- quality flags, which look at future days, are banned from model inputs by a rule;
- the train / validation / test split is chronological;
- the test period was never used for a decision.

Two independent proofs. A truncation test checks it from one side. A
perturbation test scrambled all future data at 25 random cut-offs, and no past
feature changed at all.
*If pressed:* see question B3.

**7. Why is daily forecasting appropriate?**
- The meters only provide daily readings, so we claim no hourly forecast.
- A next-day total is actionable: "tomorrow ~12% above this week's average".
- Daily values are still noisy: a 3-day reading cycle adds 11–15% swings in
  2020–2023.

**8. How did you verify data quality?**
- Phase 02 audited every source. That is how the fake-looking station weather
  and the 38 duplicated homes were caught.
- 441 automated rules now run on every rebuild: physical ranges per unit,
  categories, keys, continuity, provenance, leakage, cross-file sums and geography.
- They found real defects: a survey typo and a schema type mismatch.
- Tests show the rules *fail* on 13 kinds of injected error.

**9. Why did you generate synthetic sensor readings?**
- No public hourly sensor data exist for Iraqi distribution transformers.
- GridGuard needs labelled anomalies to be developed and evaluated.
- The synthetic data are anchored in reality: real Erbil airport temperatures,
  the real Erbil seasonal load pattern, and the IEC 60076-7 thermal model.
- 150 anomaly events of 7 types, with severity and ground truth.

**10. Can synthetic data represent real Iraqi electricity infrastructure?**
**Not fully, and we do not claim it.** It is a controlled benchmark, not evidence
of field performance.
- The 250 kVA rating, load shape and noise are assumptions.
- The thermal constants were recalled, not checked against the standard.
- Real feeders are more varied.

Its value: a known ground truth, and an honest difficulty level. A
fixed-threshold rule misses 93% of the anomalous hours. Real telemetry is our
first improvement priority.

**11. What are the limitations of the available data?**
The 12 limitations in `DATA_HANDOFF.md` §3. The main ones:
- 130 homes in one city;
- metered consumption ≠ demand (generators, rationing);
- daily resolution;
- a 30.6% structural decline (full years 2020 → 2024);
- 1.2% of readings flagged as possible fills;
- synthetic sensors.

**12. How will the other AI modules consume your datasets?**
- Through stable file paths, or `load("forecasting_ready")` with dates parsed.
- With shared metrics (`evaluate`, `scoring_rows`).
- With a validator any backend can call on incoming data.
- With a machine-readable dictionary for GridCopilot.

The data behind each agent tool is mapped in `DATA_HANDOFF.md` §1.5. The
forecast output fields follow the team prototype's API.

## B. Harder questions to expect

**B1. The reference model beats the baseline by only 6.6%. Is the forecast useful?**
- The baseline is the strongest simple rule, the mean of the last 7 days (MAE
  383 kWh, WAPE 13.6%). We chose a tough reference on purpose. Our weather-free
  reference model (28 inputs) reaches 358.0 kWh on the 2023 validation year.
- Part of the remaining error is reading-cycle noise that no model should learn.
- The value of the system is not one number. It is the honest forecast plus
  explanation, anomaly context and data-quality flags.
- Final model work belongs to PERSON 03. The data layer reports skill against
  the baseline so the claim stays honest.

**B2. Why did consumption fall 30.6% (full years 2020 → 2024)? Won't that break the model?**
- The cause is not in the data. Candidates are tariffs, the Runaki 24-hour
  supply programme, solar and efficiency, and we claim none of them.
- The split puts the decline between train and test on purpose: validation
  is 14% below train.
- The features follow the recent level (rolling means). The protocol adds a
  monthly expanding-window test.

**B3. Some readings look filled. Did that leak the future into your lags?**
**Possibly a little, and we measured it.**
- 1.2% of household-days are *flagged* as possible fills (off the meter grid,
  or matching the publisher's fill rule). These are flags, not proven fills.
- 14% of the flagged values are the exact average of the day before and the
  day after, so they may contain the next day.
- Measured: such neighbour-mean values make up 0.05% / 0.40% / 0.63% of
  yesterday's total in train / validation / test, at most ~9 kWh/day on average
  against an MAE near 380. On a few days it reaches 22.5%.
- We cannot undo it without raw meter logs. We provide `sensitivity_mask` and
  ask for test scores with and without those 9 days.
- We did not delete them from the test set: removing days after looking at
  them would be cherry-picking. The primary score covers all 534 test days.

**B4. Is your test set truly unseen?**
- By models: yes. Every modelling decision used train and validation only.
- By analysts: no. The audit and exploratory analysis looked at all years, and
  the 4-day exclusion came from that.

We state this openly (`reports/phase07/forecasting_data_report.md`).

**B5. Why not drop the outliers?**
- They are investigated, not deleted. The 2020 "outliers" turned out to be an
  artefact of the decline.
- Flags (`qa_iqr3_high`, `qa_possibly_filled` …) let each consumer decide.
- Deleting readings would silently change the target.

**B6. How do you know the embedded station weather is bad?**
- 726 of its 735 daily profiles repeat exactly across years.
- Minimum exceeds maximum on 455 pressure rows.
- Its origin is undocumented.

Real weather never repeats a year. We replaced it with ERA5-Land, checked
against the real airport.

**B7. ESHED-38 adds 38 homes. Why not use it?**
Because they are not new homes. The 38 ESHED homes are Erbil IDs 107–149
(equal within 0.005 kWh on most days). Adding them would double-count. We use
only their survey attributes.

**B8. Why ERA5-Land over NASA POWER?**
Both are close to the airport (MAE 1.03 vs 1.06 °C). ERA5-Land gives daily
max/min, humidity range and dew point on local days. NASA POWER stays as a
fallback, and the airport station as ground truth.

**B9. Weather barely helps. Why keep it?**
- The 4 same-day weather features need a weather forecast in production.
  Without them (28 inputs), validation MAE is 358.0 kWh against 357.3 with
  them, so our default is weather-free.
- A test proves it: adding 25 to every weather value of the target day leaves
  the reference forecast unchanged.
- Weather remains essential for explanation (heating degree-days) and for
  longer horizons.

**B10. Can someone else reproduce your results?**
Yes, demonstrated:
- a fresh clone with a fresh environment from `requirements.txt`;
- one command rebuilds all 17 outputs byte-identically, in about 15 seconds;
- the analysis result (ridge MAE 357.3) reproduces exactly from the delivered
  table.

The pipeline refuses to run if any raw file's fingerprint changed.

**B11. Why not a big-data stack, a feature store or deep learning?**
- The largest table has 260k rows, and pandas rebuilds everything in seconds.
- More infrastructure would add failure points, not accuracy.
- Simple models with honest baselines are the right test for 1,900 daily samples.

**B12. What about licences? Can this be public?**
- The core data are open (CC BY / CC0).
- Four context sources forbid or do not grant redistribution: Iraq Energy
  Monitor, IOM, COSIT and KRSO. They feed no delivered output and are not in the
  public repository or its history; they stay local.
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
