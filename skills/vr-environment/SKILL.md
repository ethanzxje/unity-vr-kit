---
name: vr-environment
model: inherit
effort: high
description: Environment rendering for a Unity 6 URP VR game (PC VR over Link and/or Quest standalone, per TARGET) — sky (procedural or HDRI, sun/moon, time of day), clouds ranked by VR cost, water (level 1: sum-of-waves shader with a matching CPU sampler for physics; level 2 refinement in water-advanced.md: FFT ocean, LOD to the horizon, boat wake, oar ripples, shore foam), fog and horizon, lighting (baked / mixed / realtime, sun, shadows, probes, tonemapping), time-of-day presets, distant shoreline/terrain impostors — each element budgeted in GPU ms, stereo-correct and checked in XR captures. Use when building the world's base look in the Foundation phase or tuning it later, e.g. "make the sky look better", "add clouds", "water looks flat", "add a wake behind the boat", "ripples when the oar hits the water", "foam on the shore", "the sea ends at an edge", "waves look repetitive", "sunset lighting", "fog at the horizon", "the horizon shimmers", "day/night cycle".
when_to_use: sky, skybox, clouds, water, ocean, sea, waves, FFT ocean, wake, ripples, splash, shore foam, water LOD, horizon mesh, fog, horizon, atmosphere, sun, lighting, time of day, sunset, day night, shadows, reflection probe, environment art, world look
---

# VR environment: sky, clouds, water, fog, light

`<KEY>` = value in `.claude/project.env` (the project profile). Confirmed facts and sources: `reference.md` next to
this file. Work element by element through skill `game-feature` (math in plain C# with EditMode tests, thin
MonoBehaviours); materials, probes and scene objects through `unity-authoring` builders (never YAML); shaders follow
`.claude/rules/shaders.md` (single-pass instanced macros, XR001 allowlist). Assets: `art-pipeline`; tiers in the menu:
`vr-graphics-settings`; frame timing: `performance` with `pcvr-link` / `quest-standalone`.

## Why VR is different

- Every fragment is shaded twice (two eyes) at high resolution: full-screen and sky-wide effects cost the most.
- Effects must be per-eye correct: anything screen-space (SSR, blurred grabs, screen-space clouds) shows parallax
  errors or one-eye artifacts. XR captures of **both eyes** are the evidence, never a mono camera.
- The horizon is always in view and nearly still: shimmer, banding and aliasing there are what players notice.
- Exposure changes the player did not cause feel wrong: no auto-exposure. URP has no Auto Exposure effect
  (`reference.md`); use fixed exposure per time-of-day preset.

## Budget first

Write one row per element in `<PERF_DOC>` before building: GPU ms on the reference hardware for **sky, clouds,
water, fog, shadows, post** (plus the frame total = 1000 / `<REFRESH_HZ>` ms). Starting point to argue from, not a
fact: environment ≤ 35 % of the GPU frame. Quest (`TARGET` includes `quest`): the URP asset follows Unity's
untethered-XR list (`reference.md`): Forward/Forward+, MSAA (2x is Unity's suggested balance), Opaque and Depth
Texture off, HDR off, no SSAO, post-processing only as on-tile post (Unity 6.3+) or none.

## Elements (cheapest option first; pick per TARGET and art bible `<ART_DOC>`)

| Element | Options, cheapest → richest | VR notes |
|---|---|---|
| Sky | HDRI cubemap · built-in Procedural skybox (sun disk follows the Lighting window's **Sun Source**) · custom sky shader (gradient + sun/moon + stars) | custom shader in `<NAMESPACE>/` with stereo macros; banding → dither in the shader |
| Clouds | baked into the HDRI · 2D noise layer on the sky dome inside the sky shader (scrolling, 1–2 octaves) · cloud cards / impostor quads (sorted, soft edges) · low-res raymarched volumetrics **PC only, measured** | URP has no volumetric clouds (HDRP only); no screen-space or half-res tricks that break per eye |
| Water | flat plane + normal maps · sum-of-waves (Gerstner) vertex displacement + normal maps · + foam (crest/shore masks), depth color | Quest: no Opaque/Depth Texture → depth color from vertex data (shore distance baked in a mask or vertex color), not scene depth |
| Reflections | sky reflection · baked reflection probes (box projection, blending in the URP asset) · realtime probe at low resolution, updated rarely | URP has no SSR and no planar probes; a planar reflection camera doubles the scene cost per eye — PC only, measured |
| Fog / atmosphere | URP fog (Linear / Exponential / Exponential Squared, Lighting settings) · height fog in our shaders · horizon haze band in the sky shader | fog color = sky color at the horizon per preset, or the seam shows |
| Lighting | baked (static world) · Mixed: Baked Indirect or Shadowmask · realtime sun only | one realtime directional sun; shadow distance and cascades as short as the art allows; light probes for moving objects (boat, hands); time of day → realtime sun + baked/probe ambient that cross-fades between presets |
| Distance | LOD groups · impostors / low-poly shoreline cards · terrain with low detail distance | distant land is a silhouette against fog — spend triangles near the player |

## Water levels

| Level | Contents | When |
|---|---|---|
| 1 (Foundation) | sum-of-waves (Gerstner) + normal maps + crest foam + depth tint, CPU `WaveSampler` with a parity test | always first |
| 2 (refinement) | dynamic wave sim for **oar ripples and boat wake**, **shore foam** + shallow attenuation, **LOD rings to the horizon**, **FFT ocean** with cascades | after the user's headset check asks for more: read `water-advanced.md` next to this file (order, per-target tiers, parity options, tests, acceptance) |

## Water and physics (if the water moves anything)

- One wave definition (`WaveSet`, ScriptableObject: direction, wavelength, amplitude, steepness, speed per
  component) feeds the shader **and** a plain C# `WaveSampler` (height, normal, orbital velocity at x, z, t).
- Parity test (EditMode): CPU height vs the shader formula at fixed points and times within a stated tolerance; the
  shader gets the same components through material properties set by a builder or a thin applier.
- Buoyancy and paddles use the sampler (extras skill `boat-physics`, `init-project.sh --extra boat-physics`;
  `physics-engineer` agent). Components shorter than the hull do not need to reach physics; drop them on the CPU side
  only if the parity test documents it.
- Time: one shared water time (game clock), never `Time.time` in one place and shader `_Time` in another.

## Time of day

- `TimeOfDayPreset` (ScriptableObject): sun rotation, color, intensity, sky colors, cloud tint/coverage, fog color
  and density, ambient, exposure, water tint. A plain C# blender lerps two presets (tested: endpoints exact, no NaN,
  colors in linear space). A thin `EnvironmentApplier` writes the blended values; it is the only code that touches
  `RenderSettings`, the sun and environment materials.
- Live changes (colors, sun angle) may blend during play. Reallocating changes (shadow resolution, probe re-bake,
  lightmap swap) happen behind a fade (comfort rule), never mid-play.
- 0 GC per frame in the applier: cached property IDs (`Shader.PropertyToID`), no string lookups, no new materials.

## Steps

1. Read `<ART_DOC>` (mood, palette, sky references) and `<PERF_DOC>`; write the budget rows and the fixed capture
   views (horizon, looking down at water near the boat, toward the sun, away from the sun).
2. Baseline XR captures (both eyes) + GPU ms at those views → `<CAPTURES_DIR>/<pass>/before/`.
3. Build one element at a time (sky → fog/horizon → lighting → water → clouds → distance), each: logic tests,
   builder, `verify.sh` → `VERIFY OK`, captures `after/`, GPU ms at the views.
4. `art-reviewer` agent on before/after captures against `<ART_DOC>`; fix what it flags.
5. Quality tiers: expose water/cloud/shadow tiers as shader keywords (`shader_feature_local`) and values that
   `vr-graphics-settings` switches; the lowest tier must meet the min-spec budget.
6. `[Windows]` / `[Quest]`: frame timing on target over the fixed route (≥ 60 s per view); results into the
   `<PERF_DOC>` measurements table.
7. Record choices (and rejected options with their measured cost) in the decision log.

## Acceptance

| Check | How |
|---|---|
| Budget | each element's GPU ms ≤ its `<PERF_DOC>` row on the reference hardware; frame holds `<REFRESH_HZ>` with 0 missed frames on the route |
| Stereo | both eyes identical except parallax in XR captures; no element missing in one eye |
| Horizon | no visible shimmer/crawl at the horizon in a 10 s capture sequence; horizon level; sky, fog and water colors meet without a seam |
| Exposure | no brightness change without a preset change; tonemapping mode stated in the art bible (URP: Neutral or ACES) |
| Water parity | EditMode test CPU vs shader height within tolerance (when water drives physics) |
| Time of day | preset blend tests pass; a full cycle scenario runs with 0 GC/frame and no reallocation outside fades |
| Tiers | every tier switches live or behind a fade; lowest tier within the min-spec budget |
| Look | `art-reviewer` score does not drop vs baseline at any view |

## Never

Auto-exposure or camera effects that move the image without the player; screen-space effects that are not
stereo-correct; full-screen post on Quest without on-tile support and a measurement; claiming a GPU cost you did not
measure on the target; hand-edited materials or lighting assets (builders and the `unity` CLI only).
