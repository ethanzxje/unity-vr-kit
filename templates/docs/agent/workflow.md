# Agent workflow (unity-vr-kit)

How agents work on this game. The kit (skills, agents, hooks, tools) is the `unity-vr-kit` plugin; everything
specific to this game is in `.claude/project.env`. `<KEY>` below = a value from that file.

## The pipeline

The game moves through phases (Concept → Foundation → Gameplay → Story and content → Polish = game v1 complete; then optional Release → Live), each closed by
a gate review with evidence and the user's OK: skill `game-pipeline`, status from the kit's
`tools/pipeline/status.py` (`--gate` for the file-provable gate checks). Inside a phase, every roadmap item runs
the loop below.

## The loop

`plan → test → implement → review → verify → remember → improve`

| Step | How |
|---|---|
| Plan | skill `game-design-docs` (roadmap item + acceptance numbers); `Plan` agent only for multi-module work |
| Test | EditMode tests first for plain C# logic (`.claude/rules/tests.md`) |
| Implement | skill `game-feature`; scenes/assets by builder (`unity-authoring`) |
| Review | `vr-code-reviewer` on the diff, `design-reviewer` on design docs, `art-reviewer` on captures — fresh context, they get the material, not our conclusion |
| Verify | skill `unity-verify` until `VERIFY OK`; visual work also needs the visual eval below |
| Remember | skill `handoff` → `<HANDOFF>`; durable non-obvious lessons → auto-memory |
| Improve | when a bug slips past the checks, add the guard first (test/lint/probe), then fix; bugs live in `<BUGS>` |

## Machines

Link and PC VR testing need Windows; Quest standalone needs a headset on USB (adb, any OS); authoring can happen on
a Mac. The kit's `tools/machine-role.sh` prints the role (`--link`: Link app on Windows, `--adb`: Quest connected);
the SessionStart hook shows it.

| Work | Mac (author) | Windows (Link host) | Quest on adb (any OS) |
|---|---|---|---|
| C# logic + EditMode tests, builders, docs | yes | yes | — |
| Non-XR captures (fixed cameras), XR Simulator captures | yes | yes | — |
| XR play over Link, frame timing on PC VR | — | yes (only place these count) | — |
| Windows player build | — | yes | — |
| Android build, install, OVR Metrics, standalone frame timing | yes | yes | yes (only place these count) |

- A roadmap item that needs headset evidence is tagged **[Windows]** or **[Quest]** and stays `PENDING Windows` /
  `PENDING Quest` until measured there, with the evidence so far attached. Items that need the user (decisions,
  playtests with people, store accounts) are **[User]** / `PENDING User`.
- Switching machines goes through git: run `handoff`, the user commits/pushes, the other machine pulls. Never copy
  `Library/` between machines; rebuild with the builders.
- Hooks are bash: on Windows run Claude Code with Git for Windows installed (bash, jq, python3 on PATH).

## Strategic compaction

Compact at milestones, not when the window happens to fill.
- Good moments: research finished (conclusion written down), a roadmap item verified + documented, before switching
  from planning to implementation, before switching machines. Never with half-edited files or a failing verify.
- Always run `handoff` first. The `suggest-compact.sh` hook reminds at 160k context tokens, then every 60k
  (`COMPACT_AT_TOKENS` / `COMPACT_EVERY_TOKENS` override). `pre-compact.sh` feeds the summary what must survive.
- Live usage: `/context`. `/clear` between unrelated tasks instead of compacting.

## Context budget

- CLAUDE.md stays short; details live in docs read on demand.
- Skills, rules and hooks whose subject is dropped are deleted, not kept as "legacy": stale descriptions still match
  requests and steer agents to the old design.
- Large output (logs, test runs, searches over many files, docs research) goes to a subagent that returns a summary.
- Keep active MCP servers and plugins to what this game uses (< 10 servers, < 80 tools).

## Delegation contract

A subagent's final message *is* the deliverable — conclusions with paths, numbers and what it could not verify, no
raw logs. The caller treats it as a claim, checks it, and does not re-delegate work that fits in one context.

## Config hygiene

Roughly monthly, or when a decision drops a subject: list skills, rules, hooks, permissions and plugins that no longer
match the game and ask the user before deleting each. Checkers (lint, verify, hooks, `settings.json`,
`project.env`) are edited only with the user's OK — `guard-edit.sh` asks — so an agent fixes the code, not the check.

## Visual eval

A visual change is judged by numbers against a fixed baseline, not by one screenshot. Per changed scene, at fixed views:
1. Baseline captures + stats before, same views after (`<CAPTURES_DIR>/<pass>/{before,after}/`).
2. Numeric checks with thresholds from `<PERF_DOC>` and `<ART_DOC>`: frame time on the Link PC, draw calls/tris,
   shimmer, exposure/horizon checks.
3. Reviewer score from a fresh-context agent that sees only the images and the art rules.
4. Pass when every numeric check passes and the reviewer score does not drop. Report pass/fail per view.

## Output conventions

Scripts print plain text: `== section`, `PASS …` / `FAIL …` per check, final `VERIFY OK` / `VERIFY FAILED`
(scenarios: `SCENARIO OK` / `SCENARIO FAILED`). No icons.
