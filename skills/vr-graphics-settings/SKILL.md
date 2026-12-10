---
name: vr-graphics-settings
model: inherit
effort: medium
description: In-VR graphics settings for a Unity URP VR game (OpenXR + Meta XR SDK; PC VR over Link and/or Quest standalone, per TARGET) — presets Low/Medium/High/Ultra with a first-launch auto pick, per-setting rows (render scale, MSAA, shadows, LOD/view distance, textures, effects, water/clouds quality), dynamic resolution by GPU frame time, apply-behind-a-fade for settings that reallocate, "keep these settings? 10 s" revert, the refresh rate (read-only over Link, selectable on Quest standalone), foveation on Quest, a world-space panel driven by ray/poke, saved per machine. Use when adding or changing graphics options, quality tiers, performance scaling or the settings menu's graphics page, e.g. "add graphics settings", "quality presets", "game too heavy on my PC", "add a render scale slider".
when_to_use: graphics settings, quality settings, quality presets, render scale, MSAA option, shadow quality, view distance, dynamic resolution, performance settings, settings menu graphics
---

# VR graphics settings

`<KEY>` = value in `.claude/project.env` (the project profile). Facts and sources: `reference.md` next to this file.
Work through skill `game-feature` (logic test-first, builders, verify); frame timing is `[Windows]` (`pcvr-link`) or
`[Quest]` (`quest-standalone`).

## Per target (`TARGET` = pcvr | quest | both)

| Topic | pcvr (Link / SteamVR) | quest (standalone) |
|---|---|---|
| Presets | Low…Ultra, picked by a GPU benchmark | fewer rows; one tuned preset per headset model (3 / 3S) is often enough — the hardware is known |
| Refresh rate | read-only, set in the Link app | selectable row: values from `OVRManager.display.displayFrequenciesAvailable`, set with `OVRPlugin.systemDisplayFrequency` (Meta "Set display refresh rate"; Quest 3: 72/80/90/96/100/120; Quest 3S: 72/80/90/120, 96/100 display-dependent); the frame budget in `<PERF_DOC>` follows it |
| Foveation | n/a over Link (check with `xr-docs-research`) | row Off/Low/Medium/High via `OVRManager.foveatedRenderingLevel`, optional `useDynamicFoveatedRendering` (Meta FFR page) |
| Render scale / MSAA | rows as below | narrower range; MSAA 4x is usually the default on tiled GPUs (inference — measure with `performance`) |
| Storage | per machine (the GPU varies) | per device |

`both`: one settings model, the applier skips rows the running platform does not have (`#if UNITY_ANDROID` or a
runtime platform check); tests cover both row sets.

## Model

- `GraphicsSettings` (plain C#, serializable, versioned): `Preset` + per-setting values. `GraphicsPresets` maps a
  preset to values; changing one row turns the preset into `Custom`. Defaults and budgets come from `<PERF_DOC>`.
- `GraphicsSettingsRules` (plain C#, tested) classifies each setting: **Live** (apply now) or **Reallocating** (apply
  behind a fade, then ask "Keep? 10 s" and revert on timeout) — table in `reference.md` §1.
- `GraphicsSettingsApplier` (thin MonoBehaviour) is the only code that touches the URP asset, `QualitySettings`,
  `XRSettings`, renderer features and Volume overrides; game systems with their own tiers (water, clouds, vegetation)
  read the value through an event channel and switch shader keywords / LOD themselves.
- Storage: one JSON file per machine in `Application.persistentDataPath` (versioned, reset-able), not in the save
  game — the same save moves between PCs, the GPU does not.

## Rows (start set; drop what the game does not have)

| Row | Values | Type |
|---|---|---|
| Preset | Low / Medium / High / Ultra / Custom | — |
| Resolution (render scale) | 0.8 – 1.6 | Reallocating |
| Dynamic resolution | Off / On (target = refresh rate) | Live |
| Anti-aliasing | Off / MSAA 2× / 4× | Reallocating |
| Shadows | Off / Low / Medium / High (distance, cascades, resolution) | Live (resolution: Reallocating) |
| View distance | LOD bias, far impostor distance, terrain detail | Live |
| Textures | Full / Half | Reallocating |
| Effects | bloom, SSAO, volumetric light/fog on/off | Live |
| Water / clouds / vegetation | game tiers (Low…Ultra) | Live (keyword switch) |
| Refresh rate | pcvr: read-only "90 Hz — change in the Meta Horizon Link app"; quest: selectable (table above) | Live (quest) |
| Performance overlay | Off / On (GPU ms, missed frames) | Live |

## Rules

1. Never change a Reallocating setting during play: fade to black (comfort rule: scene changes through a fade), apply,
   wait 2 frames, fade in, then the keep/revert prompt.
2. Dynamic resolution uses `XRSettings.renderViewportScale` (no reallocation) driven by measured GPU frame time with
   hysteresis; never per-frame `renderScale` changes. Check `appliedRenderViewportScale`.
3. The panel is world-space, placed once in front of the player when opened (never head-locked), readable at its
   distance (`reference.md` §4); ray for the panel, poke when it is within reach. Input through `<INPUT_GATEWAY>`.
4. While the menu is open the world keeps rendering behind it, so Live changes preview immediately.
5. First launch: pick a preset from a short benchmark (fixed view, 5–10 s, GPU frame time vs the refresh-rate budget),
   seeded by GPU name/VRAM; the player can always override. Re-offer when the GPU changes.
6. Zero allocations while the menu is closed; the applier does nothing per frame except the dynamic-resolution
   controller.

## Acceptance

- Unit tests: preset ↔ values round trip; editing a row → Custom; Live/Reallocating classification; JSON version
  upgrade keeps unknown fields at defaults; revert restores the exact previous values.
- Scripted Play mode: every row applies and reads back (URP asset / QualitySettings / XRSettings); a Reallocating
  change happens only inside a fade; revert after 10 s without input.
- `[Windows]` over Link: each preset holds the refresh rate on the reference PC (`<PERF_DOC>` numbers: GPU ms, 0
  missed frames over 2 min at the heaviest view); Low runs on the minimum PC; no hitch > 1 frame on Live changes.
