---
name: playtest
model: inherit
effort: medium
description: Plan, run and synthesize playtests of a Unity VR game — goals from the fun hypothesis or the phase gate, a session script with tasks and no coaching, safety and consent (comfort stop rule, seated option, breaks), observation notes, a short comfort survey and ratings, the local telemetry log summarized by a script, then findings ranked by severity turned into bugs, roadmap items and tuning changes. Also the agent's "bot playtest" (scripted scenarios), which never replaces people. Use for "playtest the prototype", "plan a playtest round", "summarize the playtest notes", "is the core loop fun", "players got sick", "onboarding test".
when_to_use: playtest, play test, user test, fun hypothesis, comfort survey, motion sickness, onboarding test, player feedback, playtest notes, telemetry summary, bot playtest
---

# Playtests

`<KEY>` = value in `.claude/project.env` (the project profile). Notes go to `<PLAYTESTS_DIR>/YYYY-MM-DD-<round>.md`
from the kit template `${CLAUDE_PLUGIN_ROOT}/templates/docs/playtests/session-template.md`. People play; the agent
plans, prepares the build, summarizes and turns findings into work. Running a session with people is `[User]`.

## 1. Goal of the round

| Phase | Question the round answers | Players |
|---|---|---|
| 2 Prototype | the fun hypothesis in `<CONCEPT_DOC>` (its signals and numbers); comfort of locomotion/interactions | 3–5, mixed VR experience (starting point) |
| 3 Production | can players finish each level; where they get lost; onboarding | 3–5 fresh players per round |
| 4 Polish | feel, difficulty curve, comfort options, readability, performance felt | fresh players + 1–2 returning |
| 6 Live | issues from store reviews and support, confirmed in play | as needed |

Write 1–3 questions per round, each with the observable signal and the threshold that answers it (e.g. "4 of 5
players repeat the action unprompted"). No question without a signal.

## 2. Prepare

1. Build: a development build of the current commit on the target (`tools/build/build.sh`, skills `pcvr-link` /
   `quest-standalone`); telemetry on (Core/Telemetry writes JSON lines to `Application.persistentDataPath`).
2. `verify.sh --playmode` is green; the full-playthrough scenario of the slice passes (skill `unity-verify`).
3. Session script in the notes: intro (what we test is the game, not them), tasks ("get to the lighthouse"), never
   how to do them; the facilitator stays silent except for safety; think-aloud is optional.
4. Safety and consent (read aloud, recorded in the notes without names): they can stop any time; seated option;
   clear playspace; break every 15–20 min (starting point); no recording of faces/voices without explicit consent.

## 3. Run (the user facilitates)

- **Comfort stop rule:** any sign of discomfort (sweating, pallor, nausea, "I need a minute") → stop, headset off,
  record time and what was on screen. A comfort stop is an S1 finding until the cause is known.
- Observation table: time, player, what happened, quote, severity guess. Watch for: confusion > 10 s, repeated
  failed actions, reaching for things that are not interactive, looking for UI, leaning/straining, laughter.
- After play: comfort survey + ratings (below), then 3 open questions (best moment, most frustrating, what they'd change).

## 4. Comfort survey and ratings

A short questionnaire **adapted** from the Simulator Sickness Questionnaire (SSQ, Kennedy et al. 1993) — it is not
the validated instrument, so compare rounds with each other, not with published SSQ scores. Before and right after
play, each 0 none / 1 slight / 2 moderate / 3 severe: general discomfort, fatigue, headache, eye strain, sweating,
nausea, difficulty focusing, dizziness (eyes open), vertigo. Report the per-item change after − before and the max.
Ratings 1–5: fun, clarity (knew what to do), control (did what I meant), comfort. Any item reaching 3, or
nausea/dizziness ≥ 2, is a comfort finding.

## 5. Synthesize

1. Telemetry: summarize the JSON-lines logs with a small script in the scratchpad (per player: session length,
   deaths/retries/fails per level, time per level, settings changed, comfort-option use); put only the tables in the
   notes, never raw logs. Players are `P1..Pn` — no names, emails or device serials in the repo.
2. Findings: group observations into findings, each with evidence (how many players, quotes, telemetry numbers) and a
   severity using the `<BUGS>` scale (S1 comfort-breaking or blocker … S4 cosmetic).
3. Answer each round question: confirmed / not confirmed / unclear, with the signal values.
4. Actions:
   - defects → rows in `<BUGS>` (status `open`, repro, evidence = the notes path);
   - missing work → items in `<ROADMAP>` (current phase, or a later one with the user's OK);
   - tuning → change the value in the data asset + `<GAMEPLAY_DOC>` tuning table + a decision log row citing the notes;
   - open design questions → `<OPEN_QUESTIONS>` with a recommendation.
5. Tick the playtest roadmap item with the notes path; in Gameplay → the keep/change/cut input for skill `prototype`.

## Bot playtest (agent, every phase)

Scripted scenarios that play the loop through the test seams (skill `unity-verify` §2): reach every goal, fail and
retry, open every menu, change every setting, idle 5 min. They find crashes, soft-locks, unreachable goals and
regressions; they say nothing about fun, clarity or comfort. Report them as "bot playtest", never as a playtest.

## Rules

- Never coach players during the session; never fill in survey answers or quotes the user did not record.
- One build per round; note the commit and the target in the notes.
- A finding from one player is a hypothesis; from ≥ 2 players (or any comfort stop) it is acted on.
- Do not change the fun hypothesis after the round to fit the results; record the miss and let the user decide.

## Done

Notes file complete (plan, participants P1..Pn, observations, survey table, findings, answers, actions), every
action linked (bug ID, roadmap line, decision log row), roadmap item ticked with the notes path.
