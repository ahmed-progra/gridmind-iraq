# PERSON 01 checkpoint

Status 2026-12-06: **complete, on public `main`, hosted CI green.** History: commit `173ad7d` (completion), `1a2f3a8` (skill-driven restructuring: `src/catalog.py`, reference model and reserved-period guard in `src/reference_forecast.py`, verify skill, CI pinned to SHAs), `1bc4c54` (pipeline reads the station path from the catalog) and `95b779b` (graphify refresh); `main` was fast-forwarded to the branch.

Pass of 2026-12-06 (branch `codex/person01-completion`, then `main`):
- Docs brought to the current state: "not pushed / CI not run" claims, 148/38 clean-clone count, 13 limitations, handoff §3 item numbers, broken `python -I src\...` commands (and `--out` for custom sensor sets), licence and attribution notes in `DATA_SOURCES.md`, a public-clone note in the README, three verify-skill lines.
- CI: `actions/checkout` v7.0.1 and `actions/setup-python` v7.1.0 (Node 24, ends the Node 20 warning), `persist-credentials: false`, `pytest -rs`.
- New: `reports/phase12/validation_error_by_period.csv` and its table in `forecast_experiments.md` (reference MAE by month and weekday, 2023 only).
- `.gitignore` secret/editor rules and `CITATION.cff`.

Last verified 2026-12-06 with the verify skill (evidence `logs/verify/run-20261206-pass2/`, local): pipeline 502/502 checks, 17/17 outputs identical, manifest unchanged; existing `reports/phase12/` files byte-identical; forecast 2,816.7 kWh for 2023-12-16, 2024-01-05 refused; owner demo and sensor journeys pass; **185 passed, 1 skipped**, and **186 passed, 0 skipped** with `GRIDMIND_DATA` set to the prototype folder (`Documents\Codex\2026-11-29\i-h\outputs\gridmind-iraq\data`, on this machine). A clean clone gives 148 passed / 38 skipped.

How to re-prove: follow `.claude/skills/verify-gridmind/SKILL.md` (doctor, then the journeys in `features/`).

Pass of 2026-12-08 (owner: "do all of them"):
- Owner decisions: keep commit history as is; keep the unmodified ETTm files and add a licence note (`data/raw/equipment/README.md`, closes F131); keep the name `gridmind-iraq`.
- Security audit, full mode, quick profile, validators on Node 22 in WSL Ubuntu: 9 units covered, 0 confirmed, 2 candidates rejected (run files in `~/security-audit-skill/gridmind-iraq/run-1/`, outside the repo).
- Handoff: a 15-minute meeting agenda added to `owner_guide.md`.
- Demo rehearsed: `owner_demo.py` runs in about 5 s, and its numbers match the guide. All 12 verify journeys pass (evidence `logs/verify/run-20261208-final/`, local): 502/502, 17/17 identical, manifest unchanged, **186 passed, 0 skipped** with `GRIDMIND_DATA` set.

Open, owner only: GitHub description and topics (GitHub CLI installed; needs `gh auth login` by the owner, then `gh repo edit`); refreshing graphify's document labels (needs an API key); holding the handoff meeting itself; sharing the judge deck.

