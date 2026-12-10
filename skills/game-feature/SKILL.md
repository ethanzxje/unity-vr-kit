---
name: game-feature
model: inherit
effort: high
description: End-to-end loop for one roadmap item, gameplay feature or bug fix of a Unity VR game — read the design, plan, write plain C# logic test-first, thin MonoBehaviour + event channels, scenes/assets by builder, verify in Unity, fresh-context review, update docs, handoff. Use for any task that adds or changes game code, e.g. "do the next roadmap item", "implement the inventory", "add the hint system", "fix bug B12".
when_to_use: implement feature, next roadmap item, add system, gameplay, mechanic, fix bug, continue the roadmap
---

# Implementing a feature (plan → test → implement → review → verify → remember)

`<KEY>` = value in `.claude/project.env` (the project profile).

Done = design traced → tests green → `verify.sh` prints `VERIFY OK` → review clean → docs updated. The Stop hook
blocks finishing while C#/shader/asmdef changes are unverified.

Where this sits: one item inside a phase of skill `game-pipeline`. Specialist skills bring their own rules and
acceptance numbers — load the one the item needs: `vr-locomotion`, `vr-hands`, `vr-ui`, `audio`, `game-feel`,
`level-design`, `vr-graphics-settings`, `performance`.

## 1. Plan (skill `game-design-docs`)

- Roadmap item → its design section only. Write down the **acceptance numbers** you will test. No number and the
  behavior matters → open question in `<OPEN_QUESTIONS>` with a recommended value; do not invent one silently.
- Unsure about a Unity/Meta API → skill `xr-docs-research`, and grep `Library/PackageCache/` before writing code.
- Plan in the reply or a todo list: files per module, event channels, data assets, builder changes, tests, the test
  seam for headset-only input, and what needs the Windows machine ([Windows], skill `pcvr-link`).
- Physics in the item (hands, grabbing, joints, vehicles, floating, throwing, physics settings) → delegate that part
  to the `physics-engineer` agent (Fable) with the acceptance numbers and files; integrate and review its result.
- Bug fix (row in `<BUGS>`): reproduce it first as a failing test or scenario check, then fix; the row gets the
  commit and the test name, status `fixed`.
- From the Polish phase on: feature freeze (skill `game-pipeline`): new features need the user's OK.

## 2. Test, then logic

1. Module exists? Else `python3 -I ${CLAUDE_PLUGIN_ROOT}/tools/unity/new_module.py <Module> --refs Core`.
2. EditMode tests from the acceptance numbers (`.claude/rules/tests.md`), then the plain C# class until green:
   `"${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh" --filter <TestClass>`.
3. Logic takes inputs as parameters (delta time, hand velocity, water height) — no `Time`, `Input` or scene access.

## 3. Unity bridge

- Thin `MonoBehaviour`s (`.claude/rules/csharp.md`); cross-system talk through event channel assets.
- A public test seam for headset-only input (e.g. `SimulateStroke(...)`), unused by gameplay.
- Scenes/prefabs/data/materials via skill `unity-authoring` (builders) — never YAML by hand.

## 4. Verify (skill `unity-verify`)

`verify.sh` (+ `--playmode`), then a scripted Play mode run that drives the seam and checks the numbers; XR captures
for anything visible (`capture-xr.sh`, skill `unity-verify` §3; open the `.xr.png` images). Visual changes: the visual eval in
`<WORKFLOW_DOC>`. Max 3 attempts at the same failure, then stop and report with evidence.

## 5. Review

`vr-code-reviewer` subagent on the diff (give it the scope, not your conclusions). Fix every BLOCKING and SHOULD FIX
or explain why not.

## 6. Close out

- Tick the roadmap line with evidence (test names, capture paths); design change → topic file + decision log;
  new player action → a row in the feedback matrix (`<GAMEPLAY_DOC>`, skill `game-feel`); new asset → `<ASSETS_LIST>`.
- [Windows] criteria (frame timing, what the headset shows) stay `PENDING Windows` until measured with `pcvr-link`.
- Skill `handoff` at the milestone. Report what changed, the `VERIFY OK` line / numbers, what is left. Commit only
  when asked.

## Never

Weaken tests, stub logic to pass, tick without evidence, claim numbers you did not measure; install packages/tools or
change app identity without the user's OK; move the camera rig, skip fades or exceed comfort limits "temporarily".
