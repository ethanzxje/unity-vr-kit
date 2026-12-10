---
name: game-concept
model: inherit
effort: high
description: Phase 0 of a Unity VR game — turn the user's idea into an approved concept: pitch, "why VR" test, 3 ranked design pillars, the world and its mood, the core action the player does most, a sketch of the core loop, target platform and refresh rate, the scope of the first complete version, and the top risks with the spike that answers each. Drafts first, asks the user only the decisions that are theirs. Use when starting a new game or rethinking one, e.g. "I want to make a VR game about…", "help me find the concept", "what should the game be", "pivot the game", "write the pitch".
when_to_use: new game idea, game concept, pitch, design pillars, world, mood, core action, target platform, scope, pivot
---

# Game concept (Phase 0)

`<KEY>` = value in `.claude/project.env` (the project profile). Output: `<CONCEPT_DOC>` (template
`${CLAUDE_PLUGIN_ROOT}/templates/docs/game/01-concept.md`), the decision log in `<DOCS_INDEX>`, risks in
`<OPEN_QUESTIONS>`, Phase 0 items in `<ROADMAP>`. Pipeline context: skill `game-pipeline`.

## Steps

1. **Collect what the user gave** (idea, genre, references, constraints: time, team, hardware, budget). Do not
   interview first: draft the whole concept from it, then ask only what you could not decide.
2. **Draft `<CONCEPT_DOC>`** section by section from the template. Every section gets content or a marked open
   question; no section left as template text.
3. **"Why VR" test.** Write what presence, hands, scale or embodiment add. If the honest answer is "nothing a flat
   screen could not do", say so and propose a twist that needs VR before going on.
4. **Pillars.** 3, ranked, each with "means we do / means we do NOT". A pillar that rules nothing out is not a pillar.
5. **World, mood and core action.** Where the game happens and how it should feel (time of day, weather, sky, water,
   scale, sound), and the physical action the player does most (e.g. rowing). These drive the Foundation phase —
   write them concretely enough to build and judge (references, palette words, feel targets). If the core action is
   only menus or watching, the concept is not VR-native yet.
6. **Core loop and fun hypothesis — a sketch only.** 30 s / 5 min / session in a few lines and one sentence
   ("Players will enjoy X because Y"). They are worked out and tested in the Gameplay phase (skills
   `game-design-docs`, `prototype`, `playtest`); story is worked out in the Story and content phase. Do not block
   the concept on them.
7. **Target.** Recommend TARGET (`pcvr` | `quest` | `both`) and REFRESH_HZ with the reason (art ambition — sky,
   clouds, water — and physics vs. a mobile GPU), plus PLATFORM as one line. STORES stays `none`: release is an
   optional last phase the user starts later. Write the values into `.claude/project.env` — the edit guard asks the
   user before the profile changes; that is expected.
8. **Scope.** Feature and content table must / should / could; content counts (levels, minutes, assets, languages);
   a rough phase plan. Flag anything the team cannot make (e.g. large voice cast, many characters with animation).
   Needs outside the kit's default (a VR game in a virtual world): mixed reality / passthrough / room data, body or
   face tracking, multiplayer — name them as a scope line and a risk; the meta-vr skills for them are listed in
   `<TOOLING_DOC>` (MRUK, passthrough camera, Movement SDK). Comfort and interaction patterns to cite while drafting:
   meta-vr skill `hz-immersive-designer`.
9. **Risks.** Top 3–6 (technical, design, comfort, content, store policy) as rows in `<OPEN_QUESTIONS>`, each with
   the Foundation or Gameplay spike that answers it.
10. **Ask the user** (see below), apply the answers, show the finished concept (short summary + path).
11. **Approval.** When the user approves: `Status: approved YYYY-MM-DD` in `<CONCEPT_DOC>`, a decision log row, tick
    the Phase 0 items with evidence, then hand over to skill `game-pipeline` for the gate review.

## What to ask the user (and only this)

Decisions that are theirs; each as a short question with 2–4 options and the recommended one first, marked
"(Recommended)" with a one-line reason:

| Decision | Typical options |
|---|---|
| Fantasy / theme when the idea leaves it open | 2–3 drafted variants |
| Pillar ranking when two conflict | the conflicting pair |
| Target and refresh rate | pcvr / quest / both; 72 / 90 / 120 Hz (stores: not now) |
| Session length and play posture | seated / standing / room-scale |
| Scope size | small (1–2 h) / medium / large, with what each costs |
| Fun hypothesis thresholds | proposed numbers vs. stricter / looser |

Everything else (wording, structure, numbers with a documented reason) you decide and note in the doc.

## Rules

- **Original games only.** Genre, mechanics and themes may be shared with other games; names, characters, art,
  music, levels and the look of a specific existing game are never recreated, even renamed. A reference game goes
  in "Comparable games" with what we learn and what we do differently.
- Numbers you propose are marked "starting point" until a playtest or measurement confirms them.
- Comfort is a design constraint from day one: a concept that needs forced camera motion states how it stays
  comfortable (or it is redesigned).
- No code, no Unity project work in Phase 0, except a throwaway spike the user asks for.
- Pivot of an approved concept: same steps, the old concept kept in git history, a decision log row explaining why.

## Done

- `<CONCEPT_DOC>` complete, `Status: approved` by the user; profile TARGET / STORES / REFRESH_HZ set.
- Risks with spikes in `<OPEN_QUESTIONS>`; Phase 0 roadmap items ticked with evidence.
- `python3 -I "${CLAUDE_PLUGIN_ROOT}/tools/pipeline/status.py" --gate` prints `GATE READY`; the user passes the gate.
