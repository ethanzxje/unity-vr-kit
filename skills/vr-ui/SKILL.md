---
name: vr-ui
model: inherit
effort: medium
description: Menus, HUD, onboarding and text for a Unity VR game — world-space panels (UGUI world-space Canvas with Meta Interaction SDK ray/poke, or UI Toolkit world space where it fits), placement and readable sizes, main / pause / settings menus, pause on headset removed or focus lost, recenter, onboarding that teaches by doing, localization with Unity Localization string tables, accessibility options, menus built by builders and tested by scenarios. Use when adding or changing any UI, tutorial or player-facing text, e.g. "add a pause menu", "the settings panel is hard to read", "pause when the headset comes off", "make a tutorial for grabbing", "translate the game to Vietnamese".
when_to_use: UI, menu, main menu, pause menu, settings menu, HUD, world space UI, canvas, ray interaction, poke, tutorial, onboarding, localization, translation, string table, subtitles, accessibility, recenter, focus lost
---

# VR UI (world-space, readable, testable)

`<KEY>` = value in `.claude/project.env` (the project profile). Screens, onboarding steps, accessibility options and
languages: `<UI_DOC>`; text distance limits: `<COMFORT_DOC>`. Code through `game-feature`; panels and prefabs by
builder (`unity-authoring`). Graphics page of the settings menu: skill `vr-graphics-settings`.

## Stack

| Part | Default | Source / status |
|---|---|---|
| Panel | UGUI Canvas, render mode World Space | Meta ISDK canvas integration requires `PointableCanvas` + `GraphicRaycaster` per canvas |
| Ray / poke | ISDK `RayInteractable` (far) and `PokeInteractable` (near) forwarding to the canvas's `PointableCanvas` | Meta "Unity ISDK Canvas Integration" |
| Event system | one `EventSystem` with `PointableCanvasModule` (first component or Exclusive Mode); never on a canvas | Meta ISDK troubleshooting page |
| UI Toolkit | World Space render mode on the Panel Settings asset (Unity 6.2+) | ISDK input support for it: confirm with `xr-docs-research` before choosing it |
| Text | TextMeshPro with SDF fonts per language; shader on the XR allowlist (lint XR001) | |
| Strings | Unity Localization (`com.unity.localization`): string tables, `LocalizedString` (+ `StringChanged`), Localize String Event | lint CS032: no hard-coded player-facing text |

Setup help (meta-vr plugin): `hz-unity-meta-quest-ui` (world-space canvas, TMP, sizes, viewing distance),
`hz-unity-meta-interaction-sdk` (ray/poke on canvases), `hz-unity-tmp-resources` (TMP essentials, pink/magenta text).
Distances and text sizes still come from `<COMFORT_DOC>` / `<UI_DOC>`.

## Placement and size

- Panels are world-space and placed once in front of the player when opened (yaw from the head, height from the
  head, level horizon), never head-locked; only comfort aids (vignette, fade) are head-locked.
- Distance range and minimum text size come from `<COMFORT_DOC>` / `<UI_DOC>`. Check text by angular size: height
  in degrees = 2·atan(h / 2d). Starting point (inference, confirm in a headset test): body text ≥ 1° at its distance,
  far panels 1–3 m, poke panels within arm's reach (≈ 0.4–0.6 m).
- Buttons sized for the input: poke targets larger than a fingertip plus tracking error; ray targets spaced so a
  shaky ray does not hit neighbors. Hover, press and disabled states visible, with a sound and a light haptic.
- UI renders above world clutter without depth fights; it does not intersect geometry the player cannot move away from.

## Menus and lifecycle

| Panel | Must have |
|---|---|
| Main | play / continue, settings, credits, quit |
| Pause | resume, recenter, settings, restart checkpoint, quit to menu |
| Settings | comfort (turning, vignette, seated mode, height), graphics (`vr-graphics-settings`), audio volumes (`audio`), controls (dominant hand), language, subtitles, accessibility from `<UI_DOC>` |

- Pause when the app loses input focus or the headset is removed: Meta Core SDK `OVRManager.HMDUnmounted` /
  `HMDMounted` events and `OVRManager.hasInputFocus` (Meta "Unity Lifecycle" page); without focus, hide the hands and
  ignore input. With plain OpenXR, use the session state the XR plugin exposes (confirm with `xr-docs-research`).
- Recenter: the runtime's recenter (e.g. `OVRManager.display.RecenterPose()`, Meta OVRInput page) plus re-placing
  open panels; never rotate the rig on its own.
- Opening a menu never moves the player; the world keeps rendering behind it (dim allowed).

## Onboarding

1. Steps from `<UI_DOC>`: one interaction each, show → do → confirm (the step completes on the player's action, not
   on a timer). Text short, voice or diegetic cues preferred.
2. Logic as a plain C# step machine (EditMode tests: order, skip, resume after pause, completion events).
3. Each step has a test seam so a scenario completes the tutorial without a headset.
4. Skippable for returning players; replayable from settings.

## Steps

1. Update `<UI_DOC>` (panel, contents, input, placement, strings) and the feedback matrix rows for UI events.
2. Logic + tests (menu state machine, settings model with versioned save, onboarding steps).
3. Builder makes the panel prefab (canvas, ISDK interactables, layout, localized text components) and wires events.
4. Strings into the tables for every language in `<UI_DOC>`; fonts cover every glyph (scenario checks missing glyphs).
5. Verify: `verify.sh --playmode` + scenario; XR capture of each panel at its distance; headset readability check.

## Acceptance

| Check | Pass |
|---|---|
| Reach | scenario opens every panel and presses every button through the ray seam and the poke seam |
| Text | every label meets the angular size minimum at the panel's distance; no missing glyphs in any language |
| Lifecycle | focus lost / headset removed → paused, hands hidden; regained → resumes only on the player's action |
| Localization | 0 hard-coded strings (lint CS032); every table entry filled for every language |
| Comfort | no head-locked panel; opening/closing never moves the rig |
| Visual | XR capture of each panel shows it in both eyes, readable; `art-reviewer` has no blocking issue |
| GC | 0 B per frame with a menu open and idle |
