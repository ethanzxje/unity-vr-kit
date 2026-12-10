---
name: pcvr-link
model: inherit
effort: medium
description: Windows only — run the game on a Quest 3/3S over Meta Horizon Link (Play in Editor or a Windows build), collect XR evidence and frame timing, and close [Windows] roadmap lines. Use when an item needs what the player sees in the headset or real frame numbers; on the Mac, mark the line PENDING Windows instead.
when_to_use: Link, Quest Link, Air Link, PC VR, test on headset, frame time, dropped frames, ASW, Windows build, [Windows]
---

# PC VR over Meta Horizon Link (Windows)

Check the machine first: `${CLAUDE_PLUGIN_ROOT}/tools/machine-role.sh --link` must print `windows link-app=yes`. Anything else → stop, write
`PENDING Windows` on the roadmap line with the Mac evidence, run skill `handoff`.

## 1. One-time setup (verify, do not redo)

Source: Meta "Use Link for App Development" (developers.meta.com/vr/documentation/unity/unity-link, updated 2026-04-21).
- Meta Horizon Link app installed; headset: Settings → Quest Link on.
- Link app → Settings → General → **OpenXR Runtime: Meta Horizon Link active**.
- Link app → Settings → Developer → **Developer Runtime Features** on.
- Cable: Link app → Devices → USB Test → "Compatible connection".
- Unity: XR Plug-in Management → **Windows, Mac, Linux** tab → OpenXR on (Meta features as the project sets them).
- Proximity sensor off for unattended runs: Meta Quest Developer Hub → Device Manager → Proximity Sensor.
The user does the headset/app steps; the agent only checks and reports what is missing.

## 2. Run

- **Play in Editor:** headset in Link → Play (►). The Editor and the headset show the same frame source.
- **Player build:** `"${CLAUDE_PLUGIN_ROOT}/tools/build/build.sh" windows [--dev]` → `BUILD OK`; output under
  `<BUILDS_DIR>/windows/` (git-ignored). It calls the project's `<BUILD_ENTRY>` (BuildScript: `BuildPipeline.BuildPlayer`
  with `BuildPlayerOptions` or `BuildPlayerWithProfileOptions`, checks `report.summary.result == BuildResult.Succeeded`).
  Batch runs: never pass `-quit` together with `-runTests`. Run the exe with Link active; numbers come from this
  build (`--dev` for the Profiler), not from the Editor or Deep Profile.
- Scripted runs use the same test seams as `unity-verify` §2; XR captures through the Simulator with `capture-xr.sh` (skill `unity-verify` §3).

## 3. Measure

- **Oculus Debug Tool → Performance HUD** (F11 cycles pages; source: Meta "Performance Head-Up Display", PC SDK):
  record App Frame-rate, App Render GPU Time, App Missed Submit Count, Compositor Frames Dropped, ASW Status.
  ASW active = the app missed the refresh rate.
- **Unity Profiler** attached to a Development build (Editor numbers only for trends): CPU main/render thread, GC
  alloc per frame (must be 0 in gameplay); gameplay systems carry `ProfilerMarker`s so their ms show by name.
- Decide CPU- vs GPU-bound first (App Render GPU Time vs main-thread ms) before optimizing either (skill `performance`).
- Fixed route per scene (same views as the visual eval in `<WORKFLOW_DOC>`), ≥ 60 s per
  view; the Link refresh rate and the reference PC (GPU, driver) written into the stats file.
- Logs if Link misbehaves: Unity Editor log + `OculusLogGather.exe` (Meta Horizon install folder `Support\oculus-diagnostics`).

## 4. Evidence and close-out

- Save to `<CAPTURES_DIR>/<pass>/windows/`: XR captures, `stats.txt` (per view: refresh rate, app GPU ms, missed
  submits, ASW, draw calls/tris, GC B/frame), PC spec line.
- Add one row per view to the `<PERF_DOC>` "Measurements" table (date, build, target pcvr, view, GPU ms, CPU ms,
  missed frames, evidence path); over budget → skill `performance`.
- Tick the [Windows] line only with these numbers; otherwise leave `PENDING Windows` and say what is missing.
- Never report a frame rate you did not measure on the reference PC.
