#!/usr/bin/env python3
"""Scaffold the kit's core framework into a Unity game (skill project-setup). Run from the game repo.

Copies <kit>/templates/unity/** into <CODE_ROOT>/ with the project's names substituted, and creates the Core module
asmdef plus the editor and test assemblies through new_module.py (so no asmdef JSON is hand-written).

What you get (all plain C# logic has EditMode tests):
  Scripts/Core/Events     EventChannel<T> + Void/Bool/Int/Float/String channels
  Scripts/Core/Flow       ScreenFader (XR full-view fade), GameFlow (the only scene loader, additive, behind a fade)
  Scripts/Core/Save       versioned JSON save, atomic write + backup, migrations
  Scripts/Core/Settings   comfort / audio / accessibility settings (JSON)
  Scripts/Core/Telemetry  local JSON-lines playtest event log (dev builds; release only when enabled)
  Editor/Builders         SceneBuilder.BuildAll (persistent scene + build list), BuilderUtil
  Editor/Build            BuildScript.Build(target, development) for BUILD_ENTRY
  Editor/Capture          XrCaptureTool: XR captures through the Meta XR Simulator (kit tools/playmode/capture-xr.sh)
  Art/Shaders             <NAMESPACE>/ScreenFade (single-pass instanced safe)
  Tests/EditMode/Core     tests for the plain C# parts; Tests/PlayMode/Core: ScreenFader

Placeholders replaced: __NAMESPACE__, __EDITOR_NAMESPACE__, __CODE_ROOT__, __EVENTS_DIR__, __PERSISTENT_SCENE__,
__BUILDS_DIR__
(values from <project>/.claude/project.env).

Usage:
  python3 -I <kit>/tools/unity/scaffold_core.py             # copy (never overwrites: existing files print "skip")
  python3 -I <kit>/tools/unity/scaffold_core.py --dry-run   # show what would happen, write nothing
Exit 0 = done; 1 = bad profile; 2 = usage.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
TEMPLATES = KIT / "templates" / "unity"


def _project_root() -> Path:
    """The game project: $UNITY_PROJECT_ROOT, else $CLAUDE_PROJECT_DIR, else the git top level of the cwd, else cwd."""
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


def main(argv: list[str]) -> int:
    if any(a in ("-h", "--help") for a in argv):
        print(__doc__)
        return 0
    unknown = [a for a in argv if a != "--dry-run"]
    if unknown:
        print(f"unknown argument(s): {' '.join(unknown)}\n{__doc__}")
        return 2
    dry = "--dry-run" in argv
    root = _project_root()
    prof = _load_profile(root)
    if not prof:
        print(f"FAIL no .claude/project.env in {root}: run <kit>/scripts/init-project.sh first")
        return 1
    ns = prof.get("NAMESPACE", "")
    code_root = prof.get("CODE_ROOT", "Assets/_Game").rstrip("/")
    values = {
        "__NAMESPACE__": ns,
        "__EDITOR_NAMESPACE__": prof.get("EDITOR_NAMESPACE", ns + ".EditorTools"),
        "__CODE_ROOT__": code_root,
        "__EVENTS_DIR__": prof.get("EVENTS_DIR", code_root + "/Data/Events").rstrip("/"),
        "__PERSISTENT_SCENE__": prof.get("PERSISTENT_SCENE", "Persistent"),
        "__BUILDS_DIR__": prof.get("BUILDS_DIR", "Builds").strip("/") or "Builds",
    }
    problems = []
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", ns):
        problems.append(f"NAMESPACE '{ns}' must be one PascalCase identifier")
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*(\.[A-Z][A-Za-z0-9]*)+", values["__EDITOR_NAMESPACE__"]) \
            or values["__EDITOR_NAMESPACE__"].endswith(".Editor"):
        problems.append("EDITOR_NAMESPACE must be '<NAMESPACE>.<Name>' and not end in '.Editor'")
    if not code_root.startswith("Assets/"):
        problems.append(f"CODE_ROOT '{code_root}' must be under Assets/")
    if not values["__EVENTS_DIR__"].startswith(code_root + "/"):
        problems.append(f"EVENTS_DIR must be under CODE_ROOT ({code_root})")
    if problems:
        for p in problems:
            print(f"FAIL {p}")
        return 1

    print(f"== Core module asmdefs ({'dry run' if dry else 'new_module.py Core'})")
    if dry:
        print(f"  would run new_module.py Core (creates {code_root}/Scripts/Core/{ns}.Core.asmdef, editor and test asmdefs)")
    else:
        env = dict(os.environ, UNITY_PROJECT_ROOT=str(root))
        r = subprocess.run([sys.executable, "-I", str(KIT / "tools/unity/new_module.py"), "Core"],
                           env=env, capture_output=True, text=True)
        print("\n".join("  " + x for x in r.stdout.strip().splitlines() if x.strip()))
        if r.returncode != 0:
            print(f"FAIL new_module.py: {r.stderr.strip()}")
            return 1

    print(f"== Files ({code_root}/)")
    added = skipped = 0
    for src in sorted(TEMPLATES.rglob("*")):
        if not src.is_file() or src.name.startswith("."):
            continue
        rel = src.relative_to(TEMPLATES).as_posix()
        dst = root / code_root / rel
        shown = f"{code_root}/{rel}"
        if dst.exists():
            print(f"  skip   {shown} (exists — compare with {src})")
            skipped += 1
            continue
        text = src.read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        left = re.findall(r"__[A-Z_]+__", text)
        if left:
            print(f"FAIL {rel}: unknown placeholder(s) {sorted(set(left))}")
            return 1
        if not dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8")
        print(f"  {'would add' if dry else 'added'}  {shown}")
        added += 1

    ed = values["__EDITOR_NAMESPACE__"]
    want = {"SCENE_BUILD_ALL": f"{ed}.Builders.SceneBuilder.BuildAll", "BUILD_ENTRY": f"{ed}.Build.BuildScript.Build"}
    print(f"== {added} file(s) {'to add' if dry else 'added'}, {skipped} skipped")
    for key, val in want.items():
        if prof.get(key) != val:
            print(f"  note: set {key}=\"{val}\" in .claude/project.env (now '{prof.get(key, '')}')")
    print("Next (skill project-setup):\n"
          "  1. verify.sh — Unity imports the files (writes .meta), compiles, runs the Core EditMode tests\n"
          f"  2. unity command script eval --code 'return {want['SCENE_BUILD_ALL']}();' --project-path . --result-only\n"
          f"  3. make the XR rig prefab at {code_root}/Prefabs/XRRig.prefab (Meta / XRI rig), rebuild\n"
          "  4. Meta XR Simulator (meta-vr skill hz-xr-simulator-install-and-configure), then the first XR capture:\n"
          f"     <kit>/tools/playmode/capture-xr.sh {code_root}/Scenes/{values['__PERSISTENT_SCENE__']}.unity")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
