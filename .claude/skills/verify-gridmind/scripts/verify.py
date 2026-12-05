"""Evidence recorder for the verify-gridmind skill (standard library only).

    .venv\\Scripts\\python .claude\\skills\\verify-gridmind\\scripts\\verify.py doctor
    .venv\\Scripts\\python .claude\\skills\\verify-gridmind\\scripts\\verify.py run <label> [--expect-exit N] [--expect TEXT ...] -- <command ...>

`run` executes the command from the repository root, saves command, exit code, stdout and stderr to
logs/verify/<run-id>/<label>.txt (logs/ is gitignored), and exits 1 if the exit code or any
expected text does not match. Set VERIFY_RUN_ID to group several runs; otherwise a timestamp is used.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
RUN_DIR = ROOT / "logs" / "verify" / os.environ.get("VERIFY_RUN_ID", time.strftime("%Y%m%d-%H%M%S"))


def record(label: str, cmd: list[str], expect_exit: int, expect: list[str]) -> bool:
    cmd = [str(PY) if c == "PY" else c for c in cmd]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    # Windows PowerShell 5.1 strips embedded double quotes from native arguments, so match without them.
    seen = (res.stdout + res.stderr).replace('"', "")
    missing = [t for t in expect if t.replace('"', "") not in seen]
    ok = res.returncode == expect_exit and not missing
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    out = RUN_DIR / f"{label}.txt"
    out.write_text(f"command: {' '.join(cmd)}\ncwd: {ROOT}\nexit: {res.returncode} (expected {expect_exit})\n"
                   f"expected text missing: {missing}\nresult: {'PASS' if ok else 'FAIL'}\n"
                   f"--- stdout ---\n{res.stdout}\n--- stderr ---\n{res.stderr}", encoding="utf-8")
    print(f"{'PASS' if ok else 'FAIL'} {label}: exit {res.returncode}, missing {missing} -> {out.relative_to(ROOT).as_posix()}")
    return ok


def doctor() -> bool:
    checks = [
        ("venv python", PY.exists()),
        ("python 3.12 with pinned stack", PY.exists() and subprocess.run(
            [str(PY), "-c", "import sys, sklearn, pandas; assert sys.version_info[:2] == (3, 12)"], cwd=ROOT).returncode == 0),
        ("pipeline lists its 8 steps", PY.exists() and subprocess.run(
            [str(PY), "src/data_pipeline.py", "--list"], cwd=ROOT, capture_output=True).returncode == 0),
        ("forecasting table present", (ROOT / "data/processed/forecasting/forecasting_ready_dataset.csv").is_file()),
        ("raw consumption file present", (ROOT / "data/raw/electricity/erbil_household_daily.csv").is_file()),
        ("logs/ is gitignored", subprocess.run(["git", "check-ignore", "-q", "logs/verify/x"], cwd=ROOT).returncode == 0),
    ]
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "data", "src"], cwd=ROOT,
                                capture_output=True, text=True).stdout.strip())
    for name, ok in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    print(f"info HEAD {head}; data/ or src/ modified: {dirty}; GRIDMIND_DATA set: {'GRIDMIND_DATA' in os.environ}")
    return all(ok for _, ok in checks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Record verification evidence for the GridMind data layer.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    r = sub.add_parser("run")
    r.add_argument("label")
    r.add_argument("--expect-exit", type=int, default=0)
    r.add_argument("--expect", action="append", default=[])
    argv = sys.argv[1:]  # split at "--" ourselves: argparse.REMAINDER would swallow the --expect options
    command = argv[argv.index("--") + 1:] if "--" in argv else []
    a = ap.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    if a.cmd == "doctor":
        sys.exit(0 if doctor() else 1)
    if not command:
        ap.error("give the command after --; the word PY means the repository .venv python")
    sys.exit(0 if record(a.label, command, a.expect_exit, a.expect) else 1)
