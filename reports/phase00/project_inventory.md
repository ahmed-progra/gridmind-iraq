# Phase 00 — Project Inventory

**Date:** 2026-11-30 · **Owner:** PERSON 01 (data layer)
**Method:** read-only inspection of the machine; a pandas profile of every CSV;
SHA-256 hashing; two independent read-only reviews of the earlier sessions'
files and of the scripts that built them. Numbers below are measured, not
copied from earlier documentation.

## 1. Where things are

| Location | What it is | Status |
|---|---|---|
| `Desktop\F and A\` | This workspace — the PERSON 01 data layer | Own git repo on `main`, created in Phase 00 |
| `Desktop\` | A git repo with 0 commits that holds only personal files | Not project-related; never touched |
| `Documents\Codex\2026-11-26\i-x20\` | Earlier data-collection package (built 2026-11-27/29) | Source of our raw snapshot; left unchanged |
| `Documents\Codex\2026-11-29\i-h\outputs\gridmind-iraq\` | Team prototype: forecast, question router, API, SQLite | Git repo, branch `implementation`, 34 files staged, 0 commits, remote `github.com/ahmed-progra/gridmind-iraq`; PERSON 03's code; left unchanged |

### 1.1 The earlier data package (i-x20)

- `outputs\GridMind_Expanded\` — 31 data files (`data\`, `additional_data\`),
  18 COSIT workbooks, documentation (sources.csv, provenance.csv, inventory
  files, START_HERE.md, VERIFICATION.md), HTML readers and review workbooks.
- `work\` — the original downloads and the scripts that produced every CSV
  (`erbil.py`, `tables.py`, `extra.py`, `finish_data.py`, `expand\expand_data.py`, …).
- A re-hash of all 54 delivered files matched the package's own inventory.
- **No access or download date was recorded for any source.** File timestamps
  show 2026-11-27 (main pack) and 2026-11-29 (additional data).

### 1.2 The team prototype (gridmind-iraq)

- Forecasts tomorrow's **total** kWh for the 130-home Erbil sample (1-day horizon).
- Ridge regression was selected on 2022 tuning folds (MAE 388.8 kWh against
  457.7 kWh for the best simple baseline, a 7-day median). 2023 was used for
  prediction intervals. The prototype itself has not scored the 2024-01-01 → 2025-06-17
  holdout (state at Phase 00; a later PERSON 01 audit did, see
  [final_data_report.md](../phase11/final_data_report.md) §3).
- Reads 5 CSVs with Python's `csv` module (no pandas) and pins their raw-byte
  SHA-256 in `data/manifest.json`. Four of them are in our snapshot, byte-identical.
- Has no anomaly detection, alerts, maintenance tickets or frontend yet.

## 2. Raw snapshot — `data/raw/` (61 files, 108.1 MiB = 113.4 MB)

Every file is a byte-identical copy, checked twice: by the snapshot script and
by Windows `Get-FileHash`. Full SHA-256 values, byte sizes and source paths are
in `data/raw/raw_manifest.csv`. Licences are quoted as the earlier package
recorded them; Phase 01 verifies them against the publishers' pages.

### electricity/ (4 files)

| File | Rows × cols | Coverage | Kind · nature | Licence (as recorded) |
|---|---|---|---|---|
| erbil_household_daily.csv | 259,350 × 4 | 130 homes × 1,995 days, 2020-01-01 → 2025-06-17 | extract · measured | CC BY 4.0 |
| erbil_sample_daily.csv | 1,995 × 4 | daily total of the 130 homes (equals their sum on every date) | derived · measured | CC BY 4.0 |
| eshed_daily.csv | 70,718 × 4 | 38 houses × 1,861 days, 2020-05-14 → 2025-06-17 | extract · measured | CC BY 4.0 |
| eshed_household_profiles.csv | 38 × 11 | survey attributes (occupancy, floors, rooms, windows, appliances) | extract · survey | CC BY 4.0 |

Source of all four: "Erbi-Red 2" v1 (DOI 10.17632/hppjx6bmw3.1) and "ESHED-38"
v2 (Mendeley dataset dkts3x2yh5), both by Truska Jaf and Ibrahim Ismael Hamarash.

### weather/ (6 files)

| File | Rows × cols | Coverage | Kind · nature | Licence (as recorded) |
|---|---|---|---|---|
| weather_Erbil.csv (Baghdad, Basra, Mosul alike) | 4,018 × 7 each | daily 2015-01-01 → 2025-12-31, no gaps | extract · modelled | not recorded |
| erbil_station_daily.csv | 2,003 × 21 | 1,995 dates; 8 extra rows where a date carries several different profiles | derived · **unknown_origin** | CC BY 4.0 (inherits Erbi-Red 2) |
| erbil_station_quality_flags.csv | 2,003 × 11 | flags computed by the earlier session | derived · computed | n/a |

The four `weather_*.csv` files are NASA POWER daily point data (T2M °C, RH2M %,
ALLSKY_SFC_SW_DWN kWh/m²/day). The "station" file is the 19 weather columns
embedded in every row of erbil.xlsx; no station name, location or instrument is
recorded anywhere.

### equipment/ (1 file)

| File | Rows × cols | Coverage | Kind · nature | Licence (as recorded) |
|---|---|---|---|---|
| transformer_oil_samples.csv | **8** × 10 | 8 oil samples: H2, CO, C2H4, C2H6, CH4, C2H2, CO2, H2O (ppm) + published fault class; no dates, no transformer IDs | transcribed · nature unknown ("samples prepared for training"; corrected 2026-12-05) | CC BY-SA 4.0 |

Source: Alsobhani, Alwash & Abdul Rahaim (University of Babylon), IJIES 19(1)
2026, DOI 10.22266/ijies2026.0131.39, Table 3. The transcription was checked
against the PDF (all 64 numbers and 8 labels match).

### statistics/ (16 data files + 18 original workbooks)

| File | Rows × cols | Coverage | Kind · nature | Source |
|---|---|---|---|---|
| eia_iraq_electricity.csv | 3,584 × 12 | annual 1980–2025 | extract · official | U.S. EIA international data |
| eia_national_trends.csv | 275 × 5 | annual 1980–2025 (GW, TWh) | derived · official | EIA |
| eia_federal_generation_2023.csv | 5 × 6 | 2023, federal Iraq | transcribed · official | EIA Iraq country analysis |
| official_sector_indicators.csv | 48 × 7 | 12 indicators × 2021–2024 | extract · official | COSIT |
| official_table_index.csv | 133 × 4 | catalogue of COSIT table headings | derived · documentation | COSIT |
| distribution_balances.csv | 89 × 15 | 2021–2024 by reporting area | extract · official | COSIT |
| gridmap_2022.csv | 18 × 6 | 2022 by governorate (3 Kurdistan governorates blank) | derived · official | COSIT |
| quarterly_generation_imports.csv | 6 × 5 | 2024-Q1 → 2025-Q3 (2024-Q2 missing) | transcribed · official | COSIT quarterly reports |
| governorate_load_supply.csv | 1,413 × 17 | annual 2010–2025, 15 federal governorates | extract · compilation | Iraq Energy Monitor, citing MOE reports |
| plant_generation.csv | 1,035 × 16 | annual 2010–2025, 92 plants | extract · compilation | Iraq Energy Monitor, citing MOE reports |
| private_generators_2021.csv | 10 × 10 | 2021, 5 areas | transcribed · official | KRSO PDF (hand-typed, PDF not kept) |
| location_electricity_survey.csv | 42,313 × 5 | rounds 3–23 (2019–2024), 2,311 places | extract · survey | IOM DTM Return Index |
| survey_rounds.csv / survey_codebooks.csv | 21 × 6 / 57 × 3 | round metadata, answer codes | extract · documentation | IOM |
| survey_by_governorate.csv | 175 × 5 | counts per round and governorate | derived · survey | IOM |
| iraq_governorates.geojson | — | ADM1 boundaries (2022) | extract · compilation | geoBoundaries (CC0 1.0) |
| official_workbooks/*.xlsx (18) | — | COSIT electricity 2015–2023, projects 2015 and 2017–2024 | original_source · official | COSIT |

COSIT tables cover Iraq **excluding the Kurdistan Region**, so they say nothing
about Erbil itself.

### prior_session/ (11 files)

Evidence from the earlier session, kept for provenance: erbil_daily_with_weather.csv
(daily totals joined to NASA POWER, 1,995 × 6), household_overlap_audit.csv
(ESHED vs Erbil comparison, 38 × 4), sources.csv, provenance.csv, inventory.csv,
expanded_inventory.json, boundary_metadata.json, agent_dictionary.json,
expanded_agent_dictionary.json, START_HERE.md, VERIFICATION.md.

### source_files/ (5 files, 92.3 MiB = 96.8 MB, kept out of git)

| File | SHA-256 (start…end) | Matches the hash recorded at download |
|---|---|---|
| erbil.xlsx (65,169,005 bytes) | b92d2ed9…7f1053 | yes (sources.csv) |
| eshed_verified.xlsx | 6af3eedd…1f9087 | yes (provenance.csv) |
| transformer_oil_samples.pdf | see manifest | source paper PDF |
| quarterly_generation_imports2025-Q1.pdf / -Q3.pdf | see manifest | COSIT reports |

Two later downloads were added to this folder on 2026-12-01 by `scripts/download_external.py`: `eia930_ERCO.xlsx` and `ember_generation_yearly_global.csv`. They are recorded in `data/raw/download_manifest.csv`, not in this snapshot, so the folder now holds 7 files (180.0 MiB = 188.7 MB).

## 3. Deliberately not copied

| Item | Why | Fingerprint / where to get it |
|---|---|---|
| `work\world.csv` (108,255,548 bytes) | EIA's global file; only the Iraq rows are used, already in eia_iraq_electricity.csv | SHA-256 `d1830e20b062c8d67dc50c62117c5dc0fc73579ce57593c6bba77829a0b93b26`, https://www.eia.gov/international/data/csv/electricity_annual.csv |
| `work\erbil_checked.xlsx` | byte-identical duplicate of erbil.xlsx | same SHA-256 as erbil.xlsx |
| `work\expand\iom_03…iom_23.xlsx` (21) | survey workbooks; the used columns are already in statistics/ | URLs and SHA-256 in statistics/survey_rounds.csv |
| `work\expand\chunk0…chunk87` (88) | pieces of the ESHED download, already reassembled into eshed_verified.xlsx | — |
| HTML readers, review / field-data workbooks, preview images | presentation material, not data | still in i-x20\outputs |
| Prototype files | PERSON 03's code and its own data copies | gridmind-iraq\data\manifest.json |

## 4. Environment

| Tool | Version | Notes |
|---|---|---|
| Python | 3.12.10 | system install; the workspace uses its own `.venv` |
| uv | 0.11.29 | creates `.venv` and installs `requirements.txt` |
| git | installed | workspace repo on `main` |
| Python packages | see `requirements.txt` | numpy, scipy, scikit-learn pinned to the prototype's versions |
| Jupyter | jupyterlab 4.6.6 (`requirements.txt`) | no notebooks exist yet; the first arrives in Phase 02 |
| Disk | 26.5 GB free on C: | snapshot uses 108.1 MiB (113.4 MB) |

## 5. Gaps found

1. **No real equipment sensor time series** — only 8 published DGA samples.
   GridGuard AI cannot be trained or fairly evaluated on that (Phase 01, then Phase 06).
2. **No trustworthy local weather observations** — the embedded "station" data
   has unknown origin and repeats across years; NASA POWER (modelled) is the
   working substitute.
3. **The Erbil dataset's description and licence were never checked against the
   publisher's page** — the claims exist only in the earlier package's own text.
4. **No Kurdistan Region electricity statistics** — COSIT excludes it.
5. **No independent consumption dataset** to test forecasting methods on.
6. **No access dates** were recorded for any source; from now on the snapshot
   manifest records when each file entered this workspace.
