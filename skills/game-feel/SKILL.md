---
name: game-feel
model: inherit
effort: medium
description: Make a Unity VR game feel good to play ("juice") without breaking comfort — a feedback matrix where every player action and game event gets visual + audio + haptic feedback, timing (anticipation, impact, follow-through), impact emphasis that never moves the camera, haptic design (amplitude, duration, frequency), budgeted particles, UI motion, reward moments and sound layering, implemented as event-channel listeners and tuned in playtests. Use in the polish phase or when something feels flat, e.g. "grabbing feels dead", "hits have no impact", "add juice", "the reward moment is underwhelming", "polish pass on level 1".
when_to_use: game feel, juice, polish, feedback, impact, hit feedback, haptics design, particles, reward, satisfying, feels flat, feels floaty, polish pass
---

# Game feel in VR (feedback without discomfort)

`<KEY>` = value in `.claude/project.env` (the project profile). The feedback matrix lives in `<GAMEPLAY_DOC>`;
comfort limits in `<COMFORT_DOC>` (blocking); budgets in `<PERF_DOC>`. Sounds: skill `audio`; hand haptics from
physics contact: `vr-hands`; code through `game-feature`. Basics with each mechanic in Gameplay, main pass in Polish (skill `game-pipeline`).

## Feedback matrix

One row per player action or game event, from the mechanics in `<GAMEPLAY_DOC>`:

| Action / event | Anticipation | Impact (visual · audio · haptic) | Follow-through | Status |
|---|---|---|---|---|
| e.g. grab object | hover highlight, soft tick | snap pose · grab sound · 0.3 amp 20 ms (starting point) | weight via joint lag | todo |

Every row needs all three channels at impact (an exception is written in the row with the reason). Rows are tuned
values, not prose: amplitude 0–1, durations in ms, particle counts, sound IDs.

## Techniques (VR-safe)

| Want | Do | Never (comfort) |
|---|---|---|
| Impact | brief flash/emissive pulse on the object, particles at the contact, layered sound (transient + body + tail), strong short haptic | camera shake, view punch, FOV kick |
| Weight | slower follow on heavy objects (joint settings with `vr-hands`), deeper sound, longer low-frequency haptic | slowing the player's head or hands visually |
| Hit-stop | freeze or slow the hit object/enemy and its particles for a few frames | time-scale changes that stall head tracking or the rig |
| Reward | sound sting + light/particle burst at the object, diegetic change in the world, haptic pattern | full-screen flashes, head-locked banners |
| Readiness | idle animation, glow, sound loop on interactables | arrows pinned to the view |
| UI motion | ease in/out 100–250 ms (starting point), button depress on poke | panels flying at the face |

Haptics (Meta Haptics SDK when installed: `HapticClip` assets from Meta Haptics Studio played by `HapticClipPlayer`
with `amplitude` 0–1 and `frequencyShift` −1…1 — Meta "Haptics SDK integrate" page; otherwise the project's controller
haptics through `<INPUT_GATEWAY>`). Cache players/clips; one haptic per controller per event, priority for the
strongest.

## Steps

1. List every action and event from `<GAMEPLAY_DOC>` into the matrix (status `todo`); mark the core-loop actions —
   they get polished first.
2. For each row: write the values, then implement as **feedback listeners** on the existing event channels (a
   `FeedbackPlayer` per feature or one data-driven `FeedbackBank` ScriptableObject). Game logic does not change;
   if an event is missing, add the event channel, not a direct call.
3. Particles and effects within the `<PERF_DOC>` budget (max live particles, overdraw); pooled, prewarmed during a
   fade so the first use does not hitch (shader warm-up).
4. Scenario fires every event once: each listener plays (pool counters, haptic call count via the seam), 0 GC.
5. Headset pass (`pcvr-link` / `quest-standalone`), then `playtest`: players rate feel per core action; tune values
   in the data asset, write final values back into the matrix.

## Rules

- Comfort rules in `<COMFORT_DOC>` override any juice. No effect moves, rotates or scales the camera or rig.
- Feedback code has no gameplay authority: removing every listener must leave the game playable.
- Zero allocations per event (no `Instantiate` per hit, no new particle systems, no string building).
- Bright flashes: no full-view flashes; follow `<UI_DOC>` accessibility options (reduce effects, haptics strength).

## Acceptance

| Check | Pass |
|---|---|
| Matrix | every row has visual + audio + haptic values (or a written exception); status `final` by the Polish gate |
| Wiring | scenario fires every event; every listener responds; missing ones are FAIL lines |
| Comfort | rig/camera pose unchanged by any feedback (sampled per frame in the scenario) |
| Cost | 0 B GC per frame; particle count and GPU ms within `<PERF_DOC>` at the heaviest moment |
| Players | playtest rating of core actions meets the target in `<GAMEPLAY_DOC>` (e.g. median ≥ 4/5) |
| Options | "reduce effects" and haptics strength settings scale every row |
