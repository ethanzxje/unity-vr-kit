---
paths:
  - "Assets/**/Tests/**"
---

# Test rules

- EditMode first: every piece of logic (movement math, puzzle/quest state, save/load, timers, comfort limits) gets EditMode
  tests in `<CODE_ROOT>/Tests/EditMode/<Module>/`, namespace `<NAMESPACE>.<Module>.Tests` (values: `.claude/project.env`), class `<Subject>Tests`.
  PlayMode tests only for things that need the engine loop (physics, scenes, coroutines).
- Write the test from the design doc's numbers (e.g. a speed cap in the locomotion design section) — cite the section in a comment, so a
  failing test points at the requirement, not at the implementation.
- Name: `Method_Condition_ExpectedResult`. Arrange / Act / Assert. One behavior per test. No randomness without a
  fixed seed; no wall-clock time (inject time/delta).
- Clean up: `ScriptableObject.CreateInstance` / `new GameObject` in a test → `Object.DestroyImmediate` in `[TearDown]`.
- Floats: `Assert.AreEqual(expected, actual, delta)` with a stated tolerance.
- Never weaken or delete a failing test to get green; fix the code or, if the requirement changed, update the design
  doc first (and log the decision).
- Run: skill `unity-verify` (`verify.sh [--playmode] [--filter <Name>]`).
