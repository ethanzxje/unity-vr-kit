---
name: unity-verify
model: inherit
effort: low
description: Verify changes in the open Unity Editor — compile, console errors, EditMode/PlayMode tests, scripted Play mode runs via C# (script eval), game view screenshots and draw call/triangle stats. Use after every change to C#, shaders, scenes, prefabs or assets, and before ticking a roadmap item or reporting "done".
when_to_use: verify, check, run tests, compile errors, console errors, Unity screenshot, play mode test, render stats, "does it work"
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh" *) Bash(unity command *) Bash(unity status *)
---

# Verifying in Unity (unity CLI)

`<KEY>` = value in `.claude/project.env` (the project profile).

The repo drives the **open** Unity Editor through the `unity` CLI (Claude Code's Unity plugin). No MCP needed.
Every command: `unity command <group> <name> [--param value] --project-path .`; add `--result-only` for compact JSON.
Find commands: `unity command --query <keyword> --detail compact`; parameters: `unity command <group> <name> --help`.
General CLI guidance: skill `unity:unity-cli`.

## 1. Standard check (always run)

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh"            # Editor ready → recompile → lint → console errors → EditMode tests
"${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh" --playmode # + PlayMode tests
"${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh" --filter MovementMath  # only tests whose name contains the string
```
Exit 0 = clean. Report "done" only when the last line is `VERIFY OK`. On success it writes
`.claude/state/verify.stamp`; the Stop hook refuses to end a turn while C#/shader/asmdef changes are newer than the
stamp. The lint step (`$LINT --all --meta`, default the kit's `tools/lint/lint.py`) checks conventions, shader stereo macros, asmdefs and `.meta`
integrity — rule IDs are explained in `.claude/rules/*.md`. Exit 2 (no Editor): ask the user to open the
project in Unity; never start a batchmode Unity in parallel with an Editor that has the same project open.

Verified output format: `test run --json` prints one JSON line per test (`fullName`, `status`, `message`, `stackTrace`);
errors/summaries go to **stderr** as text ("error: Tests Failed: 1 of 2…", "No EditMode tests found") → always merge `2>&1`.
A project with no tests yet is reported as a skip, not a failure. EditMode tests live in `<CODE_ROOT>/Tests/EditMode/`.

## 2. Scripted Play mode runs

Skeleton for a scenario script (put it next to the project's scenario list, `<SCENARIOS>`; the kit's
`${CLAUDE_PLUGIN_ROOT}/tools/playmode/lib.sh` has these helpers ready: `eval_cs`, `check`, `wait_for`, `play_start/stop`, `finish`):

```bash
ucmd() { unity command "$@" --project-path . ; }
eval_cs() { ucmd script eval --format json --code "$1" 2>/dev/null | python3 -I -c 'import json,sys; print(json.load(sys.stdin))'; }
trap 'ucmd editor.playmode stop >/dev/null 2>&1 || true' EXIT   # ALWAYS stop Play mode on exit
ucmd editor set_auto_tick --enabled true --persist false >/dev/null   # Editor ticks frames even without focus
ucmd editor.playmode start >/dev/null
unity status --until-ready --project-path . >/dev/null
ucmd job wait --condition '{"member":"UnityEngine.Time.time","op":"greaterThan","value":3}' --timeout 30 >/dev/null
eval_cs 'return UnityEngine.GameObject.Find("Player").transform.position.ToString("F2");'
```
- Inject fake input through public members (e.g. a `Simulate…` method on the feature's controller) so features can be
  tested without a headset. Design such hooks in from the start.
- Compare numbers in Python at the end of the script, print PASS/FAIL per criterion, exit non-zero on failure.
- If the Editor is in Play mode **started by the user**, stop and ask; do not stop it yourself.
- Runtime input simulation of hands/controllers (grab, poke) is also possible with Meta XR Operator — see
  `<TOOLING_DOC>`, section "Meta XR Operator", or with `metavr xrsim input` (meta-vr skill `hz-xr-simulator-control`).

## 3. Look at it + render stats

```bash
unity command capture game_view --source camera --camera CenterEyeAnchor --width 1280 --height 720 --output-path Screenshots/x.png --project-path .
```
Then open the PNG with Read. The first capture after entering Play mode can be black → take one warm-up capture first.
- Current draw calls/tris: `eval_cs 'return UnityEditor.UnityStats.drawCalls + " " + UnityEditor.UnityStats.triangles;'`
  (only meaningful while the Game view renders, i.e. in Play mode). Compare with `<PERF_DOC>`.
- What the player sees: XR captures through the Meta XR Simulator — visual evidence is XR captures, never camera-only.
  ```bash
  "${CLAUDE_PLUGIN_ROOT}/tools/playmode/capture-xr.sh" [--out <pass>/<step>] <scene path> [view …]   # or <XR_CAPTURE> when set
  ```
  Opens the scene next to the persistent scene, activates the Simulator, fails unless the OpenXR runtime is the
  Simulator, poses the head on each `CaptureView_*` (rig writers from `RIG_WRITERS` paused) and writes
  `<view>.xr.png` (XR eye texture), `<view>.camera.png` (same framing, non-XR path) and `stats.txt` to
  `<CAPTURES_DIR>/<folder>/xr/`. Open the `.xr.png` files. Editor side: `<EDITOR_NAMESPACE>.Capture.XrCaptureTool`
  (core framework); `XrCaptureTool.Diff(a, b)` counts changed pixels (e.g. a panel visible in XR: hidden vs shown).
  Simulator missing or not configured → meta-vr skill `hz-xr-simulator-install-and-configure` (ask the user before
  installing); driving it from the shell (`metavr xrsim`: device, input, MP4 recording) → `hz-xr-simulator-control`.
  Over Link on Windows: skill `pcvr-link`.

## 4. Assets & scenes

- Import an external file: `unity command asset import --source <abs path> --path <CODE_ROOT>/...`
- Import settings: always `--dry-run true` first, read `applied`/`unknown`, then run for real.
- Experiments: put them in `<SCRATCH_ROOT>/` and delete afterwards
  (`unity command asset delete --asset <SCRATCH_ROOT> --confirm true`) — leave no junk in the project.
- Do not overwrite a scene the user has open unless asked; new scenes go in `<CODE_ROOT>/Scenes/`.

## Evidence rules

- A state read is not proof a change shows: an object can be active with correct bounds and still not draw (culling
  layer, shader, one eye). Visible changes need an XR capture.
- Before calling the Editor, a package or the CLI broken: change one variable in a minimal probe in
  `<SCRATCH_ROOT>/` and look at the result.
- "No Editor" is a conclusion, not one failed call: check `unity status --project-path .` and
  `unity command script recompile_status` (Safe Mode / importing) before telling the user to open it.
- Unsure about a CLI flag → `unity command <group> <name> --help`; root help not listing it proves nothing.
- Sources disagree (doc says X, scene ships Y) → name both, follow the design doc, report the shipped value as drift.

## Notes

- If a CLI call times out or every call fails, the Editor may be in **Safe Mode** (compile errors) or busy importing:
  `unity status --project-path .`, then read compile errors (`unity command script recompile_status`). Never work around
  a failing CLI by hand-editing scenes/assets; tell the user if the Editor cannot be reached.
- Clear stale console errors you caused yourself (`unity command console clear`) only after reading them.

- The CLI may announce a new version (`unity self-update`) or suggest installing the `unity-pipeline` skill: both
  **need the user's consent** — mention them, do not run them.
