#!/usr/bin/env python3
"""Create a game code module (asmdefs) so no agent hand-writes asmdef JSON. Run from the game repo.

Values from <project>/.claude/project.env: NAMESPACE, EDITOR_NAMESPACE, CODE_ROOT.
Usage:
  python3 -I <kit>/tools/unity/new_module.py <Module> [--refs Core,Other] [--packages Meta.XR.InteractionSDK,...]
  python3 -I <kit>/tools/unity/new_module.py --editor     # only make sure the editor asmdef exists
  python3 -I <kit>/tools/unity/new_module.py --list       # print modules and their references

What it does (idempotent — safe to re-run):
  1. <CODE_ROOT>/Scripts/<Module>/<NAMESPACE>.<Module>.asmdef (name = rootNamespace). --refs adds <NAMESPACE>.<X>
     references; --packages adds package assembly names (look them up: grep '"name"' Library/PackageCache/*/**/*.asmdef).
  2. Test assemblies <CODE_ROOT>/Tests/EditMode|PlayMode/ (created when missing) and the editor assembly get a
     reference to the new module.
  3. Folder <CODE_ROOT>/Tests/EditMode/<Module>/ for its tests (namespace <NAMESPACE>.<Module>.Tests).
Unity warns about an asmdef with no scripts: add the module's first script right after creating it, then verify.
"""
from __future__ import annotations

import json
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
NS = PROFILE.get("NAMESPACE", "Game")
EDITOR_NS = PROFILE.get("EDITOR_NAMESPACE", NS + ".EditorTools")
GAME = ROOT / PROFILE.get("CODE_ROOT", "Assets/_Game")
EDITOR_ASM = GAME / f"Editor/{EDITOR_NS}.asmdef"
TEST_ASM = {
    "EditMode": GAME / f"Tests/EditMode/{NS}.Tests.EditMode.asmdef",
    "PlayMode": GAME / f"Tests/PlayMode/{NS}.Tests.PlayMode.asmdef",
}


def asmdef(name: str, refs: list[str], **extra) -> dict:
    d = {
        "name": name,
        "rootNamespace": extra.pop("rootNamespace", name),
        "references": refs,
        "includePlatforms": [],
        "excludePlatforms": [],
        "allowUnsafeCode": False,
        "overrideReferences": False,
        "precompiledReferences": [],
        "autoReferenced": True,
        "defineConstraints": [],
        "versionDefines": [],
        "noEngineReferences": False,
    }
    d.update(extra)
    return d


def load(p: Path) -> dict | None:
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else None


def save(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=4) + "\n", encoding="utf-8")
    print(f"  wrote {p.relative_to(ROOT)}")


def add_ref(p: Path, ref: str) -> None:
    d = load(p)
    if d is not None and ref not in d["references"]:
        d["references"].append(ref)
        d["references"].sort(key=lambda r: (not r.startswith("Unity"), r))
        save(p, d)


def ensure_editor() -> None:
    if not EDITOR_ASM.exists():
        save(EDITOR_ASM, asmdef(EDITOR_NS, [], includePlatforms=["Editor"], autoReferenced=False))


def ensure_tests() -> None:
    for mode, p in TEST_ASM.items():
        if p.exists():
            continue
        save(p, asmdef(
            f"{NS}.Tests.{mode}", ["UnityEngine.TestRunner", "UnityEditor.TestRunner"],
            rootNamespace=NS,
            includePlatforms=["Editor"] if mode == "EditMode" else [],
            overrideReferences=True, precompiledReferences=["nunit.framework.dll"],
            autoReferenced=False, defineConstraints=["UNITY_INCLUDE_TESTS"]))


def modules() -> list[str]:
    s = GAME / "Scripts"
    return sorted(x.name for x in s.iterdir() if x.is_dir()) if s.is_dir() else []


def main(argv: list[str]) -> int:
    if "--list" in argv:
        for m in modules():
            d = load(GAME / f"Scripts/{m}/{NS}.{m}.asmdef")
            print(f"{m}: {', '.join(d['references']) if d else '(NO ASMDEF)'}")
        return 0
    def opt(flag: str) -> list[str]:
        if flag in argv:
            i = argv.index(flag)
            return [x.strip() for x in argv[i + 1].split(",") if x.strip()] if i + 1 < len(argv) else []
        return []

    if "--editor" in argv:
        ensure_editor()
        for r in opt("--packages"):
            add_ref(EDITOR_ASM, r)
        return 0
    args = [a for a in argv if not a.startswith("--") and a not in opt("--refs") + opt("--packages")]
    if not args or not re.fullmatch(r"[A-Z][A-Za-z0-9]+", args[0]):
        print(__doc__)
        return 2

    mod = args[0]
    refs = [f"{NS}.{r}" for r in opt("--refs")] + opt("--packages")
    for r in opt("--refs"):
        if not (GAME / f"Scripts/{r}/{NS}.{r}.asmdef").exists():
            print(f"error: module '{r}' does not exist (create it first)")
            return 1
    name = f"{NS}.{mod}"
    path = GAME / f"Scripts/{mod}/{name}.asmdef"
    print(f"module {name}")
    d = load(path)
    if d is None:
        save(path, asmdef(name, refs))
    else:
        for r in refs:
            add_ref(path, r)
    ensure_tests()
    ensure_editor()
    for p in list(TEST_ASM.values()) + [EDITOR_ASM]:
        add_ref(p, name)
    (GAME / f"Tests/EditMode/{mod}").mkdir(parents=True, exist_ok=True)
    code_root = GAME.relative_to(ROOT).as_posix()
    print(f"next: add the first script in {code_root}/Scripts/{mod}/ (namespace {name}), tests in "
          f"{code_root}/Tests/EditMode/{mod}/ (namespace {name}.Tests), then run verify.sh")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
