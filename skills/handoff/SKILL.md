---
name: handoff
model: inherit
effort: low
description: Save the session state to the handoff file (HANDOFF in .claude/project.env) so the next session — on this machine or the other one (Mac ↔ Windows) — continues without re-reading everything. Use before /compact, before ending a session, when the strategic-compact hook reminds you, and before switching machines.
when_to_use: handoff, save session, before compact, end of session, switch machine, continue on Windows, continue on Mac
---

# Handoff (session memory)

Idea from ECC's session-persistence hooks, adapted: the file is **tracked in git** so the other machine gets it with
the next pull. One file, overwritten each time — history lives in git, not in the file.

1. Collect facts, do not re-derive them: `python3 -I "${CLAUDE_PLUGIN_ROOT}/tools/pipeline/status.py" --brief`, current roadmap item (`<ROADMAP>`), its acceptance numbers,
   files changed (`git status --short`), the last `verify.sh` result (pass/fail + date), open decisions and the user's
   answers this session, what is blocked and on what.
2. Overwrite `<HANDOFF>` with exactly this shape (≤ 40 lines; the SessionStart hook prints the first 30
   lines from the first `## `):

```markdown
# Handoff

Updated: YYYY-MM-DD · machine: mac|windows (+quest on adb) · branch: <branch>

## Now
- Phase: <N — name> (gate: open | ready for review)
- Item: <roadmap line, short> — acceptance: <numbers>
- State: <done / in progress: what is half-done>
- Last verify: VERIFY OK <date> | FAIL <what failed>

## Next
1. <first concrete step, with file/command>
2. …

## Needs the other machine
- <e.g. Windows: XR capture of Intro over Link, frame timing> (omit section if none)

## Open decisions
- <question> — waiting for the user | decided: <answer>
```

3. Do not paste logs, diffs or file dumps — point to paths (`docs/captures/...`).
4. Do not commit unless the user asked; say in the reply that the handoff was written.
