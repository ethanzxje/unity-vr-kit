# Tools for AI agents in this repo

Which tools exist for this game, which are optional, and why. Skills bring the exact commands; this file records what
is **installed on which machine**, versions, and decisions about tools. Keep it current: a tool added or dropped →
a row here and a decision-log row. `<KEY>` = a value from `.claude/project.env`.

Last checked: <YYYY-MM-DD> on <Mac | Windows | both>.

## Installed and verified

Fill one row per tool after checking it on this machine (version from the tool itself, not from memory).

| Tool | Version | Used for | How to call | Kit skill |
|---|---|---|---|---|
| `unity` CLI (plugin `unity`) | <`unity --version`> | drive the open Editor: compile, tests, console, Play mode, C# eval, captures, imports, builds | `unity command <group> <name> --project-path .` | `unity-verify` |
| Unity Editor | <`ProjectSettings/ProjectVersion.txt`> | the project | — | `project-setup` |
| `metavr` CLI (Meta) | <`metavr --version`> | XR Simulator control (`metavr xrsim`), Quest device, logs, perf traces; `metavr adb` replaces a separate adb | `metavr --help`, `metavr xrsim readme` | `unity-verify`, `quest-standalone`, `performance` |
| Meta XR Simulator | <app version> | XR Play mode and captures without a headset | `capture-xr.sh` (kit `tools/playmode/`) | `unity-verify` §3 |
| Context7 MCP | — | version-matched Unity / Meta docs | `resolve-library-id` → `query-docs` | `xr-docs-research` |
| `jq`, `python3`, `git`, `bash` | <versions> | hooks and kit tools | — | — |
| `adb` / `metavr adb` | <version> | Quest standalone install, logs, OVR Metrics | — | `quest-standalone` |
| Blender (+ MCP for Blender, optional) | <version> | models, asset search, previews | Blender MCP tools | `art-pipeline` |

## Meta tooling: plugin `meta-vr` and when its skills are used

The `meta-vr` plugin (marketplace `meta-quest/agentic-tools`, Apache-2.0) adds `hz-*` skills and the `metavr` MCP
server. The kit's skills name the `hz-*` skill at the step that needs it; this table is the overview.
**Repo rules win** when an `hz-*` skill disagrees (e.g. OpenXR is this project's XR plug-in, builders instead of
hand edits, the kit's comfort and performance rules) — note the disagreement in the decision log.

| Need | `hz-*` skill | Kit skill that calls it |
|---|---|---|
| Meta XR Core SDK: OVRManager, OVRCameraRig, Project Setup Tool, manifest, passthrough, hand tracking, anchors | `hz-unity-meta-core-sdk` | `project-setup`, `quest-standalone` |
| Interaction SDK: grab, poke, ray, distance grab, teleport/locomotion, interactable canvases | `hz-unity-meta-interaction-sdk` | `vr-hands`, `vr-locomotion`, `vr-ui` |
| World-space UI sizing, TextMesh Pro resources | `hz-unity-meta-quest-ui`, `hz-unity-tmp-resources` | `vr-ui` |
| XR Simulator install / configuration; driving it (`metavr xrsim`) | `hz-xr-simulator-install-and-configure`, `hz-xr-simulator-control` | `project-setup`, `unity-verify` |
| Placement by bounds; FBX import paths | `hz-unity-placement`, `hz-unity-fbx-import` | `level-design`, `art-pipeline` |
| Perf on device: Perfetto traces, CPU hotspots | `hz-perfetto-debug`, `hz-simpleperf-debug` | `performance`, `quest-standalone` |
| Crashes / logs / screenshots on a Quest | `hz-vr-debug` | `quest-standalone`, `qa-tester` |
| Meta VR code pitfalls checklist | `hz-unity-code-review` | `vr-code-reviewer` |
| Comfort / interaction / accessibility guidance | `hz-immersive-designer` | `game-concept`, `design-reviewer` |
| SDK version upgrades, deprecated APIs | `hz-unity-sdk-upgrade`, `hz-api-upgrade` | `project-setup`, `xr-docs-research` |
| Platform SDK: entitlement check, achievements, leaderboards, IAP | `hz-unity-platform-sdk` | `release` |
| Store submission, build validation | `hz-store-submit` | `release` |
| Mixed reality: room/scene data, anchors (MRUK), passthrough camera | `hz-unity-meta-mixed-reality-utility-kit`, `hz-unity-passthrough-camera-access` | only when the concept is MR (`game-concept`) |
| Body tracking / avatar retargeting, face tracking | `hz-unity-meta-movement-sdk-retargeting`, `hz-unity-face-tracking` | only when the concept needs it |
| Project knowledge base | `hz-unity-project-analyzer` | optional; this repo's docs stay the source of truth |

Not relevant to a Unity game: `hz-spatial-sdk`, `hz-iwsdk-webxr`, `hz-react-native-expo`, `hz-metavrx-*`,
`hz-android-2d-porting`, `hz-store-pwa`, `portal`, `hz-platform-sdk` / `hz-psdk-integration` (Android/Kotlin).

## XR captures

`<kit>/tools/playmode/capture-xr.sh [--out <folder>] <scene> [view…]` (or `<XR_CAPTURE>` when the profile sets a
project script): Simulator activated without a dialog, Play mode, runtime checked to be the Simulator, head posed on
each `CaptureView_*`, `<view>.xr.png` + `<view>.camera.png` + `stats.txt` under `<CAPTURES_DIR>/<folder>/xr/`.
Editor side: `<EDITOR_NAMESPACE>.Capture.XrCaptureTool` (core framework). Notes:
- Simulator activation goes through an internal Meta SDK API by reflection; after an SDK update that renames it, the
  script fails with "ActivateSimulator not found": activate once from the Meta XR Simulator menu, then report it.
- Deactivating the Simulator does not change the runtime of the running Editor process (it keeps it until restart).
- Game view gizmos are turned off during captures (gizmo icons would pass for visible content).

## Meta XR Operator (optional, experimental)

Lets an agent see and drive the running XR app: scene graph, head/hand poses, simulated grab/poke input, screenshots.
It ships with recent Meta XR Core SDK versions together with its own agent skills
(`Library/PackageCache/com.meta.xr.sdk.core@*/Editor/MetaXROperator/Skills/` — check the installed version).
- Do not copy those skills into `.claude/skills/`: `Library/` is ignored and they change with the SDK.
- Enabling it changes this machine's Claude Code config (it registers the `metavr` MCP server): the user's OK first.
- Use it for mechanic tests with simulated input (Phases 2–3); never ship it in a release build; it does not replace
  headset measurements (it needs a Development build — never measure frame rate with one).
State here: <not enabled | enabled YYYY-MM-DD on Mac/Windows>.

## Reference code

Read for patterns; **check the license before copying anything**; clone into the scratchpad, never into the repo.
Record each repo you use (skill `xr-docs-research`):

| Repo | License (checked) | Stack / version | Take | Don't take |
|---|---|---|---|---|
| <e.g. oculus-samples/Unity-StarterSamples> | <MIT — date checked> | <Unity / Meta SDK version> | <what pattern> | <what not, why> |

Starting points to check (license and version first): the `oculus-samples` GitHub organization (Meta's Unity samples:
starter samples, Interaction SDK, MRUK, performance settings, AppSpaceWarp), `UnityTechnologies/open-project-1`
(persistent scene + event channel SOs), `meta-quest/agentic-tools` (the `hz-*` skills).

## Optional — needs the user's decision

| Tool | What it adds | Cost / risk | Decision |
|---|---|---|---|
| MCP for Blender | agent drives a running Blender (scene, screenshots, Python, asset search, paid 3D generation) | runs arbitrary Python on a localhost socket; telemetry on by default | <yes/no, date> |
| Meta XR Operator | see above | experimental | <yes/no, date> |
| Unity MCP servers (official or community) | scene/asset tools over MCP | overlap the `unity` CLI; some paid or add packages | <usually not needed> |
| Git LFS | binaries out of the git history | changes how everyone clones | <yes/no, date> |
