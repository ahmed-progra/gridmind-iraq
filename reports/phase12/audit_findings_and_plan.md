# Audit addendum: what is still open

This note adds to [audit_findings.md](audit_findings.md) and the [completion record](improvement_plan.md). It does not replace them. Those two files already map all 143 audit findings from the 10 finished lanes to the current files. This note lists only what they leave open, set against the owner's five decisions of 2 December 2026.

Snapshot: branch `codex/person01-completion` on top of `3e31ad1`, uncommitted, 4 December 2026. Update 2026-12-06: this work is committed, pushed and merged to public `main`, and hosted CI passes; what is still open is in sections 4 and 6. F-numbers are IDs from the original audit run; `audit_verdicts.csv` keys findings by `lane` + `finding_index`.

## 1. The owner's five decisions

| Decision | State | What is left |
|---|---|---|
| Scope: data layer plus reference forecast | Done. The reference stays weather-free and labelled as a reference. The cycle-lag model (340.17 kWh MAE in 2023) is labelled as an experimental challenger for PERSON 03. | Nothing for PERSON 01. |
| Test period stays sealed | Kept for this candidate: all new scoring ends 2023-12-31, and `reference_forecast` refuses test dates. Earlier history did use the test dates (see section 2). | Keep the disclosure in the deck and Q&A. Do not score the 534 days again. |
| MIT licence | Done in `8f1fed6`. | None. |
| Push to main + GitHub Actions | Done. CI passed on `main` (`8f1fed6`..`3e31ad1`); this work was then committed, pushed and merged to `main`, with CI green on every pushed commit (update of 2026-12-06). | None. |
| Slide deck | Done twice: the online deck (2026-12-03) and `gridmind_person01.pptx` (11 slides). | Make sure both show the same numbers before presenting. The `.pptx` has the newer evaluation disclosure. |

## 2. Test-period history, said plainly

Before 2 December, the test dates were used: commit `ed36442` reported a 534-day test score, and the code-core audit lane re-scored the reference and baselines on those days (finding F68: the ridge was worse than `baseline_mean7` there). The candidate discloses this, and it is the right call. For judges: the 534 days are no longer a clean blind test. A truly independent score needs data after 2025-06-17.

## 3. The five missing lanes: completed 2026-12-05

The audit run `wf_888bbe91-6eb` was inspected once (its `journal.jsonl`). It was not running. Two lanes had finished with every finding verified by a second reviewer: `compliance-00-03` (9 findings) and `code-rest` (8). `numbers-early` and `numbers-final` had started but returned nothing, and `numbers-mid` never started. Rather than relaunch reviewer groups, the three number lanes were done directly, one at a time, by recomputing each figure from the rows. Every finding below was re-checked against the finished local tree. Test-period rows were only counted; no forecast was scored on them.

### 3.1 compliance-00-03 (from the workflow, all confirmed or partly confirmed)

| # | Finding | Fix | Evidence |
|---|---|---|---|
| C0 | Section-4 datasets (Babylon DGA, EIA, COSIT) plus IOM and geoBoundaries had no Phase 01 record or score; the context row mixed scores | Five candidate records and scored rows added (51, 69, 51, 47, 59); §4 gives each dataset its own row | `reports/phase01/dataset_sources.json`, `dataset_comparison.csv`; scores = Σ weight × score / 5 |
| C1 | `qa_iqr3_high` was handed to PERSON 02 as "outlier readings", but it is a whole-history flag (350 of 497 in 2020) | Handoff and dictionary relabel it a rough whole-history QA marker, not an alarm. No new column was added: the rolling-window investigation stays in Phase 04 §5.3 | per-year recount 350/53/9/14/65/6 |
| C2 | Meter-day convention stated as fact | Recorded as an assumption in DATA_SCHEMA, dataset_schema.json, the cleaning report and DATA_HANDOFF limitation 2 | publisher text: "difference between the readings of consecutive days" |
| C3 | No consecutive-missing-period analysis | Gap runs added to Phase 02 §3: GHCNh 2021-02-20, **2023-11-26 → 12-02 (7 days)**, 2025-03-21; households and ERA5 have none | computed from `clean_weather.csv` |
| C4 | Station score did not follow its rule (49.9) | Notebook fixed (all five min/max pairs; GHCNh validity on present values; oil provenance 0.75) and re-executed: **44.2**, oil 87.5; component definitions written into the JSON | `jupyter nbconvert --execute notebooks/01_data_audit.ipynb`; only `data_quality_report.json` changed in phase02 |
| C5 | ESHED profiles and context tables skipped by the audit | ESHED profile added (38 × 11, `sigle` 2); context tables declared out of scope; the Phase 00 promise to PERSON 02 corrected | Phase 02 §5, Phase 00 §9 |
| C6 | "measured" oil samples and "~2% author-filled" labels | Oil = nature unknown (schema, raw manifest, snapshot script); household label states 240 rule matches and 3,212 flags | recount 240 / 3,212 |
| C7 | Phase 01 report contradicted completed downloads | Status, §4 statuses, §8 URL (adds rh max/min), size 151 MB (was "~157"), §9 cleaned, `already_have` for six ids | `download_manifest.csv` bytes sum 151,372,490 |
| C8 | "4 tests" in the cleaning report | 5 tests, fifth listed | `grep -c "^def test" tests/test_cleaning.py` → 5 |

### 3.2 code-rest (from the workflow, all confirmed or partly confirmed)

| # | Finding | Fix | Evidence |
|---|---|---|---|
| R0 | Zeroing QA flags passed all validator checks | Three household relations + daily `qa_homes_*` cross-check | `tests/test_data_validation.py` (flag flips, zeroed daily counts) |
| R1 | Partial run left a green `overall_pass`; `--from dictionary` skipped validation | `run_pipeline` sets `overall_pass=false` before data steps; late starts run `validate` first | `tests/test_data_pipeline.py::test_partial_run_clears_the_health_badge…` |
| R2 | Labels ignore thermal lag | Documented, with circularity of thresholds vs labels; recomputed: 216 normal-labelled hours > 2 K, 119 > 5 K, max 28.9 K (lane estimate 239) | Phase 06 doc §6 |
| R3 | `snapshot_raw_data.py` re-locked whatever it found | Refuses a source whose hash differs from the manifest | `tests/test_download_external.py::test_snapshot_refuses…` |
| R4 | Open-Meteo re-download cannot match the pin | Documented: the archived copy is the copy of record | `pipeline_documentation.md` §4 |
| R5 | `--out` ignored for ETT; silent event shortfall | ETT follows `--out`; shortfall logged | `tests/test_sensor_data.py::test_out_folder…` |
| R6 | `http.client` errors crashed `download_external.py` | Caught and reported | `tests/test_download_external.py::test_network_protocol_error…` |
| R7 | Wrong descriptions / shifted ambient passed | Two sensor relations | two new `FAULTS` entries |

### 3.3 numbers-early (done directly)

Recomputed from raw rows: 259,350 rows, 19 absent IDs, 471 zeros in 32 homes in 103 runs (56 single, longest 186 days, home 38), 98.85% on the 0.002 kWh grid, 2,975 off-grid, 240 rule matches, 497 IQR flags in 74 homes, monthly and weekday means, yearly means, the whole flag-by-year table, 6,196,794.864 kWh, ERA5/NASA bias and MAE, the airport hour counts (1,819 / 1,808 / 410 / 20). All matched. Confirmed and fixed: Phase 00 "108.1 MB" is MiB (113.4 MB). This pass corrected only the inventory heading; the other three places were corrected in section 3.6. Also confirmed and fixed: Phase 00 still called the oil samples measured, and the Phase 02 summer-peak sentence stated the generator explanation as fact (now one possible explanation).

### 3.4 numbers-mid (done directly)

Every 2022 and 2023 MAE in `validation_metrics.csv` and the Phase 07 table was recomputed from the exported `validation_predictions.csv` and `comparison_predictions_2022.csv` (365 aligned dates each; actuals equal the forecasting table): 357.97 / 383.41 / 340.17 / 751.41 kWh for 2023, 410.40 / 431.42 / 366.56 for 2022, plus RMSE, MAPE, WAPE and skill. EDA headline figures (−26.9%, −258 kWh/yr, 117 homes, median −26%, 42% top-20 share, winter/summer 1.20 → 1.64, weekday shares, correlations, skew, home means) and Phase 06 totals (4,145 = 4.72%, 93.2% normal) matched. No confirmed finding.

### 3.5 numbers-final (done directly)

Confirmed and fixed: validation counts were stale after the new rules (496 → **502**, 485 → 490 dataset checks, 11 → 12 cross-file, 18 → 20 named faults, per-table counts) in DATA_HANDOFF, pipeline_documentation, Phase 08 and Phase 11; "14%" neighbour-mean share is 13% (427 of 3,212) in the Q&A, final report and handoff. Recomputed and correct: 0.05% / 0.40% shares (mean of daily shares), the 22.5% daily maximum (an input statistic), 30.6% decline, 14.1% train-to-validation fall. The 11-slide PowerPoint was rendered with PowerPoint (11 PNGs) and every number checked against the CSVs, including the 14-day chart and "726 of 735" profiles; no change needed. The test and rebuild counts in `improvement_plan.md` were replaced with the counts observed on 2026-12-05 (see that file).

### 3.6 Second self-review (2026-12-05)

The owner asked for the work to be rated out of 10 and fixed until nothing remained. A read-only self-review of the finished candidate found defects that the earlier passes had missed or introduced. Each fix below was re-checked against its source.

| # | Finding | Fix | Evidence |
|---|---|---|---|
| S1 | Phase 00 still gave binary sizes as decimal MB in three places (`108.1 MB`, `92.3 MB`). Section 3.3 had called this fixed after only the inventory heading changed. | All four places read `108.1 MiB = 113.4 MB` and `92.3 MiB = 96.8 MB`. The inventory notes that `source_files/` gained two downloads on 2026-12-01 and now holds 7 files (180.0 MiB = 188.7 MB). | `raw_manifest.csv`: 61 files = 113,392,296 bytes, 5 source files = 96,808,343 bytes; `download_manifest.csv` rows for `eia930_ERCO.xlsx` and `ember_generation_yearly_global.csv` |
| S2 | Four documents said "36 candidates", but `dataset_sources.json` holds 41 records. | The Phase 01 summary table adds the 5 held datasets (41 = 26 verified, 13 partly verified, 2 unverified). The final report and checklist say 41: 36 researched and independently re-checked, plus 5 held datasets. | `verification_status` counts in `dataset_sources.json`; 41 rows in `dataset_comparison.csv` |
| S3 | Phase 09 (twice) and Phase 10 still gave 441 checks. | Phase 09 labels 441 as its own state and points to the current 502; Phase 10 says 502. | `reports/phase08/validation_results.csv`: 502 rows, all passed |
| S4 | The brief's section-12 completion parts were missing from Phases 07, 08 and 11, and Phase 06 lacked integration status and next phase. | Nine-part completion tables added to all four reports. Phase 06 now states Completed. A false claim in the first Phase 07 draft ("fixed before any result") was replaced, because commits `ed36442` and `ace8457` had reported test-period scores. | brief section 12; test counts from `pytest --collect-only` (183 tests) |
| S5 | The README layout omitted `reference_forecast.py`, `forecast_experiments.py`, `owner_demo.py`, `airport_coverage.py` and `reports/phase12/`, and gave no commands for the phase-12 evidence. | Layout lines added, plus a "Reproduce the development evidence" section with the files each command writes and its expected result. | Re-run: forecast 2,816.7 kWh, baseline 2,483.0, actual 2,741.9; source total 2,741.886; airport coverage 1,828 and 1,808 of 1,995 days |
| S6 | The online judge deck still said 441 checks, "scored on all 534 days" and "never used for a modelling decision". It also said "No public Iraqi transformer data exist", stated the generator explanation as fact, gave an unsupported "~9 kWh/day" leak figure, said "36 sources" and "726 of 735 days". | Nine slides corrected: 502 checks and the exact log lines; the test period described as reserved, with the earlier audit disclosed; "no public Iraqi transformer telemetry found", with the closest Iraqi data named; the generator effect described as a possibility; the leak figure removed, because its effect on error is unknown; 41 candidates; daily profiles, not days. | deck version `1796472056-95a1`; all 11 slide files re-read and scanned for the old wording |

### 3.7 Five-lane review, run inline (2026-12-05)

The read-only review workflow (`wf_95b3e4d5-730`: numbers, code, brief compliance, honesty, handoff) stopped twice at the usage limit before any lane reported. The same five lanes were then run directly, with scripts for links, paths, CLI flags, column names and metric values.

| # | Finding | Fix | Evidence |
|---|---|---|---|
| R1 | `reference_forecast.py --target 2024-01-05` refused the reserved date with a raw Python traceback. | The command line turns the three input errors (reserved date, date outside the table, under a year of history) into an argparse error with exit code 2. New test `test_command_line_refusal_is_a_clean_error`. | Exit 2 with one-line message; 2023-12-16 still 2,816.7 kWh |
| R2 | `pipeline_documentation.md` §4 showed `AssertionError: join changed the number of days`; the code now raises `ValueError: weather and consumption must cover the same local days`. | Example message updated. | `src/data_cleaning.py` `run()` |
| R3 | Brief §10 asks for common errors per script; the phase-12 commands had none. | README "Common errors" table: missing scikit-learn, reserved date, date outside the table, under a year of history, missing processed tables. Each message was produced by running the command; the first valid target is 2021-04-01. | `--target 2021-03-31` refused (364 days), `2021-04-01` accepted |
| R4 | `project_inventory.md` said the holdout "has never been scored" without saying that referred to the prototype. | Now says the prototype has not scored it, and points to the disclosure of the later audit. | `final_data_report.md` §3 |
| R5 | Two mild overclaims: "A test proves it" (technical Q&A B9) and "exact reproduction is only guaranteed locally" (README, echoed in `ci.yml`). | "A test checks it"; "verified only in the pinned local environment"; CI comment aligned. | — |

Checked and clean: all markdown links and repository paths (the four `data/manifest.json`-style hits are paths in the prototype's repository); every documented CLI flag exists; every backticked column exists or is a stated contract field; all 2022/2023 MAE, RMSE, MAPE, WAPE, skill and paired-interval figures in the docs and the local deck match `validation_metrics.csv` and `paired_mae_intervals.csv`; per-table check counts (51, 32, 96, 12, 502) match `validation_results.csv`; sensor totals match `generation_metadata.json`; no empty or placeholder files; no leakage in `forecast_experiments.py` (all engineered inputs end at t−1, scalers fitted on training rows only, only 2020–2023 read). Re-verified after the fixes: working tree, copy A and copy B (see `improvement_plan.md`).

### 3.8 Skill-driven review and restructuring (2026-12-05, after commit `173ad7d`)

The owner installed third-party review skills and asked for all of them to be used. Each skill file was read before installation.

| Skill | What it did | Result |
|---|---|---|
| thermo-nuclear code quality review | 2 review lanes over `3e31ad1..173ad7d`, one skeptic per finding | 9 findings, 6 refuted; 3 fixed: the validator's copy of the sensitivity-day rule now calls `forecasting_dataset.sensitivity_mask` (calendar-day shift); warm-up length read from the trailing digits of the column name; two unreachable fallbacks removed from `generate_sensor_data.simulate_asset` |
| security-audit (guidance mode, read-only) | trust boundaries: downloads, snapshot, raw hashes, parsers, CI, pins | no finding that crosses a boundary; hardening applied: CI actions pinned to commit SHAs (`checkout` v4.4.0, `setup-python` v5.6.0, the commits their major tags pointed to) and `permissions: contents: read`. The skill's full-audit validators refuse to run on Windows Node by design (no `O_NOFOLLOW`). 2026-12-08: full-mode run, quick profile, validators on Node 22 in WSL Ubuntu: 9 coverage units covered, 0 confirmed, 0 needs-validation, 2 candidates rejected (unpinned first download over HTTPS; CI pip without hashes, read-only token and no secrets). Run files kept outside the repo in `~/security-audit-skill/gridmind-iraq/run-1/` |
| improve-codebase-architecture + codebase-design | hot-spot exploration, HTML report with four deepening candidates | implemented: (1) `src/catalog.py` owns every dataset's path, time column and read convention plus the airport station reader, and every module reads through it; (2) `reference_forecast.py` owns the reference model (`reference_model()`) and the reserved-period guard (`require_development`, `DEVELOPMENT_END`), reused by `forecast_experiments.py`; (3) `retained_features()` reads its decision file once per process; (4) the four GHCNh readers share `catalog.station` while keeping their own aggregation and quality policy |
| create-verification-skill | generated `.claude/skills/verify-gridmind/` (doctor, evidence recorder, four feature journeys) | proved end to end; a deliberately wrong expectation fails |
| grill-me / grilling, domain-modeling | interview loop | not run: the owner chose "do everything" instead of an interview |
| migrate-oxlint-config | — | not applicable: no JavaScript or TypeScript in the repository |

Acceptance bar for every change: all outputs byte-identical. Evidence in `logs/verify/after-refactor/` (local, gitignored): pipeline 502/502 with 17 identical outputs and an unchanged manifest; `forecast_experiments.py` and `airport_coverage.py` rewrote `reports/phase12/` with no byte change; forecast 2,816.7 kWh for 2023-12-16; 2024-01-05 still refused. An independent review workflow found no regression (every replaced read was re-run old against new on the real files); its one confirmed finding, that writers still hard-coded their paths, was fixed by routing all writers through the catalog too, and everything was re-proved (`logs/verify/final/`). Fresh pinned venv, CI commands twice each: full working tree 185 passed / 1 skipped; clean clone of `173ad7d` plus the 25 changed files 148 passed / 38 skipped; 502/502 checks and 17/17 identical outputs in every run.

## 4. Open items that need the owner's decision

| Item | Finding | Why it needs the owner |
|---|---|---|
| Every public commit carries a personal Gmail address as author. | F10, F90 | Changing it means rewriting public history and force-pushing. Future commits can use a GitHub no-reply address instead. |
| 20 MB of unused raw `ETTm1.csv`/`ETTm2.csv` are tracked in git, with no licence note in that folder. | F131 | Deleting them is a repository-content decision. They are CC BY-ND files. |
| The data repo shares the GitHub name and description with the team prototype. | F73, F83 | Repository naming is a team decision. |
| ~~`.gitignore` has no rules for secrets such as `.env`. No `CITATION.cff` file.~~ Done 2026-12-06. | F82, F132 | — |

## 5. Handed to PERSON 02 / PERSON 03 (not PERSON 01 work)

These are recorded under group I of `audit_findings.md`. They are listed here so the handoff meeting covers them:

- per-day forecast uncertainty (`lower_kwh` / `upper_kwh` are still null): F4, F98, F120
- forecasting a day that is not yet in the table ("tomorrow"): F47, F69
- validating incoming partial batches (the validator accepts full release tables only): F8, F135
- alert rules, alert records, maintenance tickets and the asset register with locations: F5, F6, F53, F54, F136
- a training-cutoff field in the forecast record, and an agreed `evidence_ids` vocabulary: F35, F48, F134

## 6. Suggested order

1. ~~Owner reviews the candidate diff and commits it on the branch.~~ Done 2026-12-05 (`173ad7d`).
2. ~~Add the `.gitignore` and `CITATION.cff` items from section 4.~~ Done 2026-12-06.
3. ~~Run the five missing audit lanes~~ Done 2026-12-05 (section 3).
4. ~~Merge to `main` and push when the owner decides. Check that hosted CI passes.~~ Done 2026-12-06; CI green.
5. ~~Owner decides the commit identity, the ETTm files and the repository name.~~ Decided 2026-12-08: keep history as is, keep the unmodified ETTm files with a licence note (`data/raw/equipment/README.md`, closes F131), keep the name `gridmind-iraq`.
6. Walk PERSON 02 and PERSON 03 through section 5.
