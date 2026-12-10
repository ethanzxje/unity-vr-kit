# Water refinement (level 2): LOD to the horizon, FFT ocean, wake, oar ripples, shore foam

Read this after level 1 water (SKILL.md, "Elements" + "Water and physics") passes and the user's feel check asks for
more. Each feature is a separate roadmap item, built through skill `game-feature` (plain C# reference math with
EditMode tests first), sits behind a quality-tier keyword (`vr-graphics-settings`), and is judged by XR captures of
both eyes + GPU ms on the target. Numbers below are **starting points** to tune, not facts.

## Order (rowing / boat game) and why

| # | Feature | Why this order | Depends on |
|---|---|---|---|
| 1 | Dynamic wave sim: **oar ripples** + **boat wake** | the player looks at the water next to the boat all the time; highest payoff per ms | level 1 water, blade/hull sample points (extras `boat-physics`) |
| 2 | **Shore foam** + shallow-water attenuation | piers, rocks and beaches are where the player compares water to the world | a baked depth/distance texture |
| 3 | **LOD to the horizon** | needed when the sea is open and large; removes the visible plane edge and saves vertices | — |
| 4 | **FFT ocean** | only when sum-of-waves looks repetitive or rough seas are in the design; most expensive in GPU and in parity work | 3 (LOD carries the cascades) |

The user may reorder; record it in the decision log. Default tiers per target:

| Feature | pcvr | quest |
|---|---|---|
| Ripples + wake sim | on (256² starting point) | on (128²), or trail-only tier |
| Shore foam | depth texture or baked mask | baked mask only (no Depth Texture on Quest) |
| LOD rings | 5–7 rings | 4–5 rings |
| FFT | 2–3 cascades, N = 256 | baked looping FFT flipbook, or Gerstner (level 1) |

## 1. Dynamic wave simulation (oar ripples + boat wake share one system)

**What:** a small heightfield that follows the boat and carries interactive waves; added on top of the base waves.

- One render texture pair (ping-pong) centred on the boat, e.g. 32–64 m square. When the boat moves, the centre
  snaps to whole texels and the content shifts by whole texels (no swimming, no smearing). The edges fade to 0.
- Equation: damped 2D wave equation, explicit scheme
  `h_next = (2·h − h_prev + (c·Δt/Δx)²·∇²h) · damping`. Stable only when `c·Δt/Δx ≤ 1/√2` (2D CFL limit): the sim
  runs fixed substeps decoupled from the frame rate. Run it in a compute shader (works on Vulkan/GLES 3.1 Quest;
  check `SystemInfo.supportsComputeShaders`, fall back to the trail-only tier). On Vulkan the `RWTexture` element
  type must match the render texture format (Unity manual, compute shader cross-platform page).
- **Oar ripples:** at the blade sample points of `BladeForces` (position, velocity, submerged fraction), inject a
  height impulse ∝ vertical blade speed on entry/exit and a smaller drag term along the stroke. Entry/exit also
  raise an event channel → splash particles, sound and haptic pulse (skill `game-feel` feedback matrix).
- **Boat wake:** inject where the hull meets the water (a few hull sample points with their velocity, or the
  submerged-triangle data of `HullForces`). Note: a constant-speed wave equation is not dispersive, so it does not
  form the true Kelvin wedge (deep-water half-angle ≈ 19.5°). If the wake reads wrong, add a cheap **wake trail**
  (ribbon mesh or decal along the path, foam texture, alpha by speed, spread at that angle) — this trail alone is
  also the low tier.
- **Rendering:** the water shader adds the sim height on the near LOD rings only and the sim gradient to the normal;
  foam from `|∇h|` or vertical velocity plus the trail.
- **Physics:** visual only by default — the boat does not sample its own wake (closed system, no self-propulsion
  artifacts). Changing that is a decision log row.

Tests: a plain C# reference sim with the same stencil — zero input stays zero; an impulse spreads symmetrically;
energy never grows (with and without damping, at the CFL limit); texel shift preserves content. PlayMode / scenario:
GPU result vs the C# reference on a small grid within tolerance; a scripted stroke produces ripples where the blade
entered (capture + sampled heights).

## 2. Shore foam and shallow water

- Water depth per point: on PC the scene depth texture can give it (costs the Depth Texture — measure); on Quest
  **bake** it: a builder samples terrain/colliders on a grid and writes a depth + shore-distance texture asset
  (static, in `<CODE_ROOT>/Art/Textures/`); the shader samples it by world XZ.
- Foam band = function of depth/distance × animated foam texture × wave phase (foam pulses with incoming waves);
  extra foam where waves fold (level 1 crest mask).
- Shallow attenuation: wave amplitude scaled by depth (e.g. a smooth clamp such as `tanh(k·d)`; stylized, tune by
  eye). **Parity:** the CPU `WaveSampler` reads the same baked texture (loaded once into an array at scene load) and
  applies the same attenuation, so a boat near the shore floats on the water it shows.

Tests: the bake of a known shape (a circular island) gives the expected distances; attenuation is monotonic in
depth and exactly 1 in deep water; CPU vs shader height near the shore within tolerance.

## 3. LOD to the horizon

- Camera-centred concentric rings (geometry-clipmap style, Losasso & Hoppe 2004, GPU Gems 2 ch. 2): ring *k* has
  vertex spacing `2^k·Δ`; a plain C# `WaterLodMesh` generator builds them once (tested: vertex counts, ring border
  vertices coincide, no cracks).
- Each ring's centre snaps to a multiple of its own grid spacing (no swimming); vertices near a ring's outer edge
  morph toward the coarser grid (no popping). The last ring reaches the far plane / a horizon skirt hidden in fog.
- Wave components shorter than ~2× the local vertex spacing fade out of the vertex displacement (aliasing) and live
  only in the normal maps.
- VR: centre on the **head** (centre-eye) position, one mesh for both eyes (single-pass instanced); update the snap
  once per frame, 0 GC.
- Physics is unaffected: the CPU sampler is analytic and does not depend on the mesh.

Acceptance: no cracks or seams at ring borders in XR captures; no swimming in a 10 s still-head capture sequence;
the plane edge never visible (fog covers the skirt); vertex count and GPU ms within the water budget.

## 4. FFT ocean

- Tessendorf, "Simulating Ocean Water" (SIGGRAPH course notes, 2001): spectrum (Phillips, or JONSWAP for fetch-limited
  seas) → initial `h0(k)` from a seeded generator once → `h(k, t)` each frame → inverse FFT (compute shader, radix-2
  butterflies, log2 N passes per axis) → displacement (x, y, z), slopes → normals, Jacobian → foam where the surface
  folds (J below a threshold, accumulated and decayed over time).
- Cascades: 2–3 tiles of different sizes (e.g. 250 m / 37 m / 5 m) to hide tiling; carried by the LOD rings.
- Quest option: bake a **looping** FFT animation offline (frequencies quantized to `ω = 2πn/T` so it loops every T
  seconds) into a texture array / flipbook; runtime cost is texture samples.
- **Physics parity is the hard part.** GPU FFT results are not on the CPU in the same frame (`AsyncGPUReadback` is
  asynchronous; latency to measure). Choose and log one:
  a) **recommended:** the CPU sampler evaluates the K largest low-frequency spectral components with the same seed
     and phases (as sum-of-waves); the parity test compares it with the GPU field band-limited to the same
     components. Waves much shorter than the hull barely move the boat (extras `boat-physics`).
  b) the same FFT for the largest cascade only on the CPU (Burst job) — measure the cost.
  c) `AsyncGPUReadback` of a small tile under the boat — for verification and logging only, not physics (lag).
- Horizontal displacement moves points: find the sample point by 2–3 fixed-point iterations (as `boat-physics`).

Tests: a plain C# reference FFT on small N — `inverse(forward(x)) ≈ x`; a Hermitian spectrum gives a real field
(imaginary part ≈ 0); height variance matches the spectrum's energy (Parseval) within tolerance; same seed → same
field; tiles are seamless. PlayMode / scenario: GPU FFT vs the C# reference within tolerance.

## Process for every feature

1. Roadmap item with its acceptance numbers and a **timebox** (a 2–3 day spike first); `<PERF_DOC>` row for its GPU ms.
2. Baseline captures (fixed views: next to the boat, the oar entering water, the shore, the horizon) → build →
   `verify.sh` → captures after → `art-reviewer` → frame timing on the target (`pcvr-link` / `quest-standalone`).
3. The user looks in the headset (`[User]` item): keep, tune, or drop the feature.
4. Over the timebox, or the look is not reachable in budget → stop and present options, including a third-party
   water package: check its license (per seat?), its XR support for URP single-pass instanced and its known XR
   issues on the vendor page, and whether it exposes CPU height queries for buoyancy; prove it with an XR capture
   before adding its shader prefix to `XR_SHADER_EXTRA`. Buying is the user's decision.

## Acceptance (all features)

| Check | How |
|---|---|
| Budget | water total (base + features) within its `<PERF_DOC>` row on the reference hardware; refresh rate held on the route |
| Stereo | both eyes identical except parallax; no feature missing in one eye |
| Stability | sims never blow up: a 10 min scenario with continuous rowing and fast turns, no NaN, heights bounded |
| Parity | CPU vs rendered height within tolerance wherever the boat can be (open water, near shore) |
| GC | 0 B per frame with every feature on |
| Tiers | each feature switches with its tier; the lowest tier meets the min-spec budget |
| Look | the user's headset check + `art-reviewer` score not lower than the baseline |
