#!/usr/bin/env python3
"""Production pipeline status of a game repo: phase, roadmap progress, gate readiness, bugs, assets, open questions.

Reads the project profile (<project>/.claude/project.env) and the docs it names: ROADMAP, OPEN_QUESTIONS, BUGS,
ASSETS_LIST, CONCEPT_DOC, PLAYTESTS_DIR, RELEASE_DOC (formats: the kit's templates/docs/game/*.md).

Usage (from the game repo):
  python3 -I <kit>/tools/pipeline/status.py            # full report
  python3 -I <kit>/tools/pipeline/status.py --brief    # 2–4 lines (SessionStart hook)
  python3 -I <kit>/tools/pipeline/status.py --gate     # gate review of the current phase: PASS/FAIL per check,
                                                        # last line GATE READY | GATE NOT READY, exit 0 | 1
  python3 -I <kit>/tools/pipeline/status.py --gate --phase 3   # review another phase's gate
  python3 -I <kit>/tools/pipeline/status.py --json     # machine-readable
The gate review checks only what a file can prove; judgment criteria (fun confirmed, art quality) stay with the
`game-pipeline` skill and the user.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path


def _project_root() -> Path:
    env = os.environ.get("UNITY_PROJECT_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip())
    except Exception:
        pass
    return Path.cwd()


def _load_profile(root: Path) -> dict:
    prof = {}
    try:
        for line in (root / ".claude/project.env").read_text().splitlines():
            m = re.match(r'^([A-Z_]+)="(.*)"\s*$', line.strip())
            if m:
                prof[m.group(1)] = m.group(2)
    except OSError:
        pass
    return prof


ROOT = _project_root()
P = _load_profile(ROOT)
DEFAULTS = {
    "ROADMAP": "docs/game/10-roadmap.md", "OPEN_QUESTIONS": "docs/game/11-open-questions.md",
    "BUGS": "docs/game/14-bugs.md", "ASSETS_LIST": "docs/game/13-assets-list.md",
    "CONCEPT_DOC": "docs/game/01-concept.md", "PLAYTESTS_DIR": "docs/playtests",
    "RELEASE_DOC": "docs/release/checklist.md",
}


def path(key: str) -> Path:
    return ROOT / (P.get(key) or DEFAULTS[key])


def read(key: str) -> str:
    try:
        return path(key).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# ---------- roadmap

PHASE_RE = re.compile(r"^##\s+Phase\s+(\d+)\s*(?:[—–:-]\s*(.*))?$")
ITEM_RE = re.compile(r"^\s*- \[( |x|X)\]\s+(.*)$")
GATE_RE = re.compile(r"^\*\*Gate\s+(\d+)[^*]*:\*\*\s*(.*)$")
TAG_RE = re.compile(r"\[(Windows|Quest|User)\]")
PENDING_RE = re.compile(r"PENDING\s+(Windows|Quest|User)", re.I)


def parse_roadmap() -> dict:
    text = read("ROADMAP")
    m = re.search(r"\*\*Current phase:\s*(\d+)", text)
    current = int(m.group(1)) if m else None
    phases: list[dict] = []
    ph = None
    for line in text.splitlines():
        pm = PHASE_RE.match(line.strip())
        if pm:
            name = (pm.group(2) or "").strip()
            ph = {"n": int(pm.group(1)), "name": name, "items": [], "gate": None,
                  "optional": name.lower().endswith("(optional)")}
            phases.append(ph)
            continue
        if ph is None:
            continue
        im = ITEM_RE.match(line)
        if im:
            body = im.group(2).strip()
            if body.startswith("(") and body.endswith(")"):
                continue  # placeholder such as "(one line per feature …)"
            ph["items"].append({"done": im.group(1).lower() == "x", "text": body,
                                "tags": TAG_RE.findall(body), "pending": PENDING_RE.findall(body)})
            continue
        gm = GATE_RE.match(line.strip())
        if gm and int(gm.group(1)) == ph["n"]:
            cm = re.search(r"checks:\s*([a-z0-9,\s-]+)", gm.group(2))
            ph["gate"] = {"text": gm.group(2).strip(),
                          "passed": re.search(r"\bpassed\b", gm.group(2), re.I) is not None,
                          "checks": [c.strip() for c in cm.group(1).split(",") if c.strip()] if cm else None}
    return {"exists": path("ROADMAP").is_file(), "current": current, "phases": phases}


# ---------- tables (bugs, assets)

def table_rows(text: str) -> list[dict]:
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(line) <= set("|-: "):
            continue
        rows.append({header[i]: cells[i] if i < len(cells) else "" for i in range(len(header))})
    return rows


def bugs() -> dict:
    out = {"open": {"S1": 0, "S2": 0, "S3": 0, "S4": 0}, "total": 0}
    for r in table_rows(read("BUGS")):
        sev = re.sub(r"[^S0-9]", "", r.get("severity", "").upper())[:2]
        st = r.get("status", "").lower()
        if not sev or not r.get("id") or r.get("id", "").lower() == "id":
            continue
        out["total"] += 1
        if st.startswith("open") and sev in out["open"]:
            out["open"][sev] += 1
    return out


def assets() -> dict:
    counts: dict[str, int] = {}
    missing_license = 0
    for r in table_rows(read("ASSETS_LIST")):
        if "status" not in r:
            continue
        if "example" in r.get("asset", "").lower():
            continue
        st = re.sub(r"[`*]", "", r["status"]).strip().lower() or "?"
        counts[st] = counts.get(st, 0) + 1
        if st == "final" and not re.sub(r"[`*\s-]", "", r.get("license", "")):
            missing_license += 1
    return {"counts": counts, "final_without_license": missing_license}


def open_questions() -> int:
    return sum(1 for line in read("OPEN_QUESTIONS").splitlines()
               if line.lstrip().startswith("- [ ]") and "<Question>" not in line)


def playtest_sessions() -> int:
    d = path("PLAYTESTS_DIR")
    if not d.is_dir():
        return 0
    return sum(1 for f in d.rglob("*.md") if f.name.lower() not in ("readme.md", "template.md", "session-template.md"))


# ---------- gate review

KIT = Path(__file__).resolve().parents[2]
CHECK_NAMES = ("items", "concept-approved", "target-set", "verify", "perf-measured", "playtest", "no-s1", "no-s2",
               "assets-final", "release-checklist")


def verify_state() -> tuple[bool, str]:
    """verify.sh passed on the current code: the change fingerprint is clean or equals the last passing stamp."""
    try:
        fp = subprocess.run(["bash", str(KIT / "hooks/fingerprint.sh")], capture_output=True, text=True, timeout=20,
                            env={**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)}).stdout.strip()
    except Exception:
        fp = ""
    stamp = ROOT / ".claude/state/verify.stamp"
    st = stamp.read_text().strip() if stamp.is_file() else ""
    if not stamp.is_file():
        return False, "verify.sh has never passed in this checkout"
    if fp == "clean" or fp == st:
        return True, "last verify.sh passed on the current code"
    return False, "code changed since the last passing verify.sh — run it again"


def perf_rows() -> int:
    """Data rows in the performance doc's measurements table (template: '## Measurements')."""
    try:
        text = (ROOT / (P.get("PERF_DOC") or "docs/game/09-performance.md")).read_text(errors="replace")
    except OSError:
        return 0
    m = re.search(r"^##\s+Measurements\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    rows = table_rows(m.group(1)) if m else []
    return sum(1 for r in rows if any(re.sub(r"[`*\s<>-]", "", v) for v in r.values()))


def gate_checks(rm: dict, n: int) -> list[tuple[bool, str]]:
    ph = next((p for p in rm["phases"] if p["n"] == n), None)
    if ph is None:
        return [(False, f"roadmap has no '## Phase {n} — …' section")]
    out: list[tuple[bool, str]] = [(ph["gate"] is not None, f"phase {n} has a '**Gate {n}:**' line")]
    names = (ph["gate"] or {}).get("checks") or ["items"]   # no 'checks:' on the gate line → items only
    b = bugs()
    for c in names:
        if c == "items":
            open_items = [i for i in ph["items"] if not i["done"]]
            out.append((not open_items, f"roadmap items of phase {n} ticked ({len(ph['items']) - len(open_items)}/"
                                        f"{len(ph['items'])})" + (f"; first open: {open_items[0]['text'][:90]}"
                                                                  if open_items else "")))
        elif c == "concept-approved":
            out.append((re.search(r"^Status:\s*approved", read("CONCEPT_DOC"), re.M | re.I) is not None,
                        f"{P.get('CONCEPT_DOC') or DEFAULTS['CONCEPT_DOC']} says 'Status: approved'"))
        elif c == "target-set":
            missing = [k for k in ("TARGET", "REFRESH_HZ") if not P.get(k)]
            bad = P.get("TARGET") and P.get("TARGET") not in ("pcvr", "quest", "both")
            out.append((not missing and not bad, "TARGET (pcvr|quest|both) and REFRESH_HZ set in .claude/project.env"
                        + (f" (missing: {', '.join(missing)})" if missing else "") + (" (TARGET invalid)" if bad else "")))
        elif c == "verify":
            out.append(verify_state())
        elif c == "perf-measured":
            k = perf_rows()
            out.append((k >= 1, f"measurements in the performance doc ({k} row(s))"))
        elif c == "playtest":
            k = playtest_sessions()
            out.append((k >= 1, f"play session notes in {P.get('PLAYTESTS_DIR') or DEFAULTS['PLAYTESTS_DIR']} ({k})"))
        elif c in ("no-s1", "no-s2"):
            sev = c[-2:].upper()
            out.append((b["open"][sev] == 0, f"0 open {sev} bugs ({b['open'][sev]})"))
        elif c == "assets-final":
            a = assets()
            notfinal = sum(v for k, v in a["counts"].items() if k != "final")
            detail = ", ".join(f"{k} {v}" for k, v in sorted(a["counts"].items()) if k != "final")
            out.append((notfinal == 0, "every asset final" + (f" (not final: {detail})" if detail else "")))
            out.append((a["final_without_license"] == 0,
                        f"every final asset has a license ({a['final_without_license']} without)"))
        elif c == "release-checklist":
            rel = read("RELEASE_DOC")
            unticked = sum(1 for line in rel.splitlines() if line.lstrip().startswith("- [ ]"))
            out.append((bool(rel) and unticked == 0, f"release checklist exists and is fully ticked ({unticked} open)"))
        else:
            out.append((False, f"unknown check '{c}' on the gate line (known: {', '.join(CHECK_NAMES)})"))
    return out


# ---------- output

def main(argv: list[str]) -> int:
    rm = parse_roadmap()
    if "--json" in argv:
        print(json.dumps({"roadmap": rm, "bugs": bugs(), "assets": assets(), "open_questions": open_questions(),
                          "playtest_sessions": playtest_sessions()}, ensure_ascii=False))
        return 0
    if not rm["exists"]:
        print(f"pipeline: no roadmap at {P.get('ROADMAP') or DEFAULTS['ROADMAP']} — start with skill game-pipeline "
              "(new game: game-concept)")
        return 0 if "--gate" not in argv else 1
    cur = rm["current"]
    phase = next((p for p in rm["phases"] if p["n"] == cur), None)
    b, a, oq = bugs(), assets(), open_questions()
    nxt = next((i["text"] for i in (phase["items"] if phase else []) if not i["done"]), None)
    pend = [(i["text"], i["pending"]) for p in rm["phases"] for i in p["items"] if i["pending"] and not i["done"]]

    if "--gate" in argv:
        n = cur
        if "--phase" in argv:
            n = int(argv[argv.index("--phase") + 1])
        if n is None:
            print("FAIL roadmap has no '**Current phase: N**' line")
            return 1
        print(f"== Gate {n} review")
        ok = True
        for passed, label in gate_checks(rm, n):
            print(f"  {'PASS' if passed else 'FAIL'} {label}")
            ok &= passed
        print("  (judgment criteria on the gate line are reviewed by skill game-pipeline and the user)")
        print("GATE READY" if ok else "GATE NOT READY")
        return 0 if ok else 1

    if "--brief" in argv:
        if phase:
            done = sum(i["done"] for i in phase["items"])
            print(f"- Pipeline: phase {cur} — {phase['name']} ({done}/{len(phase['items'])} items); "
                  f"next: {(nxt or 'none — run the gate review (skill game-pipeline)')[:160]}")
        else:
            print(f"- Pipeline: current phase {cur} has no section in the roadmap")
        extra = []
        if sum(b["open"].values()):
            extra.append("open bugs " + " ".join(f"{k}:{v}" for k, v in b["open"].items() if v))
        if oq:
            extra.append(f"open questions {oq}")
        if pend:
            extra.append(f"pending on another machine/user {len(pend)}")
        if extra:
            print("- " + " · ".join(extra))
        return 0

    print(f"== Pipeline ({P.get('GAME_NAME', ROOT.name)}, target {P.get('TARGET') or 'not decided'}, stores {P.get('STORES') or 'none'})")
    for p in rm["phases"]:
        done = sum(i["done"] for i in p["items"])
        mark = ">>" if p["n"] == cur else "  "
        gate = "passed" if p["gate"] and p["gate"]["passed"] else "open"
        print(f"{mark} Phase {p['n']} — {p['name']}: {done}/{len(p['items'])} items, gate {gate}"
              + (" (only when the user asks)" if p["optional"] and p["n"] != cur else ""))
    print(f"== Next: {nxt or 'all items of the current phase ticked — run the gate review (--gate)'}")
    if pend:
        print("== Pending")
        for t, who in pend[:10]:
            print(f"  {'/'.join(sorted(set(w.title() for w in who)))}: {t[:110]}")
    print(f"== Bugs open: " + " ".join(f"{k} {v}" for k, v in b["open"].items()) + f" (total rows {b['total']})")
    if a["counts"]:
        print("== Assets: " + ", ".join(f"{k} {v}" for k, v in sorted(a["counts"].items())))
    print(f"== Open questions: {oq} · playtest sessions: {playtest_sessions()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
