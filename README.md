# unity-vr-kit

A Claude Code plugin for making **a whole Unity VR game with AI agents — from idea to a complete game** (store release optional): Meta Quest
3/3S standalone, PC VR over Meta Horizon Link or SteamVR, OpenXR + Meta XR SDK. Everything game-specific lives in one
per-project file (`.claude/project.env`); everything else is the production method.

Two loops:
- **Production pipeline** (skill `game-pipeline`): Concept → **Foundation** (the whole base: world, graphics, sky,
  clouds, water, lighting, the core action and its feel, frame rate) → Gameplay → Story and content → Polish
  (**game v1 complete**). Release and Live are optional phases the user starts later. Each phase is a roadmap
  section closed by a **gate review**: the gate line declares its automatic checks (`checks: items, verify,
  perf-measured, …`, run by `tools/pipeline/status.py --gate`) and the user judges the rest.
- **Item loop** (skill `game-feature`): plan → test → implement → review → verify → remember → improve, for every
  feature, level, asset pass and bug fix inside a phase.

## Pipeline at a glance

| Phase | What happens | Skills | Agents |
|---|---|---|---|
| 0 Concept | pitch, pillars, why VR, the world and mood, the core action, target, v1 scope | `game-concept` | — |
| 1 Foundation | project + core framework, rig and comfort, core action physics and feel, sky, clouds, water, fog, lighting, sandbox world, base audio, quality tiers, frame rate on target; the user plays the sandbox | `project-setup`, `game-design-docs`, `vr-environment`, `level-design`, `vr-locomotion`, `vr-hands`, `audio`, `vr-graphics-settings`, `performance` | `design-reviewer`, `physics-engineer`, `art-reviewer` |
| 2 Gameplay | core loop, mechanics, progression, feedback; play sessions; keep / change / cut | `game-design-docs`, `prototype`, `game-feature`, `game-feel`, `playtest` | `vr-code-reviewer` |
| 3 Story and content | story, every chapter/level, onboarding, menus, save — a complete playthrough | `game-design-docs`, `level-design`, `vr-ui`, `audio`, `game-feature` | `vr-code-reviewer` |
| 4 Polish | final art and audio, game feel, options, performance on min hardware, bug pass — **game v1 complete** | `art-pipeline`, `audio`, `game-feel`, `performance`, `playtest` | `art-reviewer`, `qa-tester` |
| 5 Release (optional) | store requirements re-verified on official pages, RC, QA, submission | `release`, `pcvr-link`, `quest-standalone` | `qa-tester` |
| 6 Live (optional) | feedback triage, patches | `release`, `playtest` | `qa-tester` |

Always on: `unity-verify` (done = `VERIFY OK`), `handoff` (session memory), comfort and performance rules. The order
is the roadmap template's default; a game may reorder or add phases, the checks travel with each gate line.

## What is inside

| Part | Contents |
|---|---|
| `skills/` | **Pipeline:** `game-pipeline` (phases, gates, scope control), `game-concept`, `game-design-docs`, `project-setup`, `prototype`, `playtest`, `release` (optional). **Build:** `game-feature`, `unity-authoring` (scenes/prefabs by C# builders, never YAML), `unity-verify` (+ `verify.sh`). **VR systems:** `vr-locomotion`, `vr-hands`, `vr-ui`, `vr-graphics-settings`. **World and content:** `vr-environment` (sky, clouds, water, fog, lighting, time of day), `level-design`, `art-pipeline` (Blender MCP, asset sources, import, LODs, licenses), `audio`, `game-feel`. **Targets and performance:** `performance`, `pcvr-link`, `quest-standalone`. **Support:** `xr-docs-research`, `handoff` |
| `agents/` | `design-reviewer` (GDD holes, numbers, scope, comfort), `vr-code-reviewer` (comfort, allocations, stereo, Quest GPU, store-relevant runtime rules, architecture), `art-reviewer` (captures vs the art bible), `qa-tester` (test plans, regression, bug rows), `physics-engineer` (Fable: hands, joints, vehicles, tuning), `quick-task` (cheap worker) |
| `hooks/` | SessionStart: machine role, pipeline phase + next item + open bugs, Editor state, last handoff · guards: `.meta`/generated files and signing keys denied, raw scene/prefab/settings and checker edits ask, shell writes to scenes and git hook bypass denied · lint after each edit · compaction reminder from real context size · PreCompact state into the summary · Stop gate until verify passes |
| `tools/` | `pipeline/status.py` (phase dashboard, `--gate` runs the checks each gate line declares, bugs/assets/questions counts), `lint/lint.py` (C#, shaders, asmdefs, `.meta`, XR shader allowlist), `lint/docs_check.py` (roadmap evidence, gates, assets), `unity/new_module.py` (asmdefs), `unity/scaffold_core.py` (core framework into a new project), `build/build.sh` (Windows/Android player builds, install on Quest), `unity/editor-watchdog.sh`, `machine-role.sh` (`--link`, `--adb`), `playmode/lib.sh` (scripted Play mode helpers, XR helpers), `playmode/capture-xr.sh` (XR captures through the Meta XR Simulator at fixed `CaptureView_*` views) |
| `templates/` | `project.env` (the project profile), path-scoped `rules/`, `CLAUDE.md`, `settings.json`, **design docs** `docs/game/` (index + decision log, concept, gameplay, content, art bible, audio, UI/UX, comfort, architecture, performance budgets, roadmap with phases and self-describing gates, open questions, references, assets list, bugs), `docs/playtests/` and `docs/release/` (checklist, QA test plan), **Unity core framework** `unity/` (event channels, fader, scene flow, save, settings, telemetry, scene builder, build script, XR capture tool, tests), `docs/agent/` (workflow, handoff, tooling: installed tools + which meta-vr `hz-*` skill each kit skill calls) — copied by `scripts/init-project.sh` |
| `extras/` | Optional genre skills copied into a game with `init-project.sh --extra <name>`: `boat-physics` (hull buoyancy/drag, oar and paddle forces, waves) |
| `examples/` | `rowinggame.project.env` — a filled-in profile from the game the kit came from |

## Requirements

**Plugins** — declared as `dependencies` in `plugin.json`, installed with the kit:

| Plugin | Marketplace | Why the kit needs it |
|---|---|---|
| `unity` | `claude-plugins-official` (Unity's agent plugin) | the `unity` CLI that verify, builders, builds and scenarios drive |
| `meta-vr` | `meta-vr` (github `meta-quest/agentic-tools`) | Meta XR SDK skills, docs search (VRCs, Quest tools), XR Simulator, perf traces — the kit's skills name the `hz-*` skill at the step that needs it (overview: `docs/agent/tooling.md`) |
| `context7` | `claude-plugins-official` | version-matched library docs for `xr-docs-research` |

The `meta-vr` marketplace must be added before installing (`claude plugin marketplace add meta-quest/agentic-tools`).
Optional: the Blender MCP server (art pipeline), `csharp-lsp` (code navigation).

**Tools on PATH** — `jq`, `python3`, `git`, `bash` (Windows: Git for Windows) from day one; Unity 6 with the `unity`
CLI and an open Editor from Phase 1; `adb` when the target includes Quest standalone. The SessionStart hook lists
what is missing.

## Start a new game

```bash
mkdir my-vr-game && cd my-vr-game && git init
/path/to/unity-vr-kit/scripts/init-project.sh .          # profile, rules, CLAUDE.md, GDD + roadmap templates
claude plugin marketplace add meta-quest/agentic-tools
claude plugin marketplace add <this repo: OWNER/unity-vr-kit or a local path>
claude plugin install unity-vr-kit@unity-vr-kit --scope project
claude   # then: "I want to make a VR game about …"
```

Skill `game-pipeline` takes it from there: Phase 0 (`game-concept`) asks you only the decisions that are yours
(world, core action, target) and writes the concept; Phase 1 Foundation creates the Unity project (`project-setup`
asks before installing packages) and builds the world and the core action until you have played the sandbox and
approved it. From then on, "continue" or "what's next" works the roadmap item by item, and each gate comes back to
you with the evidence. A game that rows a boat adds `--extra boat-physics` to `init-project.sh`.

**Existing game:** `init-project.sh --no-docs`, then point the doc keys in `.claude/project.env` at your docs and
make sure the roadmap has `**Current phase: N**`, `## Phase N — Name` and `**Gate N:** … · checks: … · open` lines
(see `templates/docs/game/10-roadmap.md`).

## The project profile

`.claude/project.env` holds every value that differs between games: name, app id, target (`pcvr` | `quest` |
`both`, decided in Phase 0), refresh rate, stores (`none` until you choose to release), namespace, code root, builders folder, scene builder and build entry points, design
doc paths, bugs/assets/playtest/release paths, handoff path, the one class allowed to read controller input,
reserved stencil bits, extra XR shader prefixes, optional scenario list and XR capture script. Skills, rules and
agents write these as `<KEY>`; hooks and tools read the file directly.

## Conventions

- Logic in plain C# with EditMode tests; thin MonoBehaviours; ScriptableObject event channels; one asmdef per module.
- Scenes, prefabs and data assets only through idempotent builders or the `unity` CLI.
- Done = `verify.sh` prints `VERIFY OK`; headset-only criteria need real numbers from the target (`[Windows]`,
  `[Quest]`); user-only steps are `[User]`. A gate passes only with evidence and the user's OK.
- Files are the memory: decisions in the decision log, questions in the open questions, bugs in the bugs file,
  assets with licenses in the assets list, sessions in the handoff.
- Original games only: genre and mechanics may be shared; names, characters, art, music and levels of existing
  games are never recreated.
- Output is plain text: `== section`, `PASS …` / `FAIL …`, `VERIFY OK` / `VERIFY FAILED`, `GATE READY`, `BUILD OK`.

## Credits

Workflow ideas (strategic compaction, pre-compact state, config protection, git hook bypass guard, delegation
contract, config hygiene, silent-failure review) adapted from [ECC — Everything Claude Code](https://github.com/affaan-m/ECC)
(MIT, © 2026 Affaan Mustafa). No ECC code is copied. Unity/VR checklist items informed by
`Nice-Wolf-Studio/unity-claude-skills` (MIT) and `gamedev-skills/awesome-gamedev-agent-skills` (Apache-2.0).
Store and performance figures cite Meta Horizon, Unity and Steamworks documentation inside the skills that use them.
