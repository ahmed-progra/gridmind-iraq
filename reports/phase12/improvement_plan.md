# PERSON 01 local completion record

## Release and scope

The work was prepared on the branch `codex/person01-completion` (based on `3e31ad1`), committed, pushed and merged to the public `main` branch, where hosted CI passes (update of 2026-12-06). PERSON 01 owns the data, quality checks, reference forecast and consumer examples. The local materials are prepared for an owner demonstration. Teammate acceptance remains with the owner.

The current work scored forecasts on 2022 and 2023 development dates. An earlier audit evaluated a fitted reference and naive baselines on the reserved 534 days. Historical EDA also inspected the dates. Those earlier scores were excluded from this completion. Fresh, independently held observations are needed for a genuinely blind performance estimate. The 530- and 525-day sensitivity protocols were documented without recomputing forecast errors.

## Requirements and evidence

| Assignment | Outcome checked on the local candidate | Evidence |
|---|---|---|
| Phases 00–01: inventory and source selection | Raw snapshot, source review and license records exist. Both archived household workbooks matched their versioned publisher file sizes and SHA-256 values. Three original download dates remain unknown. | [Sources](../../DATA_SOURCES.md) · [Publisher fingerprints](publisher_workbooks.json) |
| Phases 02–03: audit and cleaning | Reconciled household readings and aggregated daily totals by date. Duplicate dates and a 0.01 kWh source mismatch fail regression tests. Preserved zeros, outliers and possible source fills with flags. The airport coverage comparison distinguishes report counts, distinct local hours and QC-filtered hours. | [Cleaning](../phase03/cleaning_report.md) · [Airport coverage](airport_temperature_coverage.csv) |
| Phases 04–05: analysis and features | Corrected interpretation of the seasonal and three-day patterns. Documented feature formulas and rationale. Executable tests permute future development inputs at 25 cutoffs and require earlier features to stay equal. Source-side fills remain a limitation. | [EDA](../phase04/eda_report.md) · [Feature dictionary](../phase05/feature_dictionary.csv) · [Tests](../../tests/test_features.py) |
| Phase 06: equipment | The experimental generator checks supported dates and records shared grid frequency, asset-local disturbances, telemetry, labels and split instructions. The default yields 87,840 labelled asset-hours. Real ETT records have a separate identity and distribution policy. | [Sensor documentation](../phase06/synthetic_data_documentation.md) |
| Phase 07: forecast readiness | Compared original and omitted baselines and features on common dates. For all 365 days of 2023, MAE was 383.41 kWh for the seven-day mean, 357.97 for the published weather-free reference and 340.17 for the separate cycle-lag challenger. The challenger result is exploratory. | [Experiment design](forecast_experiments.md) · [Predictions](validation_predictions.csv) · [Intervals](paired_mae_intervals.csv) |
| Phases 08–10: quality, interfaces and reproduction | Required missing tables fail. Cross-checks validate target and feature roles, lag construction, the split contract and sensitivity metadata. The owner demo traces 130 raw readings through cleaning to one development-date forecast and separately loads a labelled synthetic sensor row. | [Validation report](../phase08/validation_report.md) · [Integration guide](../../DATA_HANDOFF.md) · [Owner demo](../../src/owner_demo.py) |
| Phase 11: competition | PowerPoint opened and rendered all 11 slides locally. Inspected each rendered page, speaker notes, two editable chart parts and the historical evaluation disclosure. Verified local Markdown file targets. | [PowerPoint](gridmind_person01.pptx) · [Two-minute demonstration](owner_guide.md) · [Judges' Q&A](../phase11/technical_qa.md) |

## Final acceptance checks (observed 2026-12-05)

Two environments were used and are reported separately. **Existing environment:** the repository's own `.venv` in the working tree. **Fresh environment:** a new Python 3.12.10 venv in `%LOCALAPPDATA%\Temp\gm-verify-20261205`, installed from `requirements.txt` (all 9 pins confirmed with `pip freeze`; pip twice timed out downloading from files.pythonhosted.org, so the same pinned wheels were installed offline from the local uv cache with `uv pip install --offline -r requirements.txt`). The fresh environment ran CI's commands (`python src/data_pipeline.py`, `python -m pytest -q -rs`, `git diff --exit-code -- data/output_manifest.csv`) twice in each of two copies:

- **Copy A (owner layout):** the full working tree, byte-identical to it (191 files hash-compared), including raw files kept out of git.
- **Copy B (CI layout):** a clean clone of `173ad7d` plus the 25 modified or new files of the skill-driven restructuring (section 3.8 of the audit addendum), so the 37 git-excluded raw files are absent exactly as on GitHub, and the manifest check compares against the committed manifest. (The earlier copy B was a clean clone of `3e31ad1` plus 80 candidate files.)

The output manifest differs from `3e31ad1` in seven rows, all from this completion work (committed in `173ad7d`): `data/data_dictionary.csv` and `DATA_DICTIONARY.md` (QA-flag wording), `reports/phase08/validation_results.csv` and `data_quality_report.json` (502 checks), `temporal_split_config.json`, and the two sensor files. Every rebuild reproduced that candidate manifest exactly.

- The [saved audit reconciliation](audit_findings.md) maps 143 historical findings from ten returned lanes. The five lanes missing from it were completed on 2026-12-05; see section 3 of the [audit addendum](audit_findings_and_plan.md).

## Limits and ownership

The meters represent 130 households in Erbil. Neither unmet demand nor real transformer faults are observed. The synthetic labels are a development aid. The two regional datasets include overlapping homes. Some original collection dates, upstream fills and thermal constants cannot be independently reconstructed. Public release permissions remain source-specific. PERSON 02 owns the application dashboard. PERSON 03 owns the backend, agent, model selection and operational evaluation.

### Observed release results (2026-12-05)

| Check | Environment | Observed outcome |
|---|---|---|
| Pipeline | existing `.venv`, working tree | **502 validation checks passed** (490 dataset + 12 cross-file); 17 of 17 outputs identical to the previous version |
| Tests | existing `.venv`, working tree | **185 passed, 1 skipped** (`pytest -q -rs`). The skip: `test_matches_prototype_pins`, because `GRIDMIND_DATA` was not set. (Correction of 2026-12-06: the prototype data folder is on this machine; with `GRIDMIND_DATA` pointing to it the suite gives 186 passed, 0 skipped.) All 75 raw-file fingerprints matched. |
| CI commands ×2, copy A | fresh venv | pipeline exit 0, 502 checks; **185 passed, 1 skipped** (same prototype skip); manifest diff empty; 17/17 outputs match their manifest hash; run 1 and run 2 manifests identical and equal to the working-tree manifest |
| CI commands ×2, copy B | fresh venv | pipeline exit 0, 502 checks; **148 passed, 38 skipped** (37 raw files kept out of git for size or licence, plus the prototype check); manifest diff empty; 17/17; both runs identical to the working-tree manifest |
| Output manifest | both | normalized SHA-256 of `data/output_manifest.csv`: `2d635d7298e7512e498163c86cffc154431f11076677574329f6c73f897422d4` |
| Development experiments | fresh venv, copies A and B | `forecast_experiments.py` and `airport_coverage.py` reproduced the four score CSVs, the validation chart and the coverage CSV byte for byte against the working tree |
| Recomputed from rows | fresh venv, copy B | 2023 MAE 357.97 (reference) / 383.41 (seven-day mean) / 340.17 (cycle-lag challenger), 6.63% lower than the mean; 130 raw readings on 2023-12-16 sum to 2,741.886 kWh; prediction files end 2023-12-31 (no reserved date) |
| Owner demo | fresh venv, copy A | `owner_demo.py` printed 2,741.886 kWh source total, forecast 2,816.7, baseline 2,483.0, asset TX-SYN-01 flagged synthetic; `reference_forecast.py --target 2024-01-05` refused |
| Portable presentation | local PowerPoint | rendered all 11 slides; every number checked against the CSVs; no change needed |
| Hosted CI | GitHub Actions, windows-latest | not run when this table was written; **green** since: `173ad7d` (run 47559615821), `1a2f3a8` (47563557281), `1bc4c54` (47616606381) and `main` at `95b779b` (47617810801), each rebuilding the data, running the tests and checking the dataset version (update of 2026-12-06) |

Earlier claims ("170 passed", "132 passed, 38 skipped", "496 checks", manifest `b8138c3f…`) describe older states and were not reproduced here: the suite and validator have grown since, and the 170-test run needed the prototype folder.

**Status:** PERSON 01 implementation and verification complete; pushed to public `main` with hosted CI green (2026-12-06). Final model evaluation on fresh data and teammate sign-off are outside this completion.
