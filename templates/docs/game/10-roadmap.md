# Roadmap

**Current phase: 0**

How to read this file (parsed by the kit's `tools/pipeline/status.py` and `docs_check.py` — keep the shapes):
- One `## Phase N — Name` section per phase; items are `- [ ]` / `- [x]` lines; each phase ends with one
  `**Gate N:**` line. The line `**Current phase: N**` above is the phase agents work on. A phase whose name ends in
  `(optional)` is done only when the user asks for it.
- The gate line lists its automatic checks after `checks:` (`status.py --gate` runs them): `items` (every item
  ticked), `concept-approved`, `target-set`, `verify` (last verify.sh passed on the current code), `perf-measured`
  (a row in the performance doc's measurements table), `playtest` (session notes exist), `no-s1`, `no-s2` (no open
  bugs of that severity), `assets-final`, `release-checklist`. Everything else on the gate line is judged by the
  user with the evidence (skill `game-pipeline`). Phases can be reordered, added or dropped: the checks go with them.
- Tags at the start of an item: `[Windows]` needs the Link PC (skill `pcvr-link`), `[Quest]` needs a headset in
  standalone (skill `quest-standalone`), `[User]` needs the user (a decision, a play session, a sign-in). Done on the
  wrong machine → leave `- [ ]` and write `PENDING Windows` / `PENDING Quest` / `PENDING User` with the evidence so far.
- Tick `- [x]` only with evidence on the same line: test names, `docs/captures/…`, `docs/playtests/…`, a commit.
- A gate is passed when its checks pass and the user accepts the rest: write `passed YYYY-MM-DD` and the evidence
  paths on the gate line, then raise "Current phase".

## Phase 0 — Concept

Goal: agree on what game we make, the world it happens in and how it should feel — short; story and detailed
gameplay come later. Skill `game-concept`.

- [ ] [User] Pitch, 3 design pillars, the world and the mood, target player and play posture in `docs/game/01-concept.md`
- [ ] The core action the player does most (e.g. rowing, climbing, throwing) and why it is good in VR
- [ ] [User] Target platform and refresh rate set in `.claude/project.env` (TARGET, REFRESH_HZ; STORES stays `none` until release is wanted)
- [ ] Scope of the first complete version (v1): rough content size and what is left for later
- [ ] [User] Concept approved by the user (decision log row)

**Gate 0:** concept approved; world, core action, target and v1 scope written · checks: items, concept-approved, target-set · open

## Phase 1 — Foundation (world and core feel)

Goal: the whole base of the game — the player stands or sits in the real world of the game, it looks like the art
direction, the core action feels right, and it holds the frame rate. No story or goals yet. Skills `project-setup`,
`game-design-docs`, `vr-environment`, `level-design`, `vr-locomotion`, `vr-hands`, `audio`, `performance`.

- [ ] Foundation docs: art direction (world look), comfort limits, architecture, performance budgets per element
- [ ] Unity project set up (skill `project-setup`): packages, XR, render pipeline, core framework, scene builder, `VERIFY OK`
- [ ] Player rig, comfort basics (fade, recenter, pause on focus loss) and locomotion
- [ ] Core action with its physics and feel tuned by numbers (e.g. rowing: skill `boat-physics` from the kit extras)
- [ ] Sky, sun and time of day (skill `vr-environment`)
- [ ] Clouds, fog / atmosphere and the horizon (skill `vr-environment`)
- [ ] Water / terrain / ground of the world (skill `vr-environment`; physics parity when the core action uses it)
- [ ] (water refinement, one line each when the feel check asks for it: oar ripples + wake, shore foam, LOD to the horizon, FFT ocean — `vr-environment` water-advanced.md)
- [ ] Sandbox world scene: the main space of the game in base art, lit (skill `level-design`)
- [ ] Base audio: ambience and the core action's sounds and haptics (skill `audio`)
- [ ] Graphics quality tiers for the world (skill `vr-graphics-settings`)
- [ ] [Windows] or [Quest] Sandbox holds REFRESH_HZ on the target; GPU ms per element in the performance doc
- [ ] [User] Feel check: the user plays the sandbox; look and core action approved or changes listed

**Gate 1 (Foundation):** world looks as the art direction says, core action feels right to the user, budget met · checks: items, verify, perf-measured · open

## Phase 2 — Gameplay

Goal: what the player does in the world and why — goals, challenges, rewards, progression — playable in the
sandbox. Skills `game-design-docs` (gameplay doc), `prototype` (fast greybox tries of mechanics), `game-feature`,
`playtest`.

- [ ] Gameplay doc: core loop (30 s / 5 min / session), mechanics with numbers, the fun hypothesis
- [ ] Core loop playable in the sandbox (scripted scenario drives it without a headset)
- [ ] Progression and difficulty (one line per mechanic or system, written when the gameplay doc is done)
- [ ] Interactions and feedback for every player action (feedback matrix, skill `game-feel` basics)
- [ ] [User] Play session round 1 (skill `playtest`): fun hypothesis answered, comfort OK
- [ ] [User] Decision logged: keep / change / cut each mechanic

**Gate 2 (Gameplay):** the core loop is fun in the user's play sessions, no comfort blockers · checks: items, verify, playtest · open

## Phase 3 — Story and content (to a complete playthrough)

Goal: the game is complete from start to end: story, every level or chapter, onboarding, menus, save. Content may
still be base art. Skills `game-design-docs` (content doc), `level-design`, `vr-ui`, `audio`, `game-feature`.

- [ ] Content doc: story premise, characters, beats per chapter/level, how the story is told in VR
- [ ] (one line per chapter / level / story beat, written when the content doc is done)
- [ ] Main menu, pause, settings (comfort, graphics, audio), save/load and checkpoints
- [ ] Onboarding teaches the core action and the loop without text walls
- [ ] Ending and credits
- [ ] Full playthrough scenario (scripted) passes start to end

**Gate 3 (Complete playthrough):** playable start to end with story and all content, 0 open S1 bugs · checks: items, verify, no-s1 · open

## Phase 4 — Polish (game v1 complete)

Goal: the first complete version — final art and audio, game feel, stable, within budget. This is the finish line
of the game; release is a separate, optional phase. Skills `art-pipeline`, `audio`, `game-feel`, `performance`,
`playtest`, `vr-ui`.

- [ ] Every asset in `docs/game/13-assets-list.md` is `final` (license recorded)
- [ ] Game feel pass: every player action has visual + audio + haptic feedback (feedback matrix)
- [ ] Comfort and accessibility options from the UI/UX and comfort docs
- [ ] Player-facing text in string tables (languages as the UI/UX doc says)
- [ ] [Windows] or [Quest] Performance at budget on the minimum target hardware, every level, 0 GC per frame
- [ ] [User] Play session round 2+ with fresh players: findings fixed or logged
- [ ] Bug pass: 0 open S1/S2; S3/S4 triaged

**Gate 4 (Game v1 complete):** complete, polished, stable and within budget on the target · checks: items, verify, no-s1, no-s2, assets-final, playtest · open

## Phase 5 — Release (optional)

Done only when the user decides to ship: set STORES in the profile first. Skill `release` (store checks verified on
the official pages at that time, never from memory).

- [ ] Store requirements for every store in STORES verified on the official pages; self-check passes
- [ ] Release candidate build; QA full pass on every target; 0 open S1/S2
- [ ] Store page, rating questionnaire, privacy policy
- [ ] [User] Submission; review feedback answered

**Gate 5 (Release):** approved by every store in STORES · checks: items, no-s1, no-s2, release-checklist · open

## Phase 6 — Live (optional)

- [ ] Feedback and crash triage loop (bugs file)
- [ ] Patch plan from player feedback

**Gate 6:** — (ongoing) · checks: items · open
