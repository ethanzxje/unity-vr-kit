#!/usr/bin/env python3
"""Static checks for the game's conventions (values from .claude/project.env) (C#, shaders, asmdefs, .meta files).

Catches the mistakes AI agents make most often in Unity before Unity even compiles:
materials whose shader does not render in XR (XR001),
UnityEditor code in runtime assemblies (breaks the player build), MonoBehaviour class/file name mismatch,
per-frame allocations, banned APIs, missing stereo macros in shaders, bad asmdefs, orphan/duplicate .meta files.

Usage:
  python3 -I Tools/lint/lint.py <files...>      # lint the given files (unknown types / paths outside Assets/_Game are skipped)
  python3 -I Tools/lint/lint.py --all           # every .cs/.shader/.hlsl/.asmdef under Assets/_Game + module layout
  python3 -I Tools/lint/lint.py --meta          # .meta integrity for the whole Assets/ folder
  python3 -I Tools/lint/lint.py --all --meta    # both (what verify.sh runs)
Options: --errors-only (hide warnings).
Output: "<path>:<line>: error|warning [RULE] message". Exit 1 when there is at least one error, else 0.
Suppress one finding with a comment on the same line or the line above: `// lint-ignore CS020` (give the reason).
Rule reference: .claude/rules/csharp.md, .claude/rules/shaders.md, .claude/rules/unity-assets.md.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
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


def _profile() -> dict[str, str]:
    """Project profile: KEY="value" lines of .claude/project.env (CODE_ROOT, NAMESPACE, ...)."""
    prof: dict[str, str] = {}
    try:
        for line in (ROOT / ".claude/project.env").read_text().splitlines():
            m = re.match(r'^([A-Z_]+)="(.*)"\s*$', line.strip())
            if m:
                prof[m.group(1)] = m.group(2)
    except OSError:
        pass
    return prof


PROFILE = _profile()
GAME = PROFILE.get("CODE_ROOT", "Assets/_Game").rstrip("/") + "/"
SCRATCH = PROFILE.get("SCRATCH_ROOT", "Assets/_AgentScratch").rstrip("/") + "/"
NS = PROFILE.get("NAMESPACE", "Game")
EDITOR_NS = PROFILE.get("EDITOR_NAMESPACE", NS + ".EditorTools")
SCENE_FLOW_OWNER = PROFILE.get("SCENE_FLOW_OWNER", "GameFlow")
INPUT_GATEWAY = PROFILE.get("INPUT_GATEWAY", "")          # the one class allowed to read OVRInput (CS070); "" = off
INPUT_GATEWAY_DIR = PROFILE.get("INPUT_GATEWAY_DIR", "Controls")
# Classes allowed to write the camera rig (CS040): player-driven locomotion and the rig follower
RIG_WRITERS = tuple(x.strip() for x in PROFILE.get("RIG_WRITERS", "RigFollower,LocomotionDriver").split(",") if x.strip())

findings: list[tuple[str, int, str, str, str]] = []  # (path, line, level, rule, message)


def report(path: str, line: int, level: str, rule: str, msg: str, raw_lines: list[str] | None = None) -> None:
    if raw_lines is not None:
        for ln in (line, line - 1):
            if 1 <= ln <= len(raw_lines) and re.search(r"lint-ignore\b[^\n]*\b" + rule + r"\b", raw_lines[ln - 1]):
                return
    findings.append((path, line, level, rule, msg))


def rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


# ---------------------------------------------------------------- C# source stripping

def strip_cs(src: str) -> tuple[str, str, list[int]]:
    """Return (code, comments, interp_positions).

    code: comments and string/char literal contents blanked (newlines kept, so offsets/lines match).
    comments: only comment text kept (everything else blanked).
    interp_positions: offsets of interpolated strings ($"...").
    """
    n = len(src)
    code = list(src)
    com = [c if c == "\n" else " " for c in src]
    interp: list[int] = []
    i = 0
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            j = src.find("\n", i)
            j = n if j == -1 else j
            for k in range(i, j):
                com[k] = src[k]
                code[k] = " "
            i = j
            continue
        if c == "/" and nxt == "*":
            j = src.find("*/", i + 2)
            j = n if j == -1 else j + 2
            for k in range(i, j):
                if src[k] != "\n":
                    com[k] = src[k]
                    code[k] = " "
            i = j
            continue
        if c == "'":
            j = i + 1
            while j < n and src[j] != "'" and src[j] != "\n":
                j += 2 if src[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                code[k] = " "
            i = j + 1
            continue
        if c == '"' or (c in "$@" and nxt in '"$@'):
            # prefix: $, @, $@, @$ ; raw strings """ not specially handled beyond triple quote skipping
            j = i
            verbatim = False
            is_interp = False
            while j < n and src[j] in "$@":
                verbatim |= src[j] == "@"
                is_interp |= src[j] == "$"
                j += 1
            if j >= n or src[j] != '"':
                i += 1
                continue
            if is_interp:
                interp.append(i)
            if src.startswith('"""', j):
                end = src.find('"""', j + 3)
                end = n if end == -1 else end + 3
            else:
                k = j + 1
                while k < n:
                    if verbatim and src[k] == '"' and k + 1 < n and src[k + 1] == '"':
                        k += 2
                        continue
                    if not verbatim and src[k] == "\\":
                        k += 2
                        continue
                    if src[k] == '"' or (not verbatim and src[k] == "\n"):
                        break
                    k += 1
                end = k + 1
            for k in range(j + 1, min(end - 1, n)):
                if src[k] != "\n":
                    code[k] = " "
            i = end
            continue
        i += 1
    return "".join(code), "".join(com), interp


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def block_end(code: str, open_brace: int) -> int:
    depth = 0
    for k in range(open_brace, len(code)):
        if code[k] == "{":
            depth += 1
        elif code[k] == "}":
            depth -= 1
            if depth == 0:
                return k
    return len(code) - 1


VI_CHARS = re.compile(
    "[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
    "ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]"
)
UNITY_OBJECT_BASES = {"MonoBehaviour", "ScriptableObject", "Editor", "EditorWindow", "StateMachineBehaviour",
                      "ScriptableWizard", "PropertyDrawer"}
HOT_METHODS = ("Update", "FixedUpdate", "LateUpdate", "OnGUI", "OnTriggerStay", "OnCollisionStay",
               "OnAnimatorIK", "OnAnimatorMove", "OnRenderObject", "OnWillRenderObject")
HOT_ERRORS = [
    (r"\bnew\s+(?:\w+\.)*(List|Dictionary|HashSet|Queue|Stack|LinkedList|SortedList|SortedDictionary|StringBuilder)\s*<?",
     "allocates a collection every frame; allocate once in Awake/field and Clear() it"),
    (r"\bnew\s+[A-Za-z_][\w.]*\s*\[", "allocates an array every frame; preallocate it"),
    (r"\bnew\s+WaitFor(Seconds|EndOfFrame|FixedUpdate)\b", "allocates a yield instruction every frame; cache it"),
    (r"\.\s*(ToList|ToArray|ToDictionary|Where|Select|SelectMany|OrderBy|OrderByDescending|GroupBy|Any|All|"
     r"First|FirstOrDefault|Last|LastOrDefault|Sum|Average|Aggregate|Distinct|Concat|Count)\s*\(",
     "LINQ/enumerable call allocates in a per-frame method; use a plain loop"),
    (r"\bstring\s*\.\s*(Format|Concat|Join)\s*\(", "string building allocates every frame"),
    (r"\bGetComponents?(InChildren|InParent)?\s*[<(]", "GetComponent in a per-frame method; cache the reference in Awake"),
    (r"\bCamera\s*\.\s*main\b", "Camera.main in a per-frame method; cache it (or get it from the rig reference)"),
    (r"\btag\s*[!=]=", "comparing .tag allocates; use CompareTag"),
    (r"\bPhysics\s*\.\s*(RaycastAll|OverlapSphere|OverlapBox|OverlapCapsule|SphereCastAll|CapsuleCastAll|BoxCastAll)\s*\(",
     "allocating physics query; use the NonAlloc variant / Physics.*NonAlloc with a preallocated buffer"),
    (r"\bFind(ObjectOfType|ObjectsOfType|FirstObjectByType|AnyObjectByType|ObjectsByType)\b|\bGameObject\s*\.\s*Find",
     "scene search in a per-frame method"),
]
HOT_WARNINGS = [
    (r"\bDebug\s*\.\s*Log(Warning|Error|Format)?\s*\(", "Debug.Log on a per-frame path allocates and is slow on device"),
    (r"=>", "lambda in a per-frame method may allocate a closure; use a cached delegate or a method"),
    (r"\bStartCoroutine\s*\(", "StartCoroutine every frame allocates"),
    (r"\.\s*name\b", ".name allocates a string every call; cache it or compare ids"),
]
BANNED_RUNTIME = [
    (r"\bFind(ObjectOfType|ObjectsOfType|FirstObjectByType|AnyObjectByType|ObjectsByType)\b",
     "no scene-wide searches; pass references via the Inspector or event channels (ARCH_DOC)"),
    (r"\bGameObject\s*\.\s*(Find|FindWithTag|FindGameObjectWithTag|FindGameObjectsWithTag)\b",
     "no GameObject.Find*; use serialized references or event channels"),
]


def module_of(path: str) -> tuple[str, str]:
    """Return (kind, module) for a path under Assets/_Game/. kind: runtime|editor|tests-edit|tests-play|other."""
    sub = path[len(GAME):] if path.startswith(GAME) else ""
    parts = sub.split("/")
    if parts[0] == "Scripts" and len(parts) > 2:
        return "runtime", parts[1]
    if parts[0] == "Editor":
        return "editor", "EditorTools"
    if parts[0] == "Tests" and len(parts) > 1:
        return ("tests-edit" if parts[1] == "EditMode" else "tests-play"), parts[2] if len(parts) > 3 else ""
    return "other", ""


def lint_cs(p: Path) -> None:
    path = rel(p)
    if not (path.startswith(GAME) or path.startswith(SCRATCH)):
        # Vendor folders (SDK-generated or third-party asset packs) keep their own layout.
        if path.startswith("Assets/") and not path.startswith(("Assets/Oculus/", "Assets/Plugins/", "Assets/XR/",
                                                                "Assets/StylizedWater2/", "Assets/polyperfect/")):
            report(path, 1, "error", "CS001", f"game code must live under {GAME}<area>/ (experiments: {SCRATCH})")
        return
    src = p.read_text(encoding="utf-8-sig", errors="replace")
    raw = src.splitlines()
    code, com, interp = strip_cs(src)
    if p.name == "AssemblyInfo.cs":  # assembly attributes only: no namespace/type by design
        for idx, line in enumerate(com.splitlines(), 1):
            if VI_CHARS.search(line):
                report(path, idx, "error", "CS030", "comments must be in English", raw)
        return
    kind, module = module_of(path) if path.startswith(GAME) else ("scratch", "")
    runtime = kind == "runtime" or (kind == "scratch" and "/Editor/" not in path and "Tests" not in path)

    if path.startswith(GAME) and kind == "other":
        report(path, 1, "error", "CS001", "C# under Assets/_Game must be in Scripts/<Module>/, Editor/ or Tests/EditMode|PlayMode/")

    # --- namespace
    ns = re.findall(r"^\s*namespace\s+([\w.]+)", code, re.M)
    if path.startswith(GAME):
        if not ns:
            report(path, 1, "error", "CS002", f"missing namespace ({NS}.<Module>)")
        else:
            n0 = ns[0]
            if not n0.startswith(NS + "."):
                report(path, 1, "error", "CS002", f"namespace '{n0}' must start with '{NS}.'")
            elif kind == "runtime" and not (n0 == f"{NS}.{module}" or n0.startswith(f"{NS}.{module}.")):
                report(path, 1, "error", "CS002", f"namespace '{n0}' must be {NS}.{module}[.*] (folder Scripts/{module}/)")
            elif kind == "editor" and not n0.startswith(EDITOR_NS):
                report(path, 1, "error", "CS002", f"editor namespace '{n0}' must be {EDITOR_NS}[.*] "
                       f"('{NS}.Editor' would shadow UnityEditor.Editor)")
            elif kind.startswith("tests") and ".Tests" not in n0:
                report(path, 1, "error", "CS002", f"test namespace '{n0}' must be {NS}.<Module>.Tests")

    # --- class / file name (Unity serializes MonoBehaviour/ScriptableObject by file name)
    stem = p.stem
    types = re.findall(r"\b(?:class|struct|interface|enum|record)\s+(\w+)", code)
    for m in re.finditer(r"\bclass\s+(\w+)\s*(?:<[^>{]*>)?\s*:\s*([\w.]+)", code):
        name, base = m.group(1), m.group(2).split(".")[-1]
        if base in UNITY_OBJECT_BASES and name != stem:
            report(path, line_of(code, m.start()), "error", "CS003",
                   f"{base} '{name}' must be in a file named {name}.cs (Unity loses the script reference otherwise)", raw)
    if types and stem not in types and not stem.endswith(("Extensions", "Constants")):
        report(path, 1, "warning", "CS003", f"no type named '{stem}' in {p.name}; one top-level type per file, named like the file")

    # --- UnityEditor in runtime code (breaks the player build)
    if runtime:
        depth_editor = []  # stack of bools: is this #if block editor-only?
        for idx, line in enumerate(code.splitlines(), 1):
            s = line.strip()
            if s.startswith("#if"):
                depth_editor.append("UNITY_EDITOR" in s and "!" not in s.split("UNITY_EDITOR")[0][-2:])
                continue
            if s.startswith("#elif") or s.startswith("#else"):
                if depth_editor:
                    depth_editor[-1] = False
                continue
            if s.startswith("#endif"):
                if depth_editor:
                    depth_editor.pop()
                continue
            if re.search(r"\bUnityEditor\b", line) and not any(depth_editor):
                report(path, idx, "error", "CS060", "UnityEditor used in runtime code outside #if UNITY_EDITOR — the player build will fail", raw)

    if runtime:
        for pat, msg in BANNED_RUNTIME:
            for m in re.finditer(pat, code):
                report(path, line_of(code, m.start()), "error", "CS010", msg, raw)
        for m in re.finditer(r"\bSceneManager\s*\.\s*(LoadScene|LoadSceneAsync|UnloadSceneAsync)\b", code):
            if not re.match(r"(SceneLoader|GameFlow\w*)$", stem):
                report(path, line_of(code, m.start()), "error", "CS011", f"only {SCENE_FLOW_OWNER}/SceneLoader may load or unload scenes", raw)
        for m in re.finditer(r"\bResources\s*\.\s*Load", code):
            report(path, line_of(code, m.start()), "warning", "CS012", "Resources.Load: prefer serialized references", raw)
        for m in re.finditer(r"\bDontDestroyOnLoad\s*\(", code):
            report(path, line_of(code, m.start()), "warning", "CS013", "DontDestroyOnLoad: persistent objects belong in the Persistent scene", raw)
        for m in re.finditer(r"\bpublic\s+static\s+[\w<>]+\s+Instance\b", code):
            report(path, line_of(code, m.start()), "warning", "CS014", "static singleton: use Inspector references or event channels", raw)
        if INPUT_GATEWAY and f"/{INPUT_GATEWAY_DIR}/" not in path:
            for m in re.finditer(r"\bOVRInput\s*\.\s*(Get|GetDown|GetUp)\s*\(", code):
                report(path, line_of(code, m.start()), "error", "CS070", "read controllers through "
                       f"{INPUT_GATEWAY} (scenarios fake only that read)", raw)
        for m in re.finditer(r"\basync\s+void\b", code):
            report(path, line_of(code, m.start()), "warning", "CS050", "async void swallows exceptions; return Task/Awaitable", raw)
        for m in re.finditer(r"\b\w*(Camera|camera|Rig\b|rig\b|CameraRig|CenterEye|TrackingSpace|Head\b|head\b)\w*\s*\.\s*"
                             r"(transform\s*\.\s*)?(position|rotation|localPosition|localRotation|eulerAngles|localEulerAngles)\s*=(?!=)",
                             code):
            if not any(w in stem for w in RIG_WRITERS):
                report(path, line_of(code, m.start()), "warning", "CS040",
                       f"moves the camera/rig: only {', '.join(RIG_WRITERS)} (RIG_WRITERS in the profile) may do this, "
                       "and only from player input (COMFORT_DOC) — confirm with the design", raw)

    # --- per-frame hot paths
    hot_ranges = []
    for m in re.finditer(r"\bvoid\s+(" + "|".join(HOT_METHODS) + r")\s*\([^)]*\)\s*\{", code):
        start = m.end() - 1
        hot_ranges.append((m.group(1), start, block_end(code, start)))
    for meth, a, b in hot_ranges:
        body = code[a:b]
        for pat, msg in HOT_ERRORS:
            for m in re.finditer(pat, body):
                report(path, line_of(code, a + m.start()), "error", "CS020", f"{meth}: {msg}", raw)
        for pat, msg in HOT_WARNINGS:
            for m in re.finditer(pat, body):
                report(path, line_of(code, a + m.start()), "warning", "CS021", f"{meth}: {msg}", raw)
        for pos in interp:
            if a <= pos <= b:
                report(path, line_of(code, pos), "error", "CS020", f"{meth}: interpolated string allocates every frame", raw)
    if hot_ranges and runtime and re.search(r"^\s*using\s+System\.Linq\s*;", code, re.M):
        report(path, 1, "warning", "CS031", "System.Linq in a file with per-frame methods; keep LINQ out of hot paths")

    # --- language: English only in comments; no hard-coded Vietnamese UI text
    for idx, line in enumerate(com.splitlines(), 1):
        if VI_CHARS.search(line):
            report(path, idx, "error", "CS030", "comments must be in English", raw)
    com_lines = com.splitlines()
    for idx, rl in enumerate(raw, 1):
        if VI_CHARS.search(rl) and not VI_CHARS.search(com_lines[idx - 1] if idx - 1 < len(com_lines) else ""):
            report(path, idx, "warning", "CS032", "non-English text in code: player-facing text belongs in Localization String Tables", raw)


# ---------------------------------------------------------------- shaders

def lint_shader(p: Path) -> None:
    path = rel(p)
    if not (path.startswith(GAME) or path.startswith(SCRATCH)):
        return
    src = p.read_text(encoding="utf-8", errors="replace")
    raw = src.splitlines()
    code = re.sub(r"//[^\n]*", lambda m: " " * len(m.group()), src)

    def find(pat):
        return [line_of(code, m.start()) for m in re.finditer(pat, code)]

    # SH001 (opaque texture), SH002 (depth texture) and SH006 (clip/discard) were Quest-standalone limits: dropped with
    # the PC VR pivot (2026-12-10). GrabPass stays banned: it is built-in-pipeline only.
    for ln in find(r"\bGrabPass\b"):
        report(path, ln, "error", "SH001", "GrabPass is built-in pipeline only; use the SRP opaque texture instead", raw)
    for ln in find(r"\bCGPROGRAM\b|UnityCG\.cginc"):
        report(path, ln, "error", "SH003", "built-in pipeline code (CGPROGRAM/UnityCG); use HLSLPROGRAM + URP ShaderLibrary includes", raw)
    if len(re.findall(r"#pragma\s+multi_compile\b(?!_instancing)", code)) > 3:
        report(path, 1, "warning", "SH007", "many multi_compile lines multiply variants; prefer shader_feature_local")

    if p.suffix == ".shader":
        if "HLSLPROGRAM" in code and not re.search(r'"RenderPipeline"\s*=\s*"UniversalPipeline"', code):
            report(path, 1, "warning", "SH005", 'SubShader should be tagged "RenderPipeline"="UniversalPipeline"')
        if re.search(r"^\s*Properties\s*\{", code, re.M) and "HLSLPROGRAM" in code \
                and "CBUFFER_START(UnityPerMaterial)" not in code.replace(" ", "") and "UnityPerMaterial" not in code:
            report(path, 1, "error", "SH004", "material properties must be declared in CBUFFER_START(UnityPerMaterial) (SRP Batcher)")
        # Every pass with a vertex program needs the single-pass-instanced (multiview) macros.
        for m in re.finditer(r"HLSLPROGRAM(.*?)ENDHLSL", code, re.S):
            block = m.group(1)
            if not re.search(r"#pragma\s+vertex\b", block):
                continue
            uses_include = re.search(r'#include\s+"(?!Packages/)', block)
            for macro in ("UNITY_VERTEX_INPUT_INSTANCE_ID", "UNITY_VERTEX_OUTPUT_STEREO",
                          "UNITY_SETUP_INSTANCE_ID", "UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO"):
                if macro not in block and not uses_include:
                    report(path, line_of(code, m.start()), "error", "SH010",
                           f"pass is missing {macro} (renders in one eye only / breaks with Single Pass Instanced)", raw)
            if not re.search(r"#pragma\s+multi_compile_instancing", block):
                report(path, line_of(code, m.start()), "warning", "SH011", "add #pragma multi_compile_instancing", raw)


# ---------------------------------------------------------------- asmdef

def lint_asmdef(p: Path) -> None:
    path = rel(p)
    if not path.startswith(GAME):
        return
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        report(path, e.lineno, "error", "AD000", f"invalid JSON: {e.msg}")
        return
    kind, module = module_of(path + "/x/y")
    folder = p.parent.as_posix()
    name = d.get("name", "")
    sub = rel(p.parent)[len(GAME):]
    parts = sub.split("/")
    refs = d.get("references", [])
    if parts[0] == "Scripts" and len(parts) == 2:
        exp = f"{NS}.{parts[1]}"
        if name != exp:
            report(path, 1, "error", "AD001", f"asmdef name '{name}' must be '{exp}'")
        if d.get("rootNamespace") != exp:
            report(path, 1, "error", "AD001", f"rootNamespace must be '{exp}'")
        if d.get("includePlatforms"):
            report(path, 1, "error", "AD003", "runtime asmdef must not restrict includePlatforms")
        for r in refs:
            if "EditorTools" in r or "Tests" in r:
                report(path, 1, "error", "AD004", f"runtime asmdef references editor/test assembly '{r}'")
    elif parts[0] == "Editor":
        if d.get("includePlatforms") != ["Editor"]:
            report(path, 1, "error", "AD003", 'editor asmdef needs "includePlatforms": ["Editor"]')
        if name != EDITOR_NS:
            report(path, 1, "error", "AD001", f"editor asmdef must be named {EDITOR_NS}")
    elif parts[0] == "Tests":
        if "UNITY_INCLUDE_TESTS" not in d.get("defineConstraints", []):
            report(path, 1, "error", "AD003", 'test asmdef needs "defineConstraints": ["UNITY_INCLUDE_TESTS"]')
        if d.get("autoReferenced", True):
            report(path, 1, "error", "AD003", 'test asmdef needs "autoReferenced": false')
        if "nunit.framework.dll" not in d.get("precompiledReferences", []):
            report(path, 1, "error", "AD003", 'test asmdef needs "precompiledReferences": ["nunit.framework.dll"] with overrideReferences true')
        if len(parts) > 1 and parts[1] == "EditMode" and d.get("includePlatforms") != ["Editor"]:
            report(path, 1, "error", "AD003", 'EditMode test asmdef needs "includePlatforms": ["Editor"]')
    else:
        report(path, 1, "error", "AD002", f"unexpected asmdef location {folder}; see the folder table in .claude/rules/csharp.md")


def lint_layout() -> None:
    scripts = ROOT / GAME / "Scripts"
    if not scripts.is_dir():
        return
    for mod in sorted(x for x in scripts.iterdir() if x.is_dir()):
        asm = list(mod.glob("*.asmdef"))
        if len(asm) != 1:
            report(rel(mod), 1, "error", "AD005", f"module folder needs exactly one asmdef at its root (found {len(asm)}); "
                   "create modules with Tools/unity/new_module.py")


# ---------------------------------------------------------------- .meta integrity

def lint_meta() -> None:
    assets = ROOT / "Assets"
    guids: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(assets):
        # Unity ignores hidden entries and names ending with '~'
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and not d.endswith("~")]
        entries = [os.path.join(dirpath, d) for d in dirnames] + [
            os.path.join(dirpath, f) for f in filenames if not f.startswith(".") and not f.endswith("~")]
        for e in entries:
            if e.endswith(".meta"):
                target = e[:-5]
                if not os.path.exists(target):
                    report(rel(Path(e)), 1, "error", "MT002", "orphan .meta (its asset is gone): delete it together with the asset")
                    continue
                m = re.search(r"^guid:\s*([0-9a-f]{32})", Path(e).read_text(errors="replace"), re.M)
                if m:
                    g = m.group(1)
                    if g in guids:
                        report(rel(Path(e)), 1, "error", "MT003", f"duplicate GUID {g} (also {guids[g]}): a copied .meta — delete one and let Unity regenerate")
                    guids[g] = rel(Path(e))
            elif not os.path.exists(e + ".meta"):
                report(rel(Path(e)), 1, "error", "MT001", "no .meta: let Unity import it (verify.sh recompiles/refreshes) — never write .meta by hand")
    # Tracked asset whose .meta is not tracked: broken on every other checkout.
    try:
        tracked = set(subprocess.run(["git", "-C", str(ROOT), "ls-files", "Assets"], capture_output=True, text=True,
                                     check=True).stdout.splitlines())
    except (OSError, subprocess.CalledProcessError):
        return
    for t in tracked:
        if not t.endswith(".meta") and t + ".meta" not in tracked:
            report(t, 1, "error", "MT004", "tracked in git without its .meta: `git add` the .meta too")


# ---------------------------------------------------------------- materials: XR-safe shaders (quality pass G3)

# Shader name prefixes verified to render under XR single-pass instanced on the Meta XR Simulator / Quest
# (.claude/rules/shaders.md "XR shader allowlist"). Built-in-pipeline CG shaders (UnityCG.cginc, e.g. the
# TextMeshPro/Mobile/* and TextMeshPro/Distance Field* family) draw nothing in XR while a mono camera still shows them.
XR_SHADER_ALLOW = tuple(["Universal Render Pipeline/", "HDRP/", NS + "/", "TextMeshPro/SRP/", "Shader Graphs/"]
                        + [x.strip() for x in PROFILE.get("XR_SHADER_EXTRA", "").split(",") if x.strip()])
BUILTIN_GUIDS = {"0000000000000000f000000000000000", "0000000000000000e000000000000000"}
_guid_index: dict[str, Path] | None = None


def guid_index() -> dict[str, Path]:
    """GUID -> asset path for every asset under Assets/ and the package cache (read from the .meta files)."""
    global _guid_index
    if _guid_index is None:
        _guid_index = {}
        for base in (ROOT / "Assets", ROOT / "Library" / "PackageCache", ROOT / "Packages"):
            if not base.is_dir():
                continue
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                for f in filenames:
                    if not f.endswith(".meta") or not f[:-5].endswith(
                            (".shader", ".shadergraph", ".watershader", ".watershader3", ".mat", ".asset")):
                        continue
                    try:
                        with open(os.path.join(dirpath, f), errors="replace") as fh:
                            head = fh.read(400)
                    except OSError:
                        continue
                    m = re.search(r"^guid:\s*([0-9a-f]{32})", head, re.M)
                    if m:
                        _guid_index.setdefault(m.group(1), Path(dirpath) / f[:-5])
    return _guid_index


def shader_name(path: Path) -> tuple[str, bool]:
    """(shader name, uses the built-in pipeline CG library) for a shader asset."""
    text = path.read_text(errors="replace")
    if path.suffix == ".shadergraph":
        m = re.search(r'"m_Path"\s*:\s*"([^"]*)"', text)
        folder = m.group(1) if m and m.group(1) else "Shader Graphs"
        return f"{folder}/{path.stem}", False
    if path.suffix.startswith(".watershader"):
        return "Stylized Water 2/" + path.stem, False
    m = re.search(r'^\s*Shader\s+"([^"]+)"', text, re.M)
    return (m.group(1) if m else path.stem), "UnityCG.cginc" in text


def material_blocks(path: Path) -> dict[str, str]:
    """fileID -> m_Shader reference text, for each Material (!u!21) block of a YAML asset."""
    out: dict[str, str] = {}
    text = path.read_text(errors="replace")
    for m in re.finditer(r"^--- !u!21 &(-?\d+)\n(.*?)(?=^--- |\Z)", text, re.S | re.M):
        sh = re.search(r"m_Shader:\s*\{([^}]*)\}", m.group(2))
        if sh:
            out[m.group(1)] = sh.group(1)
    return out


def check_material(owner: str, line: int, mat_path: Path, file_id: str | None) -> None:
    for fid, ref in material_blocks(mat_path).items():
        if file_id is not None and fid != file_id and not (file_id == "2100000" and mat_path.suffix == ".mat"):
            continue
        g = re.search(r"guid:\s*([0-9a-f]{32})", ref)
        where = rel(mat_path) if owner == rel(mat_path) else f"{rel(mat_path)} (used by {owner})"
        if not g or g.group(1) in BUILTIN_GUIDS:
            report(owner, line, "error", "XR001", f"material {where} uses a built-in shader: it does not render under "
                   f"XR single-pass instanced — use a URP / {NS}/* / TextMeshPro/SRP/* shader (.claude/rules/shaders.md)")
            continue
        sp = guid_index().get(g.group(1))
        if sp is None:
            report(owner, line, "error", "XR001", f"material {where}: shader GUID {g.group(1)} not found")
            continue
        name, cg = shader_name(sp)
        if cg or not name.startswith(XR_SHADER_ALLOW):
            why = "built-in pipeline CG (UnityCG.cginc)" if cg else "not on the XR allowlist"
            report(owner, line, "error", "XR001", f"material {where} uses shader '{name}' — {why}: it draws nothing in "
                   f"XR (Meta XR Simulator / Quest) while a mono camera shows it. Use a URP / {NS}/* / "
                   "TextMeshPro/SRP/* shader (.claude/rules/shaders.md \"XR shader allowlist\")")


def lint_materials(only: list[Path] | None = None) -> None:
    """Every material under Assets/_Game, and every material a game scene/prefab references (e.g. TMP text)."""
    g = ROOT / GAME
    files = only if only is not None else [x for x in g.rglob("*") if x.suffix in (".mat", ".unity", ".prefab")]
    for f in files:
        if not f.is_file():
            continue
        if f.suffix == ".mat":
            check_material(rel(f), 1, f, None)
            continue
        text = f.read_text(errors="replace")
        seen: set[tuple[str, str]] = set()
        for m in re.finditer(r"(?:m_sharedMaterial|m_Materials:\s*\n(?:\s*-\s*\{[^}]*\}\s*\n)*?\s*-)\s*:?\s*"
                             r"\{fileID:\s*(-?\d+),\s*guid:\s*([0-9a-f]{32})", text):
            key = (m.group(1), m.group(2))
            if key in seen:
                continue
            seen.add(key)
            mp = guid_index().get(m.group(2))
            if mp is None or mp.suffix not in (".mat", ".asset") or rel(mp).startswith(GAME):
                continue  # game materials are checked on their own; missing refs are Unity's job
            check_material(rel(f), line_of(text, m.start()), mp, m.group(1))


# ---------------------------------------------------------------- main

def main(argv: list[str]) -> int:
    errors_only = "--errors-only" in argv
    files = [a for a in argv if not a.startswith("--")]
    targets: list[Path] = [Path(f) if os.path.isabs(f) else ROOT / f for f in files]
    if "--all" in argv:
        g = ROOT / GAME
        if g.is_dir():
            targets += [x for x in g.rglob("*") if x.suffix in (".cs", ".shader", ".hlsl", ".asmdef")]
        lint_layout()
        lint_materials()
    else:
        mats = [t for t in targets if t.suffix == ".mat" and rel(t).startswith(GAME)]
        if mats:
            lint_materials(mats)
    for t in targets:
        if not t.is_file():
            continue
        if t.suffix == ".cs":
            lint_cs(t)
        elif t.suffix in (".shader", ".hlsl"):
            lint_shader(t)
        elif t.suffix == ".asmdef":
            lint_asmdef(t)
    if "--meta" in argv:
        lint_meta()
    shown = [f for f in findings if not (errors_only and f[2] == "warning")]
    for path, line, level, rule, msg in sorted(set(shown)):
        print(f"{path}:{line}: {level} [{rule}] {msg}")
    n_err = sum(1 for f in findings if f[2] == "error")
    n_warn = len(set(findings)) - n_err
    if shown or "--all" in argv or "--meta" in argv:
        print(f"lint: {n_err} error(s), {n_warn} warning(s)")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
