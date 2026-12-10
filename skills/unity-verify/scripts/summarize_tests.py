"""Summarize `unity command test run --json` output (stdin = merged stdout+stderr). Exit 1 on failing tests / run errors.

Verified format (unity CLI 1.1, Unity 6000.3):
  - one JSON line per test: {"fullName": "...", "status": "Passed|Failed|Skipped|Inconclusive", "message": ..., "stackTrace": ...}
  - errors/summary go to stderr as text: "error: Tests Failed: 1 of 2 tests failed: ..." or
    "error: Invalid Command Arguments: No EditMode tests found."
  - PlayMode async (`test status`): {"status":"completed","summary":{"total":..,"failed":..},"results":[...]}
    — searched recursively for tests; total 0 / "No selected tests found" = no tests yet.
"""
import json
import sys
from pathlib import Path


def load_profile(root):
    """KEY="value" lines of .claude/project.env (the project profile); {} if missing."""
    import re as _re
    prof = {}
    try:
        for line in (root / ".claude/project.env").read_text().splitlines():
            m = _re.match(r'^([A-Z_]+)="(.*)"\s*$', line.strip())
            if m:
                prof[m.group(1)] = m.group(2)
    except OSError:
        pass
    return prof

mode = sys.argv[1] if len(sys.argv) > 1 else "editor"
raw = sys.stdin.read()

NO_TESTS = ("No EditMode tests found", "No PlayMode tests found", "No tests found", "No selected tests found",
            '"total":0,')
if any(k in raw.replace(" ", "") if k.startswith('"') else k in raw for k in NO_TESTS) and '"fullName"' not in raw:
    folder = "EditMode" if mode == "editor" else "PlayMode"
    # Quality pass G6: once there is gameplay code, a missing test layer is a failure, not a pass.
    import os, subprocess
    root = Path(os.environ.get("UNITY_PROJECT_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR") or
                subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")
    code_root = load_profile(root).get("CODE_ROOT", "Assets/_Game")
    scripts = root / code_root / "Scripts"
    has_code = scripts.is_dir() and any(scripts.rglob("*.cs"))
    if has_code:
        print(f"  FAIL no {mode} tests, but {code_root}/Scripts/ has gameplay code: add tests in {code_root}/Tests/{folder}/")
        sys.exit(1)
    print(f"  - no {mode} tests yet (skipped). Create a test asmdef in {code_root}/Tests/{folder}/")
    sys.exit(0)

tests, other_lines = [], []


def collect(node):
    if isinstance(node, dict):
        if "fullName" in node and "status" in node:
            tests.append(node)
            return
        for v in node.values():
            collect(v)
    elif isinstance(node, list):
        for v in node:
            collect(v)


for line in raw.splitlines():
    s = line.strip()
    if not s:
        continue
    if s.startswith("{") or s.startswith("["):
        try:
            collect(json.loads(s))
            continue
        except json.JSONDecodeError:
            pass
    other_lines.append(s)

if not tests:
    # May be a single multi-line JSON block.
    start = raw.find("{")
    if start >= 0:
        try:
            collect(json.loads(raw[start:]))
        except json.JSONDecodeError:
            pass

counts = {}
for t in tests:
    st = str(t.get("status", "")).lower()
    counts[st] = counts.get(st, 0) + 1
failed = [t for t in tests if str(t.get("status", "")).lower() in ("failed", "error")]
errors = [l for l in other_lines if l.lower().startswith("error")]

if not tests:
    print(f"FAIL test {mode}: could not read any results:\n" + "\n".join(other_lines[:20]))
    sys.exit(1)

summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
if failed:
    print(f"FAIL test {mode}: {summary}")
    for t in failed[:20]:
        msg = " ".join((t.get("message") or "").split())[:200]
        loc = (t.get("stackTrace") or "").strip().splitlines()[:1]
        print(f"   - {t['fullName']}: {msg}" + (f"  [{loc[0].strip()}]" if loc else ""))
    sys.exit(1)
if errors and not any("Tests Failed" in e for e in errors):
    print(f"FAIL test {mode}: {summary}; errors: " + " | ".join(errors[:5]))
    sys.exit(1)
print(f"  PASS test {mode}: {summary}")
