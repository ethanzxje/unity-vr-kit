---
name: game-pipeline
model: inherit
effort: medium
description: Run the whole production of a Unity VR game up to a complete first version — phases Concept → Foundation (world, graphics, sky, clouds, water, core action and feel) → Gameplay → Story and content → Polish (game v1 complete), with optional Release and Live phases at the end. Each phase closes with a gate review (automatic checks + the user's OK). Knows which skill and agent does each step, where the game stands (tools/pipeline/status.py) and what to do next. Use when starting a new game, when asked "what's next", "continue the game", "where are we", "make the whole game", "is the foundation done", "is the game complete", or to pass a phase gate.
when_to_use: make a game, new game, from scratch, whole game, what's next, continue, where are we, phase, gate, milestone, foundation, base of the game, complete game, finish the game
---

# Game production pipeline (idea → complete game v1)

`<KEY>` = value in `.claude/project.env` (the project profile). State lives in files, never in memory:
`<ROADMAP>` (phases, items, gates), `<OPEN_QUESTIONS>`, `<BUGS>`, `<ASSETS_LIST>`, `<PLAYTESTS_DIR>`, `<HANDOFF>`.

```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/tools/pipeline/status.py"          # where we are
python3 -I "${CLAUDE_PLUGIN_ROOT}/tools/pipeline/status.py" --gate   # automatic checks of the current gate
```

## Start

- **No repo setup yet** (no `.claude/project.env`): run `"${CLAUDE_PLUGIN_ROOT}/scripts/init-project.sh"` (copies
  the profile, rules, CLAUDE.md, the design-doc templates and the roadmap; never overwrites), then Phase 0.
- **No Unity project yet**: fine — Phase 0 is documents; `project-setup` creates the project at the start of Phase 1.
- **Existing game**: run `status.py`, read `<HANDOFF>`, continue the first open item of the current phase.

## Phases (the roadmap template's default order)

The finish line is **Gate 4: game v1 complete** — playable start to end, polished, stable, within budget. Release
and Live are optional and start only when the user asks.

| Phase | Goal | Skills (agents) | Gate checks + user judgment |
|---|---|---|---|
| 0 Concept | the game, its world and mood, the core action, target, v1 scope — short | `game-concept` | concept approved, TARGET/REFRESH_HZ set |
| 1 Foundation | the whole base: project, rig, comfort, core action and its physics/feel, sky, clouds, water/terrain, lighting, sandbox world, base audio, quality tiers, frame rate on target | `project-setup`, `game-design-docs` (`design-reviewer`), `vr-environment`, `level-design`, `vr-locomotion`, `vr-hands`, `audio`, `vr-graphics-settings`, `performance` (`physics-engineer`, `art-reviewer`) | verify, perf measured · the user plays the sandbox: look and feel approved |
| 2 Gameplay | goals, challenges, rewards, progression in the world | `game-design-docs`, `prototype`, `game-feature`, `game-feel`, `playtest` | verify, play session notes · the loop is fun to the user |
| 3 Story and content | story, every chapter/level, onboarding, menus, save — complete playthrough | `game-design-docs`, `level-design`, `vr-ui`, `audio`, `game-feature` (`vr-code-reviewer`) | verify, 0 open S1 · full playthrough |
| 4 Polish | final art and audio, game feel, options, performance on min hardware, bugs | `art-pipeline` (`art-reviewer`), `audio`, `game-feel`, `performance`, `playtest` (`qa-tester`) | verify, 0 S1/S2, assets final, play sessions · **game v1 complete** |
| 5 Release (optional) | ship to the stores in STORES | `release`, `pcvr-link`, `quest-standalone` (`qa-tester`) | release checklist · store approval |
| 6 Live (optional) | patches from player feedback | `release`, `playtest` | — |

Always on, every phase: `unity-verify` (done = `VERIFY OK`), `handoff` at milestones, comfort and performance docs.
The order is a default: the user may reorder, merge or add phases in `<ROADMAP>`; each gate line carries its own
`checks:` list, so the tools follow the roadmap, not this table.

## Why Foundation comes before gameplay and story

The world and the core action are what the player feels every second in VR; gameplay and story are built on top of
them. Foundation therefore ends with the user physically trying the sandbox. Risk to manage: polishing visuals
before the game is fun — so Foundation stops at the art-direction look and the budget, not at final assets (those
are Phase 4), and Gameplay starts as soon as the sandbox is approved.

## The loop inside a phase

1. `status.py` → first open item of the current phase (or the user's request if they name one).
2. Pick the skill from the table; it brings its own steps and acceptance numbers. One item at a time.
3. Item done → tick it with evidence on the same line (skill `game-design-docs`, "After").
4. Item needs another machine or the user → leave `- [ ]`, write `PENDING Windows|Quest|User` + evidence so far,
   continue with the next item that does not depend on it; list what you need from the user in the reply.
5. Milestone (item verified, research concluded) → skill `handoff`.

## Gate review (closing a phase)

1. `status.py --gate` must print `GATE READY` (the checks on the gate line). Fix FAILs; never tick to pass.
2. Judgment criteria on the gate line — evidence for each: play-session notes, reviewer reports (`design-reviewer`,
   `art-reviewer`, `vr-code-reviewer`), XR captures, measurements.
3. Phase ≥ 3: `vr-code-reviewer` on the code changed in the phase and `qa-tester` for a regression pass.
4. Present to the user: planned vs done, evidence per criterion, open risks, what the next phase does. The user
   decides; a gate is never passed by the agent alone.
5. Passed → gate line `passed YYYY-MM-DD` + evidence paths, raise `**Current phase: N**`, decision log row, write the
   next phase's open items from the docs (one line per mechanic, chapter, level), `handoff`.
6. Not passed → the missing work becomes items of the same phase. A mechanic or look that does not work → change
   or cut it; that is the user's call with your recommendation.

## Scope control

- New idea mid-production → check it against the pillars in `<CONCEPT_DOC>`; fits → add it to the v1 scope table or
  "later", and to a later phase; never slip it into the current item silently.
- Behind plan → propose cuts from "later / could" first; v1 must-haves change only with the user.
- From Phase 4 on: feature freeze — content, polish, performance and bug fixes; new features need the user's OK.

## Rules

- Files are the memory: decisions → decision log; unanswered questions → `<OPEN_QUESTIONS>` with a recommendation;
  bugs → `<BUGS>` with severity.
- Ask the user only for decisions that are theirs (concept, look and feel approval, scope cuts, gate passes,
  spending credits, play sessions with people, anything about stores); otherwise act on the docs and report.
- Do not start later-phase work while a gate is open, except spikes the gate needs.
- Store topics stay out until the user starts the Release phase; then requirements are verified on the official
  pages at that time (skill `release`), never from memory.
- Report at the end of a session: phase, items done (evidence), what is pending and on whom, next step.
