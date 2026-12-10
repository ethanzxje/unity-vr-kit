# <GAME_NAME> — design docs

Source of truth for what the game is. Agents read only the file the task needs (table below); the newest row of the
decision log wins over older text it supersedes. English; conclusion first; numbers with units.

## Which file to read when

| Task | Read |
|---|---|
| What is the game, who is it for, what is in / out of scope | `01-concept.md` |
| A mechanic, control, interaction, progression or tuning number | `02-gameplay.md` |
| A level, chapter, mission, narrative beat, content count | `03-content.md` |
| Anything visible: style, palette, models, lighting, VFX | `04-art-direction.md` |
| Sound, music, voice, haptics | `05-audio.md` |
| Menus, HUD, onboarding, text, accessibility, localization | `06-ui-ux.md` |
| Camera, locomotion, speeds, fades, anything that can make players sick | `07-comfort.md` (always on) |
| Code structure, modules, events, scenes, save data | `08-architecture.md` (always on for code) |
| Frame, draw call, memory, size budgets per target | `09-performance.md` (always on) |
| What to do next, phase gates | `10-roadmap.md` |
| Unresolved questions, risks, spikes | `11-open-questions.md` |
| Sources for figures and third-party code/assets | `12-references.md` |
| Every asset, its source, license and status | `13-assets-list.md` |
| Known bugs and their severity | `14-bugs.md` |
| Playtest sessions and findings | `../playtests/` |
| Release checklist, QA plan, store submission | `../release/` |

## Decision log

| Date | Decision | Why | Files |
|---|---|---|---|
| YYYY-MM-DD | Example: target PC VR over Link first, Quest standalone later | perf headroom for the prototype | `01-concept.md`, `.claude/project.env` |
