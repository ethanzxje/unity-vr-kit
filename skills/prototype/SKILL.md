---
name: prototype
model: inherit
effort: high
description: Fast, timeboxed tries of a mechanic or the core loop in a Unity VR game — greybox the gameplay inside the Foundation sandbox world, run risk spikes, prove or refute the fun hypothesis with a play session, then present keep / change / cut to the user with evidence and write the next roadmap items from what was learned. Used mainly in the Gameplay phase (and for core-action feel spikes in Foundation). Use e.g. "prototype this mechanic", "try the core loop", "greybox the first challenge", "is the game fun", "spike the risky tech".
when_to_use: prototype, vertical slice, greybox, blockout, proof of concept, fun test, spike, risk spike, try a mechanic, keep or cut, pivot
---

# Prototype (fast tries of mechanics and the core loop)

`<KEY>` = value in `.claude/project.env` (the project profile). Input: the fun hypothesis in `<GAMEPLAY_DOC>`, the
mechanic or loop to try, the risks in `<OPEN_QUESTIONS>`, and the Foundation sandbox (the real world, sky, water and
core action are already built — the try happens there, only the new gameplay parts are greybox). Output: a playable
try, play-session evidence, a keep / change / cut decision, the next roadmap items. Pipeline: skill `game-pipeline`.

## Plan (before any code)

1. One page in the reply or a todo list: the try (the mechanic or the 30 s and 5 min loops, start → goal → end, inside the sandbox), what
   is greybox, what must already feel right (core interaction, locomotion, comfort), the spikes, the playtest date.
2. **Timebox** each part (agent sessions or days) and agree it with the user; over the timebox → stop and report,
   do not polish.
3. Write the try's acceptance numbers from the GDD (they become tests and scenario checks).

## Build

| Part | How | Quality bar |
|---|---|---|
| Core mechanic logic | skill `game-feature`: plain C# test-first, thin MonoBehaviour, test seam | production quality — it usually survives |
| Interactions, locomotion | skills `vr-locomotion`, `vr-hands` (physics via `physics-engineer`) | must feel right: it is what the test measures |
| Level | the Foundation sandbox world; new gameplay pieces (obstacles, targets, pickups) as greybox by builder (skill `level-design`) | throwaway pieces, real dimensions |
| UI | the minimum: start, pause/recenter, end (skill `vr-ui`) | functional |
| Feedback | placeholder sound + haptic per core action (skill `game-feel` matrix) | present, not final |
| Telemetry | raise `TelemetryEvent`s for every loop step (start, success, fail, retry, quit) | complete for the loop |

- Greybox uses builders and Unity primitives (ProBuilder only with the user's OK — it is a package). Mark every
  stand-in in `<ASSETS_LIST>` as `greybox`.
- A full-loop scenario script (skill `unity-verify` §2) drives the try start → end through the test seams and
  prints PASS/FAIL per acceptance number; it joins `<SCENARIOS>`.
- Code may be throwaway only where the plan says so; it still passes `verify.sh` and the reviewer. List in the
  decision log what gets rewritten later and why.

## Spikes

Each risk from `<OPEN_QUESTIONS>` gets the smallest experiment that answers it (in `<SCRATCH_ROOT>/` unless it is
part of the try): question → setup → measured result → decision log row → delete the scratch. Performance spikes
measure on the target (skills `performance`, `pcvr-link`, `quest-standalone`), never in the Editor alone.

## Prove it

1. `verify.sh --playmode` green, full-loop scenario `SCENARIO OK`, XR captures of the try.
2. Performance headroom of the try on the target: GPU and CPU ms vs the frame budget in `<PERF_DOC>` (a try
   that already uses the whole budget is a risk to report).
3. Playtest round 1 (skill `playtest`): fresh players if possible, the fun hypothesis questions, the comfort survey,
   telemetry. The agent's own scripted runs are evidence of function, never of fun.

## Decide (the user's call)

Present: the hypothesis, the signals with numbers vs the thresholds, comfort results, spike results, performance
headroom, what it cost vs the timebox, and a recommendation:

| Outcome | When | Next |
|---|---|---|
| Keep | signals meet the thresholds, no comfort blocker, budget headroom | implement properly (`game-feature`), Gameplay gate when the loop is complete |
| Iterate | close: one or two clear fixes | one more timeboxed loop + playtest |
| Change / pivot | the mechanic is not fun but something nearby was | update the gameplay doc (or the concept, skill `game-concept`), new try |
| Cut | no signal after iterations | decision log; remove the code and its roadmap lines |

On Keep: write the roadmap items to build it properly (one per mechanic, with what the try taught),
update scope and budgets in the docs, then skill `game-pipeline` for the gate review.

## Rules

- The try answers the hypothesis; anything that does not help answer it waits for its phase.
- Never present scripted or agent runs as player enjoyment; fun needs people (`[User]` items).
- Comfort rules hold in greybox too (fades, no forced camera motion).
- Report honestly when the hypothesis fails — a cut or changed mechanic is a good outcome of a prototype.
