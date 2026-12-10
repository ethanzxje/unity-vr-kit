---
name: vr-locomotion
model: inherit
effort: high
description: Locomotion and comfort systems for a Unity VR game — teleport (arc, valid targets, blink/fade), snap and smooth turning, smooth locomotion with a comfort vignette, seated mode and height calibration, recenter, boundary awareness, climbing and vehicle notes — every limit from the comfort doc, logic in plain C# with EditMode tests, Meta Interaction SDK locomotion components when the project uses them, and scripted acceptance numbers. Use when adding or tuning how the player moves or turns, e.g. "add teleport", "add snap turn", "smooth locomotion makes people sick", "support seated play", "player clips through walls when walking".
when_to_use: locomotion, teleport, snap turn, smooth turn, smooth locomotion, vignette, tunneling, seated mode, height calibration, recenter, boundary, guardian, climbing, comfort, motion sickness, player movement
---

# Locomotion and comfort

`<KEY>` = value in `.claude/project.env` (the project profile). Every limit (speeds, accelerations, turn angle,
fade times, vignette) comes from `<COMFORT_DOC>`; a missing number → open question with a recommendation, never a
silent default. Work through `game-feature` (logic test-first, builders, verify). Vehicles with physics (boats,
carts): `physics-engineer`; hands: `vr-hands`.

## Options (offer what `<UI_DOC>` lists; defaults from `<COMFORT_DOC>`)

| System | Default design | Meta ISDK building block (when used) |
|---|---|---|
| Teleport | arc from the controller, valid only on flagged surfaces with landing space, short fade/blink, optional facing direction | `TeleportInteractor` (in `TeleportHandInteractor` / `TeleportControllerInteractor`), `TeleportInteractable` (Allow Teleport, Target Point, Face Target Direction) |
| Turning | snap turn (angle from `<COMFORT_DOC>`, starting point 45°); smooth turn as an option | `ControllerTurnerInteractor` + `TurnerEventBroadcaster` (Snap / Smooth) |
| Smooth move | head- or hand-relative, capped speed and acceleration, vignette while moving | `ControllerSlideInteractor` + `SlideLocomotionBroadcaster`; `FirstPersonLocomotor` |
| Vignette | FOV restriction in degrees, on rotation / speed / acceleration | `LocomotionTunneling` with `TunnelingEffect` |
| Seated / height | seated mode raises the virtual floor; height calibration from a standing pose | ISDK comfort page (seated mode) |
| Recenter | runtime recenter (`OVRManager.display.RecenterPose()` with Meta Core SDK) + panel re-placement | — |

Names confirmed on Meta ISDK pages (teleport interaction, locomotion events, slide locomotion setup, locomotion
comfort, character controller). Check that they exist in the installed ISDK version
(`grep -rn "class TeleportInteractor" Library/PackageCache/com.meta.xr.sdk.interaction*/`) before wiring them.
Wiring them (rig, interactors, broadcasters): meta-vr skill `hz-unity-meta-interaction-sdk`; limits still come from
`<COMFORT_DOC>`. Without ISDK, build the same behavior on the plain C# logic below.

## Architecture

- `LocomotionMath` (plain C#): input axis + head/hand yaw + dt + limits → desired velocity and yaw step; speed,
  acceleration and turn caps; dead zones. EditMode tests from the `<COMFORT_DOC>` numbers.
- `TeleportRules` (plain C#): arc samples + hit info → valid/invalid target, landing pose (capsule fits, slope ≤
  limit, not inside geometry).
- One `LocomotionDriver` MonoBehaviour applies results to the rig (character controller or rig root). It is the
  only locomotion code that writes the rig; lint CS040 warns on every rig write outside the classes in `<RIG_WRITERS>`
  (default `RigFollower,LocomotionDriver`) — keep rig writes in those classes. Input through `<INPUT_GATEWAY>`.
- Moves and turns raise event channels (vignette, audio, telemetry) — no direct references between systems.
- Test seams: `SimulateMove(Vector2 axis, float seconds)`, `SimulateTurn(int direction)`, `SimulateTeleport(Vector3 target)`.

## Rules

1. The rig moves or rotates only on the player's input (or a teleport the player chose). No acceleration ramps that
   the player did not ask for; no automatic re-orientation.
2. Teleport and scene changes: fade/blink with the durations in `<COMFORT_DOC>`; the target is validated before the
   fade starts.
3. Collisions: walls stop the player body; when the head physically enters geometry, darken/push the view cue (ISDK
   wall-penetration tunneling or equivalent) — never push the camera.
4. Vertical motion (stairs, slopes, lifts) only within `<COMFORT_DOC>` limits; lifts start on the player's input.
5. Boundary: never place required interactions where a standing player must walk beyond a small playspace unless the
   concept says room-scale; recenter available from the pause menu.
6. Climbing/vehicles: the world moves with the hands/vehicle the player controls (closed loop); no camera shake;
   vehicle comfort settings decide how much pitch/roll reaches the view (`<COMFORT_DOC>`).

## Acceptance (scripted, numbers in the report)

| Check | Pass |
|---|---|
| Speed / acceleration | full-stick `SimulateMove` for 5 s: max speed and max acceleration ≤ `<COMFORT_DOC>` caps |
| Turn | `SimulateTurn` once: yaw change = snap angle ± 0.5°; no roll/pitch change ever (sampled each frame) |
| No unrequested motion | 30 s idle: rig position and yaw drift ≤ 1 mm / 0.1° (starting point) |
| Teleport | invalid targets (wall, steep slope, no headroom) rejected; valid target lands within 0.05 m; fade in/out times match |
| Vignette | engages above the configured speed/turn rate; off at rest |
| Seated / height | seated mode: eye height within ± 0.05 m of the design height (starting point) |
| GC | 0 B per frame while moving |
| `[Windows]` / `[Quest]` | headset run: comfort survey in the next playtest (`playtest`), no sickness reports above the target |
