# Art direction (art bible)

## Style

<One paragraph + 3–6 reference images (links in references with license)>. Readable at VR distances; scale is real
(meters, Y up, +Z forward).

## Rules

| Topic | Rule |
|---|---|
| Palette | <hex values, value range, accent colors and what they mean> |
| Shapes | <silhouettes, bevels, level of detail at 1 m / 5 m / 20 m> |
| Materials | <shader set, roughness ranges, no pure black/white> |
| Lighting | <baked / mixed / realtime, mood per level, exposure targets> |
| VFX | <style, particle budget, no full-screen flashes (comfort)> |
| UI art | see `06-ui-ux.md` |

## Asset specs (per target — numbers from `09-performance.md`)

| Asset type | Tris (LOD0) | LODs | Texture size | Texel density | Format |
|---|---|---|---|---|---|

## Visual eval views

Fixed camera views per scene used for before/after captures (`docs/captures/<pass>/`), and the checks the
`art-reviewer` agent scores against these rules.
