---
name: vr-hands
model: fable
effort: medium
description: Physics-based virtual hands for a Unity VR game (Meta XR Interaction SDK + OpenXR) — a tracked controller pose, a rigidbody hand that is driven toward it and collides with the world, a visual hand with finger curl and grab poses, a ghost hand on separation, two-handed grips, holding tools on joints (oar on an oarlock, free double paddle), haptics from joint force. Use when adding or tuning hands, grabbing, held tools or haptics, e.g. "add physics hands", "hands go through the table", "hold the paddle with two hands", "fingers don't curl", "grab feels floaty".
when_to_use: physics hands, virtual hands, hand collision, grab, grip pose, finger curl, two-handed grip, hold oar, hold paddle, ghost hand, haptics, hand jitter
---

# Physics hands (tracked → physics → visual)

`<KEY>` = value in `.claude/project.env` (the project profile). Facts, formulas and sources: `reference.md` next to
this file. **Who does it:** the `physics-engineer` agent (Fable). A main session on another model delegates the whole task to
it (roadmap item, acceptance numbers, files) instead of writing physics code itself. Work through skill `game-feature` (logic test-first, builders, verify).

## Architecture (three layers per hand)

| Layer | What it is | Who moves it |
|---|---|---|
| Tracked pose | controller/hand pose from OpenXR / Meta XR SDK | the runtime, never game code |
| Physics hand | `Rigidbody` + a few primitive colliders on its own layer (`Hands`) | a drive in `FixedUpdate` toward the tracked pose (velocity or PD, clamped) |
| Visual hand | the skinned hand mesh, fingers posed by curl or a grab pose | follows the physics hand; a ghost hand shows the tracked pose when they separate |

- Meta Interaction SDK does selection, grab detection and grab poses (`HandGrabInteractor`/`HandGrabInteractable`,
  `HandGrabPose`, `SyntheticHand`, controller-driven hands + `FingerRawPinchInjector`). Its hand grab is
  **physics-less**: a hand that is blocked by geometry is ours to build (`reference.md` §2). Setting up and wiring
  ISDK (interactors on hands/controllers, grabbables, hand grab poses): meta-vr skill `hz-unity-meta-interaction-sdk`;
  the physics layer on top follows this skill.
- Held objects attach to the **physics hand by a joint** (ConfigurableJoint/FixedJoint), never by parenting: the held
  object then pushes back, collides, and gives the force used for haptics.
- Tools on a pivot: an oar is a rigidbody on a hinge/ConfigurableJoint at the oarlock, gripped by one or two hand
  joints; a free paddle is one rigidbody gripped by two hand joints. Blade/tool forces come from the game's own physics skill (e.g. `boat-physics` in the kit's `extras/`).

## Rules

1. Input goes through `<INPUT_GATEWAY>` (lint CS070): finger curl (trigger, grip, thumb touch) is read there and passed
   in as values — the hand code never calls `OVRInput` or reads devices itself.
2. The drive is plain C# (`HandDriveMath`: target pose + current state + dt → linear/angular velocity or acceleration,
   clamped) with EditMode tests; the MonoBehaviour only applies it in `FixedUpdate`.
3. Fixed timestep = the display rate or a multiple (`Time.fixedDeltaTime = 1 / 90` at 90 Hz); `Rigidbody.interpolation
   = Interpolate` on hands and held objects; collision detection Continuous Speculative for hands.
4. Layer matrix: `Hands` ignores the player body, the other hand's colliders while both grip the same object, and the
   vehicle the player sits in; it collides with world, props and held tools.
5. Separation policy is a tuned number in `<COMFORT_DOC>`: above the ghost threshold show the ghost; above the hard
   limit release the held object and snap the physics hand to the tracked pose (no interpolation through walls).
6. Haptics amplitude from the grip joint force (`currentForce`), dead band + smoothing, sent once per fixed step;
   zero allocations (no LINQ, no new arrays, cached haptic clips).
7. Never move the camera rig because a hand is blocked (comfort rule). Hands never push the player.

## Steps

1. Read `<COMFORT_DOC>` and `<ARCH_DOC>`; note the separation limits and haptics settings (add them if missing).
2. `HandDriveMath` + tests: converges to the target, respects max speed, shortest-arc rotation (q and −q), stable at
   dt = 1/90 and 1/45, no NaN at zero dt.
3. Builder: hand prefab (rigidbody, colliders, layer, ISDK interactors, visual hand, ghost hand), layer matrix, physics
   settings (fixed timestep, solver iterations for hands and held tools). No hand-edited YAML (`unity-authoring`).
4. Grab: ISDK selects; on select create the grip joint between physics hand and the object at the `HandGrabPose`
   anchor; on release destroy it (pooled joints or enable/disable to stay allocation-free).
5. Two hands / tools: second grip joint on the same rigidbody; oar = pivot joint + grip joints; check that the oar
   cannot leave its oarlock and that the hands cannot pull it through the hull.
6. Fingers: curl blend from the gateway values; a grab pose overrides it while held; hand tracking (optional) uses
   ISDK hands with the same physics layer.
7. Scripted Play mode checks (see Acceptance), then `[Windows]` feel test over Link (`pcvr-link`).

## Acceptance (scripted, numbers in the report)

- Separation |physics − tracked| sampled every fixed step in free motion: p99 ≤ the `<COMFORT_DOC>` limit (start at
  50 mm); after contact ends it recovers to ≤ 5 mm within the set time.
- Penetration: `Physics.ComputePenetration` depth hand vs static colliders ≤ 5 mm; no tunnelling in a 3 m/s sweep
  into a 2 cm wall.
- Grab: 20/20 scripted grabs select and hold; the held object follows within the separation limit.
- Held oar/paddle: pivot error ≤ 1 mm; no joint explosion when both hands pull apart at full speed.
- 0 B GC allocation per frame over a 600-frame run (Profiler); hand cost in the frame budget of `<PERF_DOC>`.
- `[Windows]`: grab, hold, push a wall, row 2 min over Link — no jitter visible, haptics match water contact.
