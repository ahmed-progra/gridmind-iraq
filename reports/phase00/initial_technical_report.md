# Phase 00 — Initial Technical Report

**Project:** GridMind Iraq · **Role:** PERSON 01 (data engineering & data preparation)
**Date:** 2026-11-30 · **Companion:** [project_inventory.md](project_inventory.md)

## 1. Phase status

**Completed.** Every Phase 00 deliverable exists and was checked by running it
(§4). Commits use the repo-local git identity you provided; no global git
setting was changed.

| Master-prompt deliverable | Where |
|---|---|
| Initial Project Inventory | `reports/phase00/project_inventory.md`, `data/raw/raw_manifest.csv` |
| Data Workspace | this repository: `data/raw/`, `scripts/`, `tests/`, `reports/` |
| Environment Setup Instructions | `README.md` (Setup), `requirements.txt` |
| Initial Technical Report | this file |

## 2. Work performed

1. Searched the PC for the files named in the project brief. The session folder
   (`Desktop\F and A`) was empty; all six named datasets — and about 25 more —
   were found in two earlier Codex workspaces under `Documents\Codex\`.
2. Profiled every CSV read-only: rows, columns, types, missing values, ranges,
   duplicates, encodings.
3. Had two independent read-only reviews done: one traced each file back
   through the scripts that built it (provenance); one mapped what the team
   prototype reads and expects (data contract).
4. Created this workspace: its own git repo, `.gitignore`, `.gitattributes`, and
   a `uv` virtual environment with pinned packages.
5. Wrote `scripts/snapshot_raw_data.py` and copied 61 files (108.1 MiB = 113.4 MB) into
   `data/raw/`, each with a SHA-256 fingerprint and provenance labels.
6. Wrote `tests/test_raw_manifest.py`: it proves no raw byte has changed, and
   that the Erbil files equal the ones the prototype pins.
7. Wrote `README.md`, the inventory and this report.

## 3. Files created

`.gitignore`, `.gitattributes`, `requirements.txt`, `README.md`,
`scripts/snapshot_raw_data.py`, `tests/test_raw_manifest.py`,
`data/raw/**` (61 files + `raw_manifest.csv`),
`reports/phase00/project_inventory.md`, `reports/phase00/initial_technical_report.md`.
Nothing outside `Desktop\F and A` was modified.

## 4. Real results (measured on 2026-11-30)

| Check | Result |
|---|---|
| Files snapshotted | 61 (108.1 MiB = 113.4 MB); 5 large originals (92.3 MiB = 96.8 MB) kept out of git |
| Second snapshot run | 0 copied, 61 already identical |
| Independent hash check (Windows `Get-FileHash`, 4 files) | 4 / 4 match the manifest |
| Snapshot vs hashes recorded at download (erbil.xlsx, ESHED xlsx, 9 COSIT workbooks) | 11 / 11 match |
| Erbil CSVs vs the prototype's pinned hashes | 4 / 4 identical |
| `pytest` in `.venv` (`GRIDMIND_DATA` set) | 62 passed: 61 raw-file fingerprints + 1 prototype contract |
| `.venv` (uv, Python 3.12.10) | 111 packages installed; imports confirm every pin in `requirements.txt`: numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, pandas 3.1.2, matplotlib 3.11.2, seaborn 0.13.2, openpyxl 3.1.5, pytest 9.2.0, jupyterlab 4.6.6 |

Key dataset facts (full table in the inventory):

| Dataset | Measured facts |
|---|---|
| Erbil households | 259,350 rows = 130 homes × 1,995 consecutive days (2020-01-01 → 2025-06-17); household IDs run 1–149 with 19 gaps; 471 zero readings; no blanks, no negatives |
| Erbil daily total | 1,995 rows; equals the sum of the 130 homes on every date; 718–5,788 kWh/day (median 3,055) |
| NASA POWER weather | 4 cities × 4,018 days (2015–2025), complete |
| Erbil "station" weather | 2,003 rows for 1,995 dates; only 735 distinct daily profiles |
| ESHED-38 | 70,718 rows = 38 houses × 1,861 days |
| Transformer oil | 8 samples — the brief's "approximately eight" is confirmed |
| Official statistics | annual only (EIA 1980–2025; COSIT 2015–2024; MOE via Iraq Energy Monitor 2010–2025) |

## 5. Data-quality findings (to resolve in Phase 02, before any modelling)

1. **The "station" weather cannot be trusted.** No station name, location or
   instrument is recorded. 726 of its 735 daily profiles recur, identical, in
   other years — real daily weather never repeats like that. Minimum exceeds
   maximum on 455 pressure, 20 temperature, 6 humidity, 10 wind and 4 gust rows,
   and the solar columns are physically implausible: the daily total labelled in
   MJ has a median of 178, about five times the most sunlight a square metre
   receives in a day (roughly 33 MJ, the highest value in NASA's Erbil series),
   and the instantaneous kW column reaches 311 where about 1.4 is the physical limit.
2. **ESHED is not extra data.** Each of its 38 houses matches one Erbil household
   (IDs 107–149) within 0.005 kWh on 1,222–1,584 of 1,861 days. Treating them
   as more homes would double-count the same houses.
3. **The forecasting target may be partly smoothed.** 65,372 readings (25.2%) are
   not whole multiples of 0.01 kWh (e.g. 17.376666…), which is what dividing a
   multi-day meter reading across days would produce. Separately, the earlier
   package states — without a link to the publisher's page — that the authors
   filled about 2% of readings from neighbouring weeks, unflagged. Both matter:
   a smoothed target is easier to "predict", and values filled from later weeks
   can leak future information into lag features.
4. **471 zero readings** — real absences or outages, or meter problems? Unknown.
5. **Encoding:** every CSV starts with a UTF-8 byte-order mark and uses CRLF line
   endings → always read with `encoding="utf-8-sig"`.
6. **Coverage and reliability of statistics:** COSIT excludes the Kurdistan
   Region (so it says nothing about Erbil); the MOE tables come through a
   third-party compilation never checked against the Ministry PDFs; the KRSO
   generator table was hand-typed from a PDF that was not kept; the IOM survey
   licence is not recorded; no download dates exist for any source.
7. **Transformer data is a showcase, not a training set:** 8 samples, no dates or
   transformer IDs, rows 1 and 8 nearly identical, described by the authors as
   "samples prepared for training".
8. **For PERSON 03 (not ours to fix):** the prototype's 2024–2025 holdout is not
   blind — those actuals ship with it and its API reveals them.

## 6. Technical decisions and why

| Decision | Why, in plain words |
|---|---|
| Separate git repo inside `F and A` | The Desktop is itself a git repo full of personal files; a separate repo keeps the data layer's history clean and safe to share. |
| Copy, never move; fingerprint every file | Proves later that every analysis used exactly the bytes that were downloaded, and leaves the earlier workspaces intact as evidence. |
| Large originals outside git, but inside the manifest | GitHub refuses files over 100 MB and warns above 50 MB; the fingerprint still locks them. |
| `.gitattributes` with `-text` for raw data and CSVs | Git on Windows may rewrite line endings; that changes bytes and would break every fingerprint, including the prototype's. |
| numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1 pinned to the prototype's versions | One environment runs both our data code and PERSON 03's models, so numbers reproduce. |
| Snapshot script uses only the Python standard library | It must work before any package is installed, on any teammate's PC. |
| Raw labels `kind` and `nature` in the manifest | The brief requires every file to say whether it is measured, official, modelled, survey, computed or of unknown origin — never mixed silently. |
| NASA POWER as the working weather source; station data quarantined | Evidence in §5. NASA POWER is documented and complete — but it is *modelled*, not measured, and is labelled that way. Phase 01 checks alternatives. |
| ESHED used only for the attributes of its 38 homes | It duplicates existing households (see §5.2). |
| The prototype is left untouched | Under the new team split it is PERSON 03's code, and changing its data would break its hash checks. |

## 7. Remaining problems

- **Licences and descriptions** of the held datasets still rest on the earlier
  package's text → Phase 01 (running) checks them against the publishers.
- **Target smoothing / imputation** (§5.3) → Phase 02.
- **No equipment sensor time series** → Phase 01 search, then Phase 06.

## 8. Next phase

**Phase 01 — dataset research** is running: four research lanes (provenance of
what we hold and Iraqi/Kurdistan sources; consumption benchmarks; transformer
and equipment data plus operating ranges from standards; weather), each followed
by an independent checker that re-opens every source. Output:
`reports/phase01/`.

**Phase 02 — data audit** (`01_data_audit.ipynb`) will start from these questions:

1. Do the 25.2% "odd-decimal" readings come in runs of equal values (multi-day
   readings spread evenly)? Which readings were filled by the authors?
2. Which household IDs are missing, and do the zero readings cluster by home or date?
3. Which Erbil home matches each ESHED house, and where do they disagree?
4. Is NASA POWER internally consistent for Erbil (and against nearby Mosul)?
   Which time standard do its daily values use?
5. How much of the station data, if any, is salvageable?

## 9. Integration status

- **PERSON 03 (AI, backend, integration):** can already rely on `data/raw/` and
  `raw_manifest.csv`. The 4 shared Erbil CSVs are byte-identical to what the
  prototype pins, so nothing it does breaks. No cleaned or forecasting-ready
  dataset exists yet (Phases 03 and 07). Two warnings for PERSON 03: the holdout
  is not blind (§5.8), and author-filled values may leak into lag-1…7 features
  (the prototype already has a lag-8 sensitivity check).
- **PERSON 02 (frontend):** nothing to visualise from this phase. Available now
  for dashboard context: annual national and governorate statistics with units
  (inventory §2). Metric and KPI definitions arrive with the Phase 09 handoff.
  *Later correction (2026-12-05): these statistics stayed context files; no
  dashboard table was built from them (Phase 02 §5, DATA_HANDOFF.md).*

## 10. What this phase teaches

- **Inspect before you trust.** The earlier package's own VERIFICATION.md missed
  several station defects, and nobody had checked the dataset's licence against
  the publisher's page.
- **A fingerprint (SHA-256) is how data engineers prove "same file".** It is
  cheap, and it turns "I think this is the original" into a fact anyone can re-check.
- **Raw and processed data live apart.** Raw stays exactly as received;
  everything else is rebuilt from it by code, so any step can be repeated and audited.
