# GridMind Iraq | Competition presentation

## 30-second pitch

We prepared daily electricity readings for 130 Erbil homes so our team can forecast their next-day total and trace predictions back to the meters. On the 365 validation days in 2023, the weather-free reference reduced average absolute error by 6.63% against the previous-seven-day mean. We also built an experimental transformer dataset with explicit synthetic labels. That lets the team demonstrate its equipment workflow and describe exactly what still needs field evidence.

## Speaker notes

| Slide theme | Evidence to explain |
|---|---|
| Opening | PERSON 01 supplies the data, reference forecast and integration examples. |
| The problem | One daily kWh total across 130 homes. The meters cannot establish unmet demand, the cause of an outage or a national trend. |
| Sources | Mendeley's two workbook checksums agree with the original local files. Distinguish the measured meters, observed airport weather, modelled reanalysis, and synthetic equipment channels. |
| Data quality | The second 38-home dataset overlaps the larger sample. Retain its survey attributes. Repeated profiles undermine the embedded weather series. Preserve suspected fills with QA flags. |
| Consumption | Across complete calendar years, sample mean daily consumption moved from 3,803 kWh in 2020 to 2,639 in 2024. This is descriptive analysis. These observations do not establish a cause. |
| Time and leakage | Training comes first, then 2023 validation. Shuffling future development inputs at 25 cutoffs leaves earlier features unchanged. Upstream filling may still carry future information. Earlier EDA inspected the whole series, and an older audit evaluated reference and baseline forecasts on the reserved dates. This release uses development scores only. |
| Forecasts | Fixed-fit 2023 MAE is 383.41 kWh for mean7, 357.97 for the reference, and 340.17 for the separate cycle-lag challenger. Use the [actual-versus-predicted chart](../phase12/validation_actual_vs_predicted.png). All three use the same dates. |
| Equipment | A generated hour carries its asset, units, time and synthetic flag. An event may go undetected by fixed thresholds. Correlation with household load is partly built into the generator. |
| Reproduction | The pipeline verifies raw hashes, rebuilds derived tables, checks quality and records output hashes. The experiment command separately reproduces the scored development records and chart. |
| Integration | PERSON 02 can load chart-ready daily values and labelled sensors. PERSON 03 gets schemas, metrics, reference code and data availability rules. |
| Limits | Daily resolution, one local sample, inherited possible fills, and limited real equipment labels. The primary and sensitivity test sets are reserved. |

Use the [two-minute owner demonstration](../phase12/owner_guide.md), [native PowerPoint](../phase12/gridmind_person01.pptx), [technical Q&A](technical_qa.md) and [source attributions](../../DATA_SOURCES.md). Rehearse from the local files. All headline forecast figures are for the 2023 development validation period.
