---
name: art-pipeline
model: inherit
effort: medium
description: Take an asset from the art bible to a final, licensed, budgeted Unity asset — sourcing (own Blender model through the Blender MCP tools, Poly Haven / Sketchfab / Poly Pizza imports, text-to-3D generation with the user's OK, asset store packs with a license check), source files outside Assets/, export rules (meters, axes, applied transforms, pivot), import through the unity CLI with dry-run import settings, LODs, texture size and compression per target, materials by builder, the XR shader allowlist, the assets list status and the art-reviewer score. Use when making, importing, replacing or fixing a model, texture or material, e.g. "make the lighthouse model", "import a rock pack", "replace the greybox crates", "textures are too big for Quest".
when_to_use: art, 3D model, Blender, import model, asset, texture, material, LOD, asset pack, generate 3D, replace greybox, art pass, texture compression, assets list
---

# Art pipeline (art bible → final asset)

`<KEY>` = value in `.claude/project.env` (the project profile). Style rules: `<ART_DOC>`; budgets: `<PERF_DOC>`;
tracking: `<ASSETS_LIST>`. Materials, prefabs and imports go through `unity-authoring` (builders / CLI, never YAML).

## Sources (in this order)

| # | Source | How | Before using |
|---|---|---|---|
| 1 | Own model in Blender | Blender MCP: `get_scene_info`, `execute_blender_code` (bpy script kept in `<ART_SOURCE_DIR>/blender/<asset>.py`), `look` to check it | script re-runs to the same result |
| 2 | Free libraries | `search_assets` → `import_asset` (Poly Haven, Sketchfab, Poly Pizza) into Blender, then clean up and export | license per asset (CC0 / CC-BY needs credit) in `<REFERENCES_DOC>` |
| 3 | Generated | `generate_3d` (one object per call, 1–3 min) | **ask the user first** — it may cost credits; result is a starting point, retopo/rescale it |
| 4 | Store packs | user buys/imports; agent checks the EULA allows the target stores | license line in `<ASSETS_LIST>` |

Never imitate a specific existing game's art, characters or logos; references in `<ART_DOC>` are for mood only.
Imported and generated models arrive at arbitrary scale: read the world bounding box and scale to real meters.

## Source files and export

1. Sources live in `<ART_SOURCE_DIR>/` (outside `Assets/`): `.blend`, bpy scripts, texture sources. Only exports
   enter `Assets/`, under `<CODE_ROOT>/Art/<Type>/`.
2. Real meters; front faces +Z in Unity; pivot at the base center (props) or the hinge (doors, tools); transforms
   applied (scale 1, rotation 0) before export. FBX from Blender: check the axis settings in the exporter (Unity is
   Y up, Blender is Z up) — verify by import, not by guess.
3. LODs exported as `<Name>_LOD0..n` children (Unity builds a LOD group from that naming) or built by a builder.
4. Collision: simple primitives or a `<Name>_Collider` low mesh; never the render mesh for complex props.
5. Textures: power-of-two, sizes from the asset spec table in `<ART_DOC>`; PBR channel packing as the shader expects.

## Import into Unity

```bash
unity command asset import --source <abs path to export> --path <CODE_ROOT>/Art/Models/<Name>.fbx --project-path .
unity command asset set_import_settings --help    # read the parameters; always --dry-run true first
```
- Always give the import an absolute source path (meta-vr skill `hz-unity-fbx-import`); place the model by its
  renderer/collider bounds, not its pivot (`hz-unity-placement`).
- Model: scale factor so 1 unit = 1 m, read/write off, generate colliders off (colliders come from the prefab),
  animation import off for static props.
- Textures per `TARGET`: quest → ASTC (block size by texture role, inference: 6x6 albedo, 4x4 normal), max size from
  `<PERF_DOC>`; pcvr → BC7/DXT5 class formats. Mipmaps on for world textures, off for UI. Platform overrides set by
  the import step, not by hand.
- Materials created by a builder or `unity command material ...`; shader names must pass the XR allowlist (lint
  XR001) — a shader that renders in one eye only is invisible in a mono screenshot.
- Prefab per asset by a builder (mesh, LOD group, colliders, layer, static flags).

## Status tracking

`<ASSETS_LIST>` row per asset: `todo` → `greybox` → `wip` → `final`, with source and license. `docs_check.py`
(DC003) fails when a `todo` asset is already used by a built scene; the Polish gate (`assets-final`) needs every row `final` + licensed.

## Steps per asset

1. Row in `<ASSETS_LIST>` (status `todo`), spec from `<ART_DOC>`: tris, texture size, texel density, LODs.
2. Make or source it (table above); export; import; prefab by builder.
3. Check: bounds in meters (`unity command component get_fields` on the renderer, or a builder summary), tris per LOD,
   texture sizes and formats per target, material shader allowlisted.
4. Place it in a test view and the level (`level-design`); XR capture (`capture-xr.sh`, skill `unity-verify` §3) at the fixed `CaptureView_*` views.
5. `art-reviewer` agent with the captures and `<ART_DOC>` (not your opinion); fix until no view drops.
6. Status → `wip` / `final`; license in `<REFERENCES_DOC>`; `verify.sh` → `VERIFY OK`.

## Acceptance (per asset)

| Check | Pass |
|---|---|
| Scale | bounding box matches the real object within 5 % (starting point) |
| Budget | tris per LOD and texture memory within `<PERF_DOC>` / `<ART_DOC>` for every target |
| Shader | allowlisted (lint XR001 clean); renders in both eyes in an XR capture |
| Look | `art-reviewer` score ≥ the art bible's bar (set in `<ART_DOC>`), no new issue at distance |
| Bookkeeping | `<ASSETS_LIST>` status and license set; source file or script in `<ART_SOURCE_DIR>` |

## Rules

- Never hand-edit `.meta`, `.mat` or `.prefab` YAML; re-import or rebuild.
- Before changing a shared material or prefab, find its users and say so.
- Paid tools or downloads (generation credits, store packs) need the user's OK each time.
