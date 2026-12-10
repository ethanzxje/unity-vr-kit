# Gameplay

Every behavior that matters has a number (with unit) — those numbers become the acceptance tests.

## Core loop in detail

<mermaid flowchart of the loop and its fail/retry paths>

## Mechanics

One section per mechanic:

### <Mechanic name>

- Player action and the input that triggers it (controller / hand), see Controls
- Rules: <what happens, in order>
- Numbers: | Parameter | Value | Unit | Why / source |
- Feedback: visual / audio / haptic (feedback matrix below)
- Fail states and recovery
- Test seam: how a scenario drives it without a headset (e.g. `Simulate<Action>(...)`)

## Controls and interactions

| Action | Controllers | Hands (if supported) | Notes (dominant hand, seated) |
|---|---|---|---|

## Progression and economy

<unlocks, difficulty curve, rewards; tables of values>

## Feedback matrix (game feel)

| Player action / event | Visual | Audio | Haptic (amp, ms) | Status |
|---|---|---|---|---|

## Tuning table

Values that will be tuned in playtests live here (and in data assets), with the current value and the reason.
