---
name: performance
model: inherit
effort: high
description: Profile and optimize a Unity VR game per target (PC VR over Link, Quest standalone) against the budgets in the performance doc — decide CPU- vs GPU-bound first, measure on a fixed route with the right tool (Unity Profiler + ProfilerMarkers, Frame Debugger, Memory Profiler, Link Performance HUD, OVR Metrics Tool, Meta Quest Developer Hub, Perfetto), fix in order of payoff (draw calls, overdraw, shadows, post, LOD/occlusion, lighting, textures, shader variants, physics, GC) and record numbers. Use for "the game drops frames", "ASW kicks in", "optimize level 2", "are we in budget", "too many draw calls", "hitch when entering the cave", "Quest is too hot".
when_to_use: performance, optimize, frame rate, frame time, dropped frames, ASW, AppSW, spacewarp, draw calls, GPU bound, CPU bound, hitch, stutter, GC allocation, memory, profiler, budget, foveated rendering, thermal
---

# Performance (measure → decide → fix → measure)

`<KEY>` = value in `.claude/project.env` (the project profile). Budgets per target live in `<PERF_DOC>`; frame budget
= 1000 / `<REFRESH_HZ>` ms. Numbers count only from a development or release **player build on the target**
(`[Windows]` skill `pcvr-link`, `[Quest]` skill `quest-standalone`); Editor numbers show trends only.

## 1. Fixed measurement route

Per scene: the same views as the visual eval (`<WORKFLOW_DOC>`), ≥ 60 s each, plus the heaviest moment of play
(most enemies/effects) and every scene transition. Write the route once in `<PERF_DOC>` and reuse it, so before/after
numbers compare. Record the build commit, target, refresh rate and hardware with every number.

## 2. Tools

| Need | PC VR (Link) | Quest standalone |
|---|---|---|
| App frame rate, GPU time, missed frames, ASW | Oculus Debug Tool Performance HUD (`pcvr-link` §3) | OVR Metrics Tool: HUD overlay + Report Mode CSV (FPS, stale frames, CPU/GPU level, foveation level, spacewarp FPS, memory) — Meta page updated 2026-11-25 |
| Live metrics, logcat, thresholds | — | Meta Quest Developer Hub Performance Analyzer (Meta now also calls it "Meta VR Developer Hub", updated 2026-11-05) |
| System trace (threads, GPU, thermal) | Unity Profiler / PIX | Perfetto via the Developer Hub: package in "ATrace Apps", development build, USB, Record → Stop (updated 2026-11-10); adb capture: confirm on developers.meta.com/horizon/documentation/unity/ts-perfettoguide/ |
| CPU per system, GC per frame | Unity Profiler on a development build; every gameplay system wrapped in a `ProfilerMarker` | same, over USB/Wi-Fi |
| Draw calls, batches, what draws | Frame Debugger; `UnityStats` in Play mode (trend) | Frame Debugger (Editor); RenderDoc/Meta tools for the device |
| Memory, textures, leaks | Memory Profiler snapshots before/after a level | same; watch the OVR Metrics memory column |

Quest: lock the CPU/GPU level before profiling so numbers compare (Meta "unity-perf", updated 2024-10-30).
Reading the device data (meta-vr plugin): `hz-perfetto-debug` (Perfetto trace: frame timing, CPU vs GPU bound,
render passes, thermal), `hz-simpleperf-debug` (CPU hotspots, CPU/memory/I-O bound), `hz-unity-code-review`
(Meta VR Unity pitfalls). Their conclusions are leads; the numbers in §6 come from this game's fixed route.

## 3. Decide the bottleneck first

- App GPU time over budget while the main thread has slack → **GPU-bound**: work on pixels and vertices.
- Main/render thread over budget, GPU idle → **CPU-bound**: work on scripts, draw call submission, physics, GC.
- Spikes only (hitches) → loading, first-use shader compiles, GC, instantiate: fix the spike, not the average.
- Never apply a CPU fix to a GPU-bound frame (or the reverse); never claim "faster" without the before/after table.

## 4. Fixes by payoff (try in this order, one at a time, re-measure after each)

| # | Fix | Bound | Notes |
|---|---|---|---|
| 1 | Draw calls: SRP Batcher-compatible materials, static batching for static props, fewer materials (atlases) | CPU | GPU instancing does not apply to SRP Batcher materials — check in the Frame Debugger, do not assume |
| 2 | Overdraw: fewer, smaller transparent surfaces, no stacked full-screen quads, cut particle fill | GPU | worst on Quest (tile-based GPU) |
| 3 | Shadows: distance, cascades, resolution, fewer shadow casters, baked shadows | GPU/CPU | |
| 4 | Post-processing: drop or cheapen per target; nothing that needs the opaque/depth texture on Quest unless budgeted | GPU | each full-screen pass is paid per eye |
| 5 | LOD groups + occlusion culling + far clip; impostors for far objects | both | |
| 6 | Lighting: baked/mixed + light probes instead of many realtime lights | GPU | |
| 7 | Textures: sizes and compression per target, mipmaps on, streaming where useful | memory/GPU | Quest ASTC: confirm current guidance on developers.meta.com (older note recommends it) |
| 8 | Shader variants: strip unused keywords; warm up shaders/PSOs behind a fade or loading screen | hitches | |
| 9 | Physics: fixed timestep = display rate, fewer contacts, simple colliders, layers matrix | CPU | the `physics-engineer` agent owns physics changes |
| 10 | GC: 0 B per frame in gameplay (lint CS020; Profiler GC Alloc column) | hitches | |
| 11 | Resolution: render scale / dynamic resolution (skill `vr-graphics-settings`) | GPU | last, it costs clarity |

## 5. Quest specifics (TARGET quest | both)

- Refresh rates (Meta "unity-set-disp-freq", updated 2026-11-08): Quest 3 and 3S 72 / 80 / 90 / 120 Hz, 96 / 100
  display-dependent; default 72 Hz; set with `OVRPlugin.systemDisplayFrequency`, list with
  `OVRManager.display.displayFrequenciesAvailable`. Quest 3 alone goes higher (manifest `quest3`); 3S stops at 120.
- Store minimum (VRC.Quest.Performance.1, updated 2026-11-25): interactive play ≥ 60 fps at a supported refresh
  rate; loading screens and fades exempt; with AppSW, half rate allowed where motion vectors are generated. Test =
  45 min or the content length (shorter of the two) with the OVR Metrics log.
- Example budgets (Meta "unity-perf", updated 2024-10-30, Meta calls them example ranges): Quest 3/3S draw calls
  200–300 busy / 400–600 medium / 700–1000 light scenes; 1.3–1.8 M triangles. Per-eye resolution Quest 3
  2064×2208, Quest 3S 1832×1920. Use them to seed `<PERF_DOC>`, then replace with your measurements.
- Foveation: Quest 3/3S have no eye tracking → fixed foveated rendering is the option (FFR levels: confirm on
  developers.meta.com); eye-tracked foveation only after `OVRManager.eyeTrackedFoveatedRenderingSupported`.
- App SpaceWarp: Vulkan as the only graphics API; OpenXR feature "Meta XR Space Warp", toggled with
  `OVRManager.SetSpaceWarp`; custom shaders need a `LightMode="MotionVectors"` pass. Minimum versions disagree:
  Meta (unity-asw, updated 2026-10-07) says Unity 2022.3.15f1+ / 6000.0.9f1+ (6000.4.0f1+ recommended), OpenXR
  OVRPlugin v34+; Unity's OpenXR 1.15 page says Unity 6.1+, OpenXR 1.11.0+, URP 17.0.3+ with Render Graph. Follow
  the stricter (Unity's) unless the installed versions prove otherwise; record which in the decision log.
- Thermal: a run that holds the rate for 5 min and drops at 20 min is a fail — always include a long run.

## 6. Record

Add one row per measurement to the `<PERF_DOC>` "Measurements" table (date, build, target, scene/view, GPU ms,
CPU ms, missed frames, evidence path `<CAPTURES_DIR>/<pass>/<target>/`). Over budget → a bug in `<BUGS>` (S2, or
S1 if it fails the store minimum) or an item in `<ROADMAP>`.

## Rules

- Never report a frame rate, GPU time or memory figure you did not measure on the target; mark it `PENDING Windows`
  / `PENDING Quest` instead.
- One change per measurement; keep the change only if the numbers improve and nothing else regresses (visual eval
  for anything visible, skill `art-pipeline` / `art-reviewer`).
- Do not lower a budget in `<PERF_DOC>` to pass; a budget change is a decision log row with the user's OK.

## Acceptance

Every scene on the route within budget on the reference and the minimum hardware of each target, 0 B GC per frame
in gameplay, no hitch over one frame outside fades, the 45-minute run (Quest) without dropping below the store
minimum, numbers and evidence paths in `<PERF_DOC>`.
