---
name: project-setup
model: inherit
effort: medium
description: Phase 1 setup of a Unity 6 VR game project — create or adopt the Unity project, add the XR stack (OpenXR, Meta XR Core/Interaction SDK, Input System, URP, Test Framework, Localization) with the user's OK, XR Plug-in Management and stereo render mode per TARGET (Windows PC VR and/or Android Quest), git ignore/LFS, then scaffold the kit's core framework (event channels, fader, game flow, save, settings, telemetry, scene builder, build script), reach the first VERIFY OK, the first XR capture and empty-scene frame timing on the target. Use when there is no Unity project yet, when adopting an existing project into the kit, or when the core framework is missing, e.g. "set up the Unity project", "create the project", "add the core framework", "prepare the project for Quest".
when_to_use: set up project, create Unity project, new Unity project, install XR packages, OpenXR setup, Meta XR SDK setup, scaffold core, scene builder, build script, first build, phase 1 setup
---

# Project setup (start of Foundation, Phase 1)

`<KEY>` = value in `.claude/project.env` (the project profile). Run after `init-project.sh` (profile, rules, docs)
and with TARGET / REFRESH_HZ decided (skill `game-concept`; STORES may stay `none`). Each step is checked before the next.

## 1. Unity and the CLI

- `unity status --project-path .` and `unity --help` / `unity projects --help` / `unity projects create --help`:
  read the help instead of guessing flags. Editors installed: `unity editors`.
- **New project:** pick the Unity 6 LTS the user has (or ask before installing one), create it in the repo root with
  the URP template: `unity projects create <name> --output-dir <parent> --editor-version <ver> --template 3d
  --no-cloud` (`3d` = the version's URP template). Cloud linking, sign-ins and installs need the user's OK.
- **Existing project:** read `ProjectSettings/ProjectVersion.txt` and `Packages/manifest.json`; record versions in
  `CLAUDE.md` "Stack". Never upgrade the editor or packages without the user's OK.
- Open it in the Editor (`unity projects open .` or the user opens it); verify needs it `ready`.

## 2. Packages (ask the user once, with the list)

| Package | Why | Targets |
|---|---|---|
| `com.unity.render-pipelines.universal` | URP: the XR-friendly pipeline the kit's lint and shaders assume | all |
| `com.unity.xr.management`, `com.unity.xr.openxr` | XR Plug-in Management + OpenXR loader | all |
| Meta XR Core SDK, Meta XR Interaction SDK | rig, hands, interactions, Link / Quest features | meta targets |
| `com.unity.inputsystem` | input under OpenXR (legacy `UnityEngine.Input` reads nothing) | all |
| `com.unity.test-framework` | EditMode/PlayMode tests (verify needs it) | all |
| `com.unity.localization` | string tables (lint CS032) | all |

Install with `unity command package add --name <id>@<version> --confirm true`. Meta package ids, versions and
install route (registry vs Asset Store), and whether to use Meta's rig or XR Interaction Toolkit: check with
skill `xr-docs-research` (Meta docs MCP / Context7) against the installed Unity version — keep every Meta package on
one matching version. Meta XR Core SDK setup (OVRManager, camera rig, Project Setup Tool, Android manifest): meta-vr
skill `hz-unity-meta-core-sdk`; interaction rig: `hz-unity-meta-interaction-sdk`. An existing project on Oculus
Integration or an older Meta SDK: `hz-unity-sdk-upgrade` (only with the user's OK, as a decision-log row).

## 3. XR and rendering settings (per TARGET)

- XR Plug-in Management: OpenXR on the **Windows, Mac, Linux** tab for `pcvr`, on the **Android** tab for `quest`;
  Meta feature group / interaction profiles as the Meta docs list them.
- Stereo **Render Mode** (provider settings page under XR Plug-in Management; some plug-ins call it Stereo Rendering
  Mode): Single Pass Instanced (Multiview on Android). Desktop XR: DirectX 11/12 only (Unity manual, "Introduction
  to stereo rendering").
- Meta's Project Setup Tool (Meta XR Core SDK) lists recommended fixes: read each, apply with the user's OK, note them
  in the decision log. Android player settings for Quest: skill `quest-standalone`.
- Settings are changed through the Editor API or UI, never by editing `ProjectSettings/*.asset` (guard asks); review
  the `ProjectSettings/` diff and explain each changed line.

## 4. Repo hygiene

- `.gitignore`: Unity standard (`Library/`, `Temp/`, `Obj/`, `Logs/`, `UserSettings/`, `MemoryCaptures/`,
  `*.csproj`, `*.sln`), plus `<BUILDS_DIR>/`, `.claude/state/`.
- Asset serialization Force Text and visible `.meta` files (Unity 6 defaults — confirm in Editor settings).
- Git LFS for binaries (`*.fbx *.blend *.png *.tga *.psd *.exr *.wav *.ogg *.mp4 *.ttf`): **ask before enabling** —
  it changes how everyone clones; never rewrite existing history.

## 5. Core framework (kit templates)

```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/tools/unity/scaffold_core.py" --dry-run   # read the plan
python3 -I "${CLAUDE_PLUGIN_ROOT}/tools/unity/scaffold_core.py"             # never overwrites
"${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh"               # import, compile, Core tests
unity command script eval --code 'return <SCENE_BUILD_ALL>();' --project-path . --result-only
```
Gives: event channels, `ScreenFader` + `<NAMESPACE>/ScreenFade` shader, `GameFlow` (only scene loader, additive,
behind the fade), versioned save, settings, local telemetry, `SceneBuilder`, `BuildScript` (`<BUILD_ENTRY>`), Core
EditMode tests. Set `SCENE_BUILD_ALL` / `BUILD_ENTRY` as the script prints. Further modules:
`new_module.py <Module> --refs Core`. Input gateway (the one class reading controllers, `<INPUT_GATEWAY>`) and the
rig prefab `<CODE_ROOT>/Prefabs/XRRig.prefab` are built next by a builder (skill `unity-authoring`), from the Meta /
XRI rig — until then SceneBuilder makes a placeholder camera without head tracking and says so.

## 6. First evidence

1. `verify.sh` → `VERIFY OK` (Core tests green, console clean, lint clean).
2. Meta XR Simulator installed and configured for the project (meta-vr skill `hz-xr-simulator-install-and-configure`;
   installs and loader changes need the user's OK; only one XR loader active per platform tab).
3. Scene builder run; Play mode starts in the persistent scene, the fade clears; first XR capture:
   `"${CLAUDE_PLUGIN_ROOT}/tools/playmode/capture-xr.sh" <CODE_ROOT>/Scenes/<PERSISTENT_SCENE>.unity` (view
   `CaptureView_Start`, skill `unity-verify` §3) — open the `.xr.png`: both eyes render the fade and the scene.
4. First player build: `unity command script eval --code 'return <BUILD_ENTRY>("windows", true);'` (or `android`).
5. `[Windows]` / `[Quest]` roadmap item: empty scene on the target at REFRESH_HZ, 0 missed frames for 60 s, numbers
   in `<PERF_DOC>` "Measurements" (skills `pcvr-link`, `quest-standalone`).

## Rules

- Packages, editor installs, LFS, cloud linking, app id and signing: the user's OK first (CLAUDE.md).
- Never start a batchmode Unity on the project the open Editor has loaded.
- Facts about settings and package ids come from the installed versions' docs; anything unconfirmed is written as
  "check with xr-docs-research", not as fact.

## Done (Phase 1 setup items)

`VERIFY OK` on the empty game; persistent scene built by the builder; XR capture saved; a development build exists;
target frame timing recorded or `PENDING Windows|Quest`; stack versions in `CLAUDE.md`; decisions logged.
