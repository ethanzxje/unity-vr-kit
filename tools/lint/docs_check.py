#!/usr/bin/env python3
"""Roadmap / gate / asset-list integrity. Called by verify.sh.

Checks:
  DC001  a ticked roadmap line `- [x]` may not contain "waiting for the user", "PENDING" or "provisional": a line
         whose user or device part is still open stays `[ ]`.
  DC002  every `Gate N` line that claims a pass ("passed") names its evidence (backticked repo paths or markdown
         links), and every named evidence file exists.
  DC003  ASSETS_LIST (profile, optional): an asset that a built game scene or game prefab references may not be `todo`.
  DC004  any backticked repo path on a ticked line exists (Tools/…, docs/…, Assets/…) — evidence that was moved
         or deleted makes the tick unprovable.

Usage: python3 -I <kit>/tools/lint/docs_check.py   (run from the game repo) — exit 1 when there is an error.
Paths come from <project>/.claude/project.env (ROADMAP, ASSETS_LIST, CODE_ROOT).
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

def _project_root() -> Path:
    """The game project: $UNITY_PROJECT_ROOT, else $CLAUDE_PROJECT_DIR, else the git top level of the cwd, else cwd."""
    import os as _os
    import subprocess as _sp
    env = _os.environ.get("UNITY_PROJECT_ROOT") or _os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    try:
        out = _sp.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip())
    except Exception:
        pass
    return Path.cwd()


def _load_profile(root: Path) -> dict:
    """KEY="value" lines of <project>/.claude/project.env (the project profile)."""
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
PROFILE = _load_profile(ROOT)
ROADMAP = ROOT / PROFILE.get("ROADMAP", "docs/game/10-roadmap.md")
ASSETS = ROOT / PROFILE.get("ASSETS_LIST", "docs/game/13-assets-list.md")   # optional: DC003 runs only if it exists
GAME = ROOT / PROFILE.get("CODE_ROOT", "Assets/_Game")
errors: list[str] = []

FORBIDDEN = re.compile(r"waiting for the user|PENDING|⏸|provisional", re.I)
PATH_RE = re.compile(r"`((?:Tools|docs|Assets|\.claude|Server)/[^`*{}<>|]+?)`")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
BRACE_RE = re.compile(r"`((?:Tools|docs|Assets)/[^`]*\{[^`]*\}[^`]*)`")


def err(path: Path, line: int, rule: str, msg: str) -> None:
    errors.append(f"{path.relative_to(ROOT).as_posix()}:{line}: error [{rule}] {msg}")


def expand_braces(p: str) -> list[str]:
    """`a{X,Y}b` -> [aXb, aYb]; `a{2..4}b` -> [a2b, a3b, a4b] (one level, as written in the roadmap)."""
    m = re.search(r"\{([^{}]*)\}", p)
    if not m:
        return [p]
    body = m.group(1)
    r = re.fullmatch(r"(\d+)\.\.(\d+)", body)
    opts = [str(i) for i in range(int(r.group(1)), int(r.group(2)) + 1)] if r else body.split(",")
    out = []
    for o in opts:
        out += expand_braces(p[:m.start()] + o + p[m.end():])
    return out


def exists(p: str, base: Path) -> bool:
    p = p.strip().rstrip("/.,;:")
    if " " in p.split("/")[0]:
        return True  # not a path
    for cand in expand_braces(p):
        cand = cand.split(" ")[0]  # `Tools/x.sh <args>`
        target = (base / cand) if not cand.startswith(("Tools/", "docs/", "Assets/", ".claude/", "Server/")) else ROOT / cand
        if "*" in cand:
            if not list(ROOT.glob(cand)):
                return False
        elif not target.exists():
            return False
    return True


def check_roadmap() -> None:
    if not ROADMAP.is_file():
        return  # no roadmap yet (Phase 0 before game-design-docs): nothing to check
    lines = ROADMAP.read_text().splitlines()
    for i, line in enumerate(lines, 1):
        ticked = line.lstrip().startswith("- [x]")
        if ticked:
            m = FORBIDDEN.search(line)
            if m:
                err(ROADMAP, i, "DC001", f"ticked line contains '{m.group(0)}': its user/device part is open — "
                    "untick it (`- [ ]`) and keep 'PENDING Windows|Quest|User' with the evidence so far in the text")
        is_gate = re.search(r"\*\*Gate \d+[^*]*:\*\*", line) is not None
        if ticked or is_gate:
            paths = PATH_RE.findall(line) + BRACE_RE.findall(line)
            links = [l for l in LINK_RE.findall(line) if not l.startswith("http")]
            for p in paths:
                if not exists(p, ROOT):
                    err(ROADMAP, i, "DC004", f"evidence path `{p}` does not exist")
            for l in links:
                if not exists(l, ROADMAP.parent):
                    err(ROADMAP, i, "DC004", f"evidence link ({l}) does not exist")
        if is_gate and re.search(r"\bpassed\b", line, re.I):
            evid = [p for p in PATH_RE.findall(line) + BRACE_RE.findall(line)
                    if p.startswith(("Tools/", "docs/")) and not p.startswith("docs/game/")]
            evid += [l for l in LINK_RE.findall(line) if not l.startswith("http") and "/game/" not in l]
            if not evid:
                err(ROADMAP, i, "DC002", "gate line claims 'passed' but names no evidence (a Tools/… script or a "
                    "docs/captures|playtests|release/… file)")


# --- assets-list vs the scenes

def guid_of(path: Path) -> str | None:
    meta = Path(str(path) + ".meta")
    if not meta.is_file():
        return None
    m = re.search(r"^guid:\s*([0-9a-f]{32})", meta.read_text(errors="replace"), re.M)
    return m.group(1) if m else None


_name_index: dict[str, list[Path]] | None = None


def name_index() -> dict[str, list[Path]]:
    """Asset stem -> prefab/FBX paths under Assets/ (pack prefabs and our models)."""
    global _name_index
    if _name_index is None:
        _name_index = {}
        for dirpath, dirnames, filenames in os.walk(ROOT / "Assets"):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for f in filenames:
                if f.endswith((".prefab", ".fbx", ".FBX")):
                    _name_index.setdefault(Path(f).stem, []).append(Path(dirpath) / f)
    return _name_index


_refs: str | None = None


def game_refs() -> str:
    """All text of the built game scenes and game prefabs (GUID references live there)."""
    global _refs
    if _refs is None:
        parts = []
        for f in list((GAME / "Scenes").glob("*.unity")) + list((GAME / "Prefabs").rglob("*.prefab")):
            parts.append(f.read_text(errors="replace"))
        _refs = "\n".join(parts)
    return _refs


def candidates(asset_cell: str, source_cell: str) -> list[str]:
    names = []
    for token in re.findall(r"`([^`]+)`", asset_cell + " " + source_cell):
        token = token.strip()
        if token.endswith(".py"):
            # blender `lamp_room.py` -> LampRoom (and LampRoom1…, LampRoom_A… variants)
            stem = "".join(w.capitalize() for w in Path(token).stem.split("_"))
            names += [k for k in name_index() if k == stem or re.fullmatch(re.escape(stem) + r"[_0-9A-Z][A-Za-z0-9_]*", k)]
            continue
        names.append(token.split("/")[-1])
    # blender rows: `blender boat.py` -> model named in the asset cell (`Boat`)
    names += re.findall(r"[A-Z][A-Za-z0-9]+", " ".join(re.findall(r"`([^`]+)`", asset_cell)))
    out = []
    for n in names:
        if re.fullmatch(r"[A-Za-z0-9_]+", n) and n not in out:
            out.append(n)
    return out


def check_assets() -> None:
    if not ASSETS.is_file():
        return
    header: list[str] | None = None
    for i, line in enumerate(ASSETS.read_text().splitlines(), 1):
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(line) <= set("|-: "):
            continue
        if "status" not in header:
            continue
        status = cells[header.index("status")] if len(cells) > header.index("status") else ""
        if status.lower() != "todo":
            continue
        asset = cells[0]
        source = cells[header.index("source")] if "source" in header and len(cells) > header.index("source") else ""
        used = []
        for n in candidates(asset, source):
            for p in name_index().get(n, []):
                g = guid_of(p)
                if g and g in game_refs():
                    used.append(p.relative_to(ROOT).as_posix())
                    break
        if used:
            err(ASSETS, i, "DC003", f"'{re.sub(r'[`*]', '', asset)[:60]}' is `todo` but the built scenes/prefabs use "
                f"{used[0]}" + (f" (+{len(used) - 1} more)" if len(used) > 1 else "") + " — set its real status")


def main() -> int:
    check_roadmap()
    check_assets()
    for e in errors:
        print(e)
    print(f"docs_check: {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
