# Changelog

## Unreleased

- `boat-physics` (extras): section "Rowboat: one oar per hand" — oarlock joint axes and limits (sweep, lift,
  feather), oar geometry, stroke phases and steering from physics only, auto-feather assist, grip/release (oar stays
  in the oarlock), haptics per hand, facing stern vs bow (push rowing) as a user decision; four rowboat acceptance
  checks (oarlock, feather, steering, release).
- `boat-physics` (extras): section "Collisions: the boat never passes through rocks" — only the solver moves the
  boat, collision hull separate from the buoyancy proxy, CCD/solver/depenetration settings, rock collider rules
  (closed volumes, minimum thickness from speed × dt, below the waterline), oar and hand contacts stay closed, impact
  and scrape events; six collision acceptance checks. `vr-code-reviewer` flags transform/MovePosition on dynamic
  bodies, non-convex mesh colliders on rigidbodies and fast bodies without CCD.
- `boat-physics` collisions widened from rocks to everything solid: static world, floating props, other boats,
  moving scenery (kinematic movers with a crush rule), a "not solid, by design" list in `<ARCH_DOC>`, a layer-matrix
  EditMode test; eleven collision checks. `level-design`: per-level "Solid coverage" check.

## 0.2.0 — 2026-12-10

From a feature loop to a production pipeline that ends in a complete game (store release optional):
- Pipeline: skill `game-pipeline` — Concept → Foundation (world, graphics, sky, clouds, water, lighting, the core
  action and its feel, frame rate; ends with the user playing the sandbox) → Gameplay → Story and content → Polish
  (game v1 complete); Release and Live are optional phases. Gates declare their own automatic checks on the gate
  line (`checks: items, verify, perf-measured, playtest, no-s1, …`), so phases can be reordered per game.
  `tools/pipeline/status.py`: dashboard, `--brief` for SessionStart, `--gate` runs the declared checks (verify uses
  the real change fingerprint).
- Profile: TARGET and REFRESH_HZ start empty and are decided with the user in Phase 0 (Gate 0 fails until set);
  STORES defaults to `none`. `release` re-verifies store rules on the official pages before use (protocol in the skill).
- New skills: `game-concept`, `project-setup`, `prototype`, `vr-environment` (sky, clouds, water, fog, lighting, time of day; `water-advanced.md`: oar ripples + boat wake sim, shore foam, LOD rings to the horizon, FFT ocean with physics-parity options), `level-design`, `art-pipeline`, `audio`, `vr-ui`,
  `vr-locomotion`, `game-feel`, `playtest`, `performance`, `quest-standalone`, `release`; `game-design-docs`
  rewritten to create the GDD set.
- New agents: `design-reviewer`, `art-reviewer`, `qa-tester`; `vr-code-reviewer` target-aware (Quest GPU, store
  runtime rules); `physics-engineer` no longer boat-specific.
- Targets: profile keys `TARGET` (pcvr | quest | both), `REFRESH_HZ`, `STORES`, `RIG_WRITERS` (lint CS040), `APP_ID`, `COMPANY`, `BUILD_ENTRY`,
  `BUILDS_DIR`, `ART_SOURCE_DIR` and the new doc keys (`CONCEPT_DOC`, `GAMEPLAY_DOC`, `CONTENT_DOC`, `AUDIO_DOC`,
  `UI_DOC`, `BUGS`, `PLAYTESTS_DIR`, `RELEASE_DOC`); `tools/build/build.sh`; `machine-role.sh --adb`.
- Templates: full design-doc set with the phase roadmap (concept doc with world/mood and core action sections), playtest session notes, release checklist and QA test plan,
  Unity core framework (`templates/unity`, installed by `tools/unity/scaffold_core.py`).
- `init-project.sh` works before a Unity project exists, copies the docs, `--extra <skill>`, `--no-docs`; ignores
  builds and signing keys. Signing keys are denied to edits (guard-edit).
- XR captures in the kit: `tools/playmode/capture-xr.sh` (Meta XR Simulator, runtime checked, head posed on each
  `CaptureView_*`, `.xr.png` + non-XR reference + stats) with `XrCaptureTool` in the core framework and `xr_*`
  helpers in `playmode/lib.sh`; `XR_CAPTURE` empty = this script; the scene builder adds `CaptureView_Start`.
- `templates/docs/agent/tooling.md` (installed tools, meta-vr `hz-*` routing, XR captures, Meta XR Operator,
  reference code with licenses), copied by `init-project.sh`.
- meta-vr routing: project-setup, unity-verify, vr-hands, vr-locomotion, vr-ui, level-design, art-pipeline,
  performance, quest-standalone, release, game-concept, xr-docs-research, `vr-code-reviewer` and `qa-tester` name the
  `hz-*` skill (Core SDK, Interaction SDK, Simulator, Perfetto/simpleperf, vr-debug, Platform SDK, store submit,
  placement, FBX import, code review, immersive design) at the step that needs it.
- `boat-physics` moved to `extras/` (opt-in per game). Removed hard-coded versions and game-specific wording from
  docs research, shader rules, lint and docs check.

## 0.1.0 — 2026-12-10

First extraction from a Unity 6 VR game (PC VR over Meta Horizon Link):
- Skills: game-feature, game-design-docs, unity-authoring, unity-verify (verify.sh), pcvr-link, xr-docs-research, handoff.
- Agents: vr-code-reviewer, quick-task.
- Hooks: session context + handoff, edit guards (meta/generated files, scenes, checkers), scene/git shell guard,
  lint after edit, token-based compaction reminder, PreCompact state, verify gate on Stop.
- Tools: lint (C#/shader/asmdef/.meta/XR shader allowlist), docs integrity check, asmdef module generator, Editor
  watchdog, machine role, Play mode script helpers.
- Plugin dependencies: unity + context7 (claude-plugins-official), meta-vr (meta-vr); settings template registers
  the marketplaces; SessionStart lists missing tools (unity, jq, python3, git).
- Skills `boat-physics` and `vr-hands` with research references (`reference.md`: formulas, Meta ISDK facts,
  open-source repos and licenses, acceptance numbers); reviewer checks physics in `FixedUpdate` and closed-system drives.
- Agent `physics-engineer` (model fable) owns all physics; `boat-physics` / `vr-hands` run on Fable and tell other
  models to delegate; `game-feature` routes physics parts to it.
- Skill `vr-graphics-settings` (presets, Live/Reallocating classification, dynamic resolution via renderViewportScale,
  read-only Link refresh rate, world-space panel sizes, per-machine JSON) with `reference.md`.
- Templates: project profile, path-scoped rules, CLAUDE.md, workflow and handoff docs, permissions; `init-project.sh`.
