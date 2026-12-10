---
name: game-design-docs
model: inherit
effort: medium
description: Create and maintain the game's design docs (GDD set from the kit templates — concept, gameplay, content, art, audio, UI/UX, comfort, architecture, performance budgets, roadmap with phase gates, open questions, references, assets list, bugs; paths in .claude/project.env). Use to write each phase's design docs from the approved concept (Foundation: world, comfort, architecture, budgets; Gameplay: mechanics; Story and content: chapters, UI), BEFORE any feature or roadmap item to read the right requirements, and AFTER it to tick the roadmap with evidence, log decisions and keep docs in sync with the code, e.g. "write the GDD", "what does the design say about X", "update the docs", "log this decision".
when_to_use: write GDD, design document, game design, requirements, new feature, next roadmap item, current phase, update docs, log a decision, open question, tick roadmap
---

# Design docs (GDD) — create, read, keep in sync

`<KEY>` = value in `.claude/project.env` (the project profile). Source of truth: the docs indexed in `<DOCS_INDEX>`
(table "Which file to read when" + decision log). The newest decision log row wins over older text it supersedes.
Templates: `${CLAUDE_PLUGIN_ROOT}/templates/docs/game/` (init-project.sh copies the missing ones).

## A. Create the GDD (phase by phase, from the approved concept)

1. Copy any missing template (never overwrite an existing doc); keep the file names the profile points to.
2. Write each doc when its phase needs it (skill `game-pipeline`), the rest stays an outline. Each doc feeds the next:

| Phase | Doc | Must contain before that phase's gate |
|---|---|---|
| Foundation | `<ART_DOC>` | world look: style, palette, sky/cloud/water/light mood per time of day, asset specs per target, visual eval views |
| Foundation | `<COMFORT_DOC>` | limits table filled (speed, turn, fade, vignette, UI distance), comfort rating aimed for |
| Foundation | `<GAMEPLAY_DOC>` (core action section only) | the core action (e.g. rowing): rules, numbers + units, feel targets, feedback, test seam |
| Foundation | `<ARCH_DOC>` | modules + events, scenes, save data, test seams (start from the scaffolded Core) |
| Foundation | `<PERF_DOC>` | per-target frame budget (1000 / REFRESH_HZ ms) split per element (sky, clouds, water, shadows, core action physics), draw calls, tris, memory |
| Foundation | `<AUDIO_DOC>` | direction, mix buses, spatializer choice, ambience and core-action sounds |
| Gameplay | `<GAMEPLAY_DOC>` (rest) | core loop flow, each mechanic with rules, numbers, feedback, fail states, the fun hypothesis |
| Story and content | `<CONTENT_DOC>` | story premise, characters, chapter/level list with beats, goals and lengths |
| Story and content | `<UI_DOC>` | panels, onboarding plan, accessibility options, languages |

3. Every behavior that matters gets a number with a unit and a reason. Unknown → a `- [ ]` question in
   `<OPEN_QUESTIONS>` with a recommended value ("starting point"), never a silent guess.
4. Budgets and platform facts come from measurement or cited sources (skill `xr-docs-research`, `<REFERENCES_DOC>`).
5. Run the `design-reviewer` agent on the GDD (give it the file list, not your conclusions). Fix every BLOCKING and
   SHOULD FIX or record why not in the decision log. Repeat until no BLOCKING is left.
6. Write the phase's open items in `<ROADMAP>` from the doc (one line per element, mechanic, chapter, level, play session).

## B. Before a task

1. `<ROADMAP>` → `**Current phase: N**` → first `- [ ]` of that phase (unless the user names another item).
2. Read only the section the item points to (index table) plus the always-on docs: `<COMFORT_DOC>`, `<ARCH_DOC>`
   (code), `<PERF_DOC>`. A doc marked superseded binds only where the decision log says so.
3. Item of a later phase while the current gate is open → tell the user (skill `game-pipeline`).
4. Docs silent or contradictory → `<OPEN_QUESTIONS>` with a recommendation; ask the user only if it blocks the item.
5. Write down the acceptance numbers you will test before writing code (skill `game-feature`).

## C. After a task

- Tick `- [x]` with evidence on the same line: test names, `<CAPTURES_DIR>/…`, `<PLAYTESTS_DIR>/…`, commit.
- Needs another machine or the user → stay `- [ ]` + `PENDING Windows|Quest|User` + the evidence so far
  (`docs_check.py` DC001 rejects a ticked line with PENDING).
- Design change → topic doc **and** a decision log row (YYYY-MM-DD, decision, why, files).
- Question answered → `- [x]` with the answer in `<OPEN_QUESTIONS>`, log it, update the affected docs.
- Bug found → row in `<BUGS>` with severity; asset added → row in `<ASSETS_LIST>` with source, license, status.
- Code and docs disagree → the doc is the requirement unless a decision says otherwise; report the drift.

## Writing

English; conclusion first; numbers with units; tables for multi-attribute data; mermaid for flows; short sections an
agent can read alone. Web figures need a source link with date in `<REFERENCES_DOC>`. Do not edit shared external
docs (Claude Docs, Google Docs) unless the user asks.

## Rules

- Docs describe the game we are making, not every idea: cut ideas go to the concept's "could" column or the
  decision log, not into the topic docs.
- Never tick without evidence; never loosen a number to make a test pass — change the doc first with a decision row.
- Keep `<DOCS_INDEX>` current when a doc is added, renamed or superseded.
