# <GAME_NAME> — guide for AI agents

<One paragraph: the game, the target (TARGET in the profile), the quality bar. Keep this file short; details live in
the design docs.>

## Read first

- Project profile: `.claude/project.env` (names, target, folders, doc paths). The unity-vr-kit plugin reads it.
- Where we are: the SessionStart hook prints the pipeline phase, the next roadmap item and the last handoff; full
  view: `python3 -I <kit>/tools/pipeline/status.py`. Phases and gates: skill `game-pipeline`.
- Design docs (source of truth): `<DOCS_INDEX>` — table "Which file to read when" + decision log.
- Agent workflow (loop, machines, handoff, compaction, visual eval): `docs/agent/workflow.md`.

## Stack

Unity <version> · <render pipeline> · OpenXR + Meta XR SDK <version> · Input System · Test Framework ·
Localization. Build targets: <Windows x64 (PC VR) / Android (Quest)>.

## Pipeline (skill `game-pipeline`)

Concept → Foundation (world, graphics, core action, feel) → Gameplay → Story and content → Polish (game v1
complete) → Release (optional) → Live (optional). One phase at a time; a gate closes it with its checks and the
user's OK. From Polish on: feature freeze.

## Loop for any change (skill `game-feature`)

plan (`game-design-docs`) → EditMode tests + plain C# logic → builders (`unity-authoring`) → verify until
`VERIFY OK` (`unity-verify`) → `vr-code-reviewer` → docs + roadmap → `handoff` at milestones. Items that need the
headset are tagged [Windows] (Link PC, `pcvr-link`) or [Quest] (standalone, `quest-standalone`); items that need the
user are [User]. Done only with that evidence. Commit only when asked.

## Model routing

Main session: design, gameplay code, shaders, hard debugging, gate reviews. `physics-engineer` (Fable): all physics.
`design-reviewer`, `vr-code-reviewer`, `art-reviewer` (Sonnet): fresh-context reviews of docs, code, captures.
`qa-tester` (Sonnet): test plans, regression runs, bug rows. `quick-task` (Sonnet): verify runs, logs, repo search,
small doc edits; Agent `model: sonnet` for docs research. Subagents return a summary, never raw logs. Only one agent
at a time drives the Unity Editor.

# Compact instructions

Compact only at milestones, after skill `handoff`. Keep: phase and current roadmap item + acceptance numbers, files
changed, last verify result, open decisions and user answers, which machine has to do what. Drop logs and file dumps.

## Mandatory rules

- **VR comfort:** never move or rotate the camera rig against the player's intent; scene changes through a fade
  (`<COMFORT_DOC>`).
- **Performance:** zero per-frame allocations in gameplay; no hitches during play; hold the target refresh rate
  (`<PERF_DOC>`).
- **Architecture:** logic in plain C# with EditMode tests; systems talk through ScriptableObject event channels; only
  `<SCENE_FLOW_OWNER>` changes scenes; one asmdef per module (kit `tools/unity/new_module.py`).
- **Unity assets:** never hand-edit `.meta`, scene or prefab YAML; builders or the `unity` CLI only.
- **Done** only when verify prints `VERIFY OK`; never weaken a test or tick a roadmap line without evidence. Same
  failure 3 times → stop and report with the evidence. Every bug fixed gets the test that would have caught it.
- **Original work:** genre and mechanics may be shared with other games; names, characters, art, music and levels
  of an existing game are never recreated.
- Ask first before installing packages/plugins/tools, spending credits (asset generation), changing the app id,
  signing in to services or stores. Signing keys and store accounts are the user's. Commit only when asked.
