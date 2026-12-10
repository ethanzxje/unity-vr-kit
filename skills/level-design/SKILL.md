---
name: level-design
model: inherit
effort: high
description: Design and build VR levels for a Unity game, from layout to lit scene — real scale and playspace (seated / standing / room-scale), guiding the player without arrows (landmarks, light, sound, sightlines), locomotion-aware layout within the comfort limits, greybox → dress → light, levels built from ScriptableObject level data by an idempotent builder, baked/mixed lighting per target, light and reflection probes, occlusion culling, LOD groups, checkpoints, a scenario per level and XR captures at fixed views. Use when adding, blocking out, dressing, lighting or fixing a level, e.g. "block out level 2", "players get lost in the cave", "light the harbor scene", "the level is too heavy on Quest".
when_to_use: level design, new level, greybox, blockout, layout, dress level, lighting bake, light probes, reflection probes, occlusion culling, LOD, checkpoints, players get lost, level flow
---

# VR level design (greybox → dress → light)

`<KEY>` = value in `.claude/project.env` (the project profile). Code and builders go through skill `game-feature`
(logic test-first, builders, verify); scenes through `unity-authoring` — never YAML by hand. Phases (skill
`game-pipeline`): the sandbox world in base art and lit in Foundation, chapter/level layouts greybox in Story and
content, final dressing in Polish.

## Before

1. Read the level's section in `<CONTENT_DOC>` (goal, new mechanic, length, beats), `<COMFORT_DOC>` (locomotion
   limits), `<PERF_DOC>` (per-target budgets), `<ART_DOC>` (style, lighting mood).
2. Write the level's acceptance numbers into `<CONTENT_DOC>` first (table below). No number from the design →
   open question in `<OPEN_QUESTIONS>` with a recommendation.

## VR layout rules

| Topic | Rule |
|---|---|
| Scale | Real meters (Y up, +Z forward). Doors, rails, tables at real-world heights; check from eye height of a seated and a standing player |
| Playspace | Interactions reachable in the playspace the concept promises (seated: within arm's reach from a fixed point; standing: no crouch-only or floor-only required actions unless the design says so) |
| Guidance | Landmarks visible from every decision point, light and contrast toward the goal, spatial sound sources as beacons, sightlines framed by geometry. No floating arrows unless the art bible allows them |
| Locomotion | Teleport targets on flat, valid ground with clear landing space; smooth paths without forced vertical motion (no slopes/stairs steeper than `<COMFORT_DOC>` allows, no elevators without the player's input); no narrow corridors that clip the player into walls |
| Pacing | Alternate tension and rest; a reveal is framed so the player looks at it on their own — never by turning the camera |
| Failure | Falls, drowning, leaving bounds → fade, respawn at the last checkpoint; no void below walkable areas |
| Scope | One new mechanic or twist per level (from `<CONTENT_DOC>`); count props and lights against `<PERF_DOC>` |

## Build pipeline

1. **Level data**: a `LevelDefinition` ScriptableObject (plain fields: spawn pose, checkpoints, goal volume, beat list,
   prop placements or prefab refs, lighting preset, fixed capture views). Logic that reads it (checkpoint order,
   goal reached, playtime) is plain C# with EditMode tests.
2. **Builder**: `<BUILDERS_DIR>/LevelBuilder.cs` builds the scene from the data (idempotent, returns a summary,
   throws on bad data), adds it to the build list after `<PERSISTENT_SCENE>`. Greybox = primitive meshes with a
   neutral material on the right layers and colliders.
3. **Greybox playtest**: scripted scenario walks/teleports the critical path; then a human playtest (`playtest`).
   Fix layout before any art.
4. **Dress**: swap greybox pieces for final prefabs from `art-pipeline` (same pivots and colliders); every asset in
   `<ASSETS_LIST>` with its status.
5. **Light** (per `TARGET`): quest → baked lightmaps + light probes, at most the main directional realtime (inference:
   confirm cost with `performance`); pcvr → mixed lighting as the budget allows. Reflection probes baked at key spots.
   Bake from the builder or a CLI eval (`Lightmapping.BakeAsync` — confirm with `xr-docs-research`), never by hand.
6. **Optimize**: LOD groups on every repeated model (LOD distances from `<ART_DOC>`), static batching flags, occlusion
   culling baked for interiors, far props culled by distance. Measure with skill `performance`.
7. **Captures**: fixed views as `CaptureView_<Name>` transforms placed by the level's builder (position = eye, forward
   = look direction; the persistent scene has `CaptureView_Start`); before/after XR captures
   (`capture-xr.sh --out <pass>/before|after <scene> [views…]`, skill `unity-verify` §3) into `<CAPTURES_DIR>/<pass>/`;
   `art-reviewer` scores them. Placing objects relative to others: bounds, not pivots (meta-vr skill
   `hz-unity-placement`).

## Per-level acceptance (write the numbers in `<CONTENT_DOC>`)

| Check | How |
|---|---|
| Critical path | scenario reaches the goal from spawn using only allowed locomotion; time within the designed length ± 30 % (starting point) |
| No fall-through | scenario samples N points on walkable areas: raycast down hits a collider within 0.1 m (starting point) |
| Solid coverage | every renderer the player, a vehicle or a held tool can reach has a closed collider on a solid layer, or is listed as not solid by design in `<ARCH_DOC>` (spray, fog, grass); thin parts ≥ 2 × max speed × `fixedDeltaTime` thick |
| Checkpoints | death/fall at each segment respawns at the right checkpoint behind a fade |
| Comfort | no slope, lift or forced motion beyond `<COMFORT_DOC>`; teleport targets valid |
| Guidance | playtest: players reach each beat without help (target from `<CONTENT_DOC>`, e.g. 4 of 5) |
| Budgets | draw calls, triangles, GPU ms at every capture view within `<PERF_DOC>` on the target |
| Visual | XR captures of every fixed view; `art-reviewer` score does not drop vs the last pass |

## Rules

- Change the level data or the builder, never the generated scene; re-run the builder and `verify.sh`.
- Update `<CONTENT_DOC>` status (todo → greybox → art → final) with capture paths; tick the roadmap line with evidence.
- Lighting bakes and occlusion data are generated assets: never hand-edit them; commit them with their `.meta`.
- Headset feel (scale, sightlines, sickness) is evidence only from a headset run (`pcvr-link` / `quest-standalone`).
