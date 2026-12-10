---
name: boat-physics
model: fable
effort: medium
description: Realistic small-boat physics for a Unity VR game — rowboat with oars on oarlocks, kayak with a free double paddle, canoe — hull buoyancy and drag from a submerged proxy mesh, blade forces from relative water velocity (drag + lift, submerged fraction), waves/current/wind coupling that matches the rendered sea, physics hands on the oar/paddle, tuning by scripted numbers. Use when building or tuning boat movement, rowing/paddling feel, buoyancy, capsizing, collisions with rocks/piers, e.g. "make rowing feel real", "the boat feels floaty", "boat tips over on flat water", "paddle too strong".
when_to_use: boat physics, rowing physics, rowboat, two oars, sculling, oarlock, feathering, paddle physics, kayak, canoe, buoyancy, hull drag, oar force, blade force, waves push boat, boat tuning, capsize, realistic rowing, boat hits rock, boat goes through, clipping, tunnelling, collision, boat vs boat, pier, floating props
---

# Realistic boat physics

`<KEY>` = value in `.claude/project.env` (the project profile). Formulas, coefficients and sources: `reference.md`
next to this file — numbers marked "inference" there are starting points to tune, not facts. Hands on the oar/paddle:
skill `vr-hands`. **Who does it:** the `physics-engineer` agent (Fable). A main session on another model delegates the whole task to
it (roadmap item, acceptance numbers, files) instead of writing physics code itself. Work through skill `game-feature` (logic test-first, builders, verify).

## Model (defaults)

| Part | Default | Cheaper fallback |
|---|---|---|
| Hull | 6-DOF `Rigidbody`; per-triangle buoyancy + viscous resistance + pressure drag on a low-poly hull proxy (cut at the waterline) | 8–16 probe points: vertical spring-damper + quadratic drag per axis |
| Blades | 3–5 sample points per blade: drag + lift from the blade's velocity relative to the water, scaled by submerged fraction | 1 point per blade |
| Water | one CPU Gerstner sampler (height, normal, orbital velocity) with the shader's components, amplitudes × e^(−k·draft), components shorter than ½ boat length dropped; current; wind + gusts on the part above water; sea states from a spectrum (`reference.md` §4b) | flat water + current |
| Step | `fixedDeltaTime` = 1 / display rate (1/90); interpolation on the boat, oars and hands; explicit `centerOfMass` and `inertiaTensor` | — |

## Rules

1. **Closed system.** Only the water (and wind, collisions) pushes the boat. The player's hands are driven toward the
   tracked pose *relative to the boat*: every force the hand drive applies to an oar/paddle is applied equal and
   opposite to the boat (seat). Otherwise the player propels the boat by pushing on air.
2. **Blade force where it happens.** The water force acts on the oar/paddle rigidbody at the blade sample points.
   Rowboat: the oar is a lever on an oarlock joint, so the boat gets the reaction through the joint (and the hands
   through rule 1). Kayak: the paddle is held only by the two hand joints. Never also add a "thrust" to the hull.
3. **Same water as the eye.** Buoyancy and blades sample the one wave sampler that matches the rendered sea (parity
   test: CPU height vs shader height at fixed points and times). Gerstner moves points sideways: find the sample point
   by 2–3 fixed-point iterations.
   Refined water (FFT, shore attenuation, wake and ripple sim): skill `vr-environment`, `water-advanced.md` — the
   blade and hull sample points also inject the oar ripples and the wake there (visual only).
4. **Plain C# math, tested.** Hull forces (`HullForces`), blade forces (`BladeForces`) and the wave sampler are plain
   C# with EditMode tests; MonoBehaviours only gather state and call `AddForceAtPosition` in `FixedUpdate`.
5. **Zero allocations.** Preallocate triangle buffers (max submerged triangles = 2 × hull triangles); no LINQ; use
   Burst/Jobs only when the hull pass exceeds ~1 ms per boat on the reference PC.
6. **Damping is part of the model:** implicit linear heave/pitch/roll damping stands in for radiation damping; every
   drag uses `v_rel` minus orbital velocity and current.
7. **Comfort stays a camera choice, not a physics hack.** The simulation is always real; how much of the boat's
   pitch/roll/heave reaches the camera rig is a comfort setting from `<COMFORT_DOC>`. Speed and turn caps, if the game
   keeps any, are documented there as comfort limits.

## Rowboat: one oar per hand (sculling)

The player sits on the thwart; the left hand holds the left oar, the right hand the right oar. Grip (from
`<INPUT_GATEWAY>`) holds and releases; there is no other rowing input. Numbers marked (inference) are starting points.

**Oar and oarlock**
- Each oar is its own `Rigidbody` on a `ConfigurableJoint` at the oarlock pin: linear motion locked (the collar keeps
  the oar from sliding); three angular axes with limits: **sweep** (yaw: catch ≈ −60°, finish ≈ +40° from
  perpendicular, inference), **lift** (pitch: blade from fully buried to ≈ 0.3 m above the water), **feather**
  (roll: 0° square to 90° flat).
- Geometry from the boat in the design docs (inference): oar length ≈ 2.1–2.4 m, inboard (pin → handle end) ≈ 30 % of
  it, span between the pins ≈ the beam at the oarlocks. Handles meet near the boat's centre line at mid-drive.
- Left and right oars ignore each other's colliders (handles overlap in a real sculling stroke, left over right);
  both hands ignore the boat and the other oar (`vr-hands` layer matrix). Oar ↔ world (rocks, pier) stays on.

**The stroke** (all of it from the physics, nothing scripted)
- Catch: handles pushed toward the stern, blade dropped in by raising the hands. Drive: pull the handles toward the
  chest; the blade sweeps through the water and `BladeForces` acts at its sample points. Finish: hands down, blade
  out. Recovery: handles back with the blade feathered, zero force in the air.
- Steering: one oar only → turns; one pulling and one pushing → spin on the spot; pushing both → backing. These need
  no extra code; check them in the acceptance table.
- Feather comes from the wrist roll through the grip joint's angular drive. Assist setting (comfort/accessibility,
  in `<COMFORT_DOC>`): **auto-feather** sets the roll target from the phase (square while the blade is wet or the
  handle moves toward the chest, flat otherwise). It changes only the blade angle; the force still comes from
  `BladeForces`.

**Grip and release**
- Grip joint at the handle's `HandGrabPose`; the oar is never parented to the hand.
- Release (grip let go, or separation above the hard limit in `<COMFORT_DOC>`): the oar stays in its oarlock and
  trails under gravity and water drag, so it can be grabbed again by the handle; it never drops through the hull.
- Haptics per hand from that oar's grip force: a short pulse at the catch (blade enters the water), then amplitude
  from the force while wet, nothing in the air.

**Player position and comfort** (decisions for the user in Phase 0/1: write them as open questions with a
recommendation, then in the gameplay and comfort docs)
- Facing: **stern (real rowing; the player moves backward)** or **bow (push rowing: pushing the handles away moves
  the boat forward)**. Only the seat and rig orientation change; the physics is identical. Stern-facing needs
  navigation help that is not a HUD arrow (landmarks behind, a look over the shoulder, audio from the destination).
- Play posture seated; height calibration puts the oar handles at the player's real resting hand height, re-run from
  the pause menu (`vr-locomotion`).
- How much boat pitch/roll/heave and yaw reaches the camera, and a vignette while turning: rule 7, `<COMFORT_DOC>`.
- An assist that scales the blade coefficients (lighter oars) is allowed as a documented setting; an assist that adds
  thrust to the hull breaks rule 2 and needs the user's decision recorded in the decision log.

## Collisions: the boat never passes through anything (hard requirement)

The boat and its oars must never end up inside or on the far side of **anything solid** — at any speed the game
allows, in any sea state, whatever the player's hands do. A failing check here blocks the item; it is never tuned
away by slowing the boat. "Anything solid" means every class below; each has its own acceptance check.

| Class | Examples | Body |
|---|---|---|
| Static world | rocks, cliffs, shore, seabed/shallows, piers and their piles, buildings, cave walls, the level boundary | collider, no `Rigidbody` |
| Floating / dynamic props | crates, logs, barrels, buoys, debris | `Rigidbody` + colliders |
| Other boats | NPC boats, a second player's boat | `Rigidbody` + colliders, same rules as this boat |
| Moving scenery | lock gates, a drawbridge, a ferry, a moving platform | kinematic `Rigidbody` |

Not solid, by design (each one listed in `<ARCH_DOC>` with its reason): trigger volumes (`isTrigger`: water zones,
checkpoints), visual-only effects (spray, fog, grass, reeds the game lets the boat push through), the player's own
hands and own oars against their own hull (they are joined to the boat; the oarlock limits keep the oar outside the
hull, skill `vr-hands`).

**Only the solver moves the boat.** The boat's position and rotation change only through forces, torques and
collisions in `FixedUpdate`. Never `transform.position/rotation`, `Rigidbody.position/rotation`, `MovePosition`,
`MoveRotation`, a kinematic ride on a wave plane fit, or a teleport while playing — each one skips the collision
solver and puts the hull inside whatever is there. Respawn/reset: behind a fade, to a checked free spot
(`Physics.CheckBox` with the hull bounds against every solid layer), velocities zeroed.

**Layer matrix: the boat collides with every solid layer.** Built by the physics-settings builder, never by hand.
An EditMode test reads `Physics.GetIgnoreLayerCollision(boatLayer, l)` for every layer and fails on any ignored pair
that is not in the "not solid, by design" list. A new layer added later fails the test until someone decides.

**Boat colliders** (built by the builder, on the boat's layer)
- Collision hull ≠ buoyancy proxy: the proxy mesh is for forces only. Collision = a compound of primitives (boxes and
  capsules along keel, bilges and gunwales) or convex `MeshCollider`s (≤ 255 triangles each). A non-convex
  `MeshCollider` is not allowed on a moving `Rigidbody`.
- No gaps a thin object could slip through: largest gap between hull pieces < the minimum thickness (below).
- `collisionDetectionMode = ContinuousDynamic` on the boat (sweeps against static and dynamic bodies);
  `ContinuousSpeculative` on the oars (fast rotation). Interpolation on for both.
- Solver iterations for the boat (`solverIterations` ≈ 10, `solverVelocityIterations` ≈ 4, inference);
  `maxDepenetrationVelocity` ≈ 1–2 m/s so a deep contact separates without launching the boat (inference).
- Physics materials hull ↔ each surface (rock, wood, metal, another hull): dynamic friction ≈ 0.3–0.5, bounciness
  ≈ 0.05–0.15 (inference), so a glancing hit slides along instead of sticking or bouncing high.

**Colliders of everything else**
- Static world (skill `level-design`, built by the level builder): closed, solid volumes — primitives or convex
  pieces for what the boat can reach; a non-convex `MeshCollider` only for big static shapes (cliffs, seabed), never
  a one-sided plane or an open mesh. Collision extends below the waterline down to the seabed.
- Minimum thickness of anything the boat can meet ≥ 2 × (max closing speed × `fixedDeltaTime`) + contact offset — at
  6 m/s and 1/90 s that is ≥ 0.15 m; two boats closing head-on double the speed (≥ 0.3 m or CCD on both). Thinner
  visual parts (pier piles, masts, reeds that are solid) get a thicker collider.
- Dynamic props and other boats: `ContinuousDynamic` when they can reach the boat's speed, else
  `ContinuousSpeculative`; mass ratio between touching bodies ≤ 10 : 1 (inference) — heavier props are kinematic or
  static; colliders closed and convex like the boat's.
- Moving scenery: kinematic, moved only by `MovePosition`/`MoveRotation` in `FixedUpdate` (the solver then pushes the
  boat away); never by `transform`. Crush rule: a kinematic mover cannot push the boat into a static collider (both
  sides are unstoppable, physics cannot solve it) — the mover sweeps its path (`Rigidbody.SweepTest`) and stops or
  reverses when the boat is in the way.
- Coverage: every renderer in the boat's reachable area on a solid-looking layer has a collider, or is in the "not
  solid, by design" list (acceptance below).

**Everything the player does stays closed (rule 1)**
- Hands pushing or rowing toward an obstacle: hand-drive reactions go on the boat, so the player cannot shove it
  through.
- An oar hitting anything solid stops on it (oar collider ↔ every solid layer on); the force reaches the oarlock and
  the hands; above the separation limit the grip releases (skill `vr-hands`) — the oar never passes through, the
  oarlock never breaks.
- The player's real head can still lean over the gunwale into an obstacle: fade the view while the head is inside
  geometry (`<COMFORT_DOC>`); never push the rig back.

**What a hit feels like** (game decisions with the user: bounce/stop, damage, capsize on a hard hit, per class)
- `OnCollisionEnter` on the boat publishes an impact event (relative speed, point, what was hit) through an event
  channel; `OnCollisionStay` a scrape event above a sliding speed. Listeners: impact and scrape sounds, haptics on both hands,
  particles (skill `game-feel`). No camera shake; how much of the jolt reaches the camera is rule 7.

## Steps

1. Read `<COMFORT_DOC>`, `<PERF_DOC>` and the boat section of the design docs; write the acceptance numbers first
   (table below) with the target boat (mass, length, beam, draft, blade area).
2. Wave sampler + parity test against the water shader.
3. `HullForces` + tests: flat-water rest at the expected draft, no drift/spin at rest, pure buoyancy matches ρ·g·V of
   a box hull within 2 %.
4. `BladeForces` + tests: zero force out of the water, force ∝ v², direction opposite the relative velocity normal to
   the blade, lift sign with angle of attack, no NaN at zero velocity.
5. Builder: boat prefab (rigidbody, hull proxy mesh, oarlock joints with the sweep/lift/feather limits or paddle, handle grab poses, layers), collision hull and its
   settings (section "Collisions"), layer matrix, physics materials, physics settings. Then every collision check in
   the acceptance table before any tuning of feel.
6. Scripted Play mode scenarios that row with a recorded or synthetic stroke pattern and print the numbers below.
7. Tune coefficients until every number is in band; record the final values and the evidence in the design docs.
8. `[Windows]`: feel test over Link (`pcvr-link`) — rowing, turning, waves, rocks.

## Acceptance (scripted, values per game in the design docs)

| Check | How |
|---|---|
| Terminal speed | N strokes at a fixed rate → speed in the target band (recreational boats ~1–2 m/s, inference) and plateaued |
| Coast-down | stop rowing → time to 50 % speed in band; monotonic decay |
| Turning | one-sided strokes → yaw rate in band; symmetric strokes → |yaw rate| ≈ 0 |
| Stability | roll impulse → upright again within the set time; no capsize from normal rowing in the calmest sea state |
| Timestep | same scenario at dt 1/45, 1/90, 1/180 → no energy blow-up; speeds agree within tolerance |
| Waves: contouring | wave L ≥ 5 boat lengths → heave/a 0.9–1.1, pitch ≈ k·a ± 15 %; L = ½ boat length → heave/a < 0.3 |
| Waves: decay | roll 10° → below 1° in 3–6 s with ≥ 2 visible swings; dropped from 0.2 m settles < 3 s |
| Sea states | calm roll < 5° for 60 s; moderate beam-on < 15°; no capsize without a breaking crest; storm 120 s: no NaN, |v| < 6 m/s |
| Closed system | hands pushing with the blade out of the water → boat speed change ≈ 0 |
| Rowboat: oarlock | both hands pull apart / push together at full speed → pivot error ≤ 1 mm, sweep/lift/feather inside their limits, no joint explosion |
| Rowboat: feather | same handle path with the blade square vs flat in the water → flat gives ≤ 20 % of the square force; recovery in the air gives 0 |
| Rowboat: steering | left oar only → yaw left at the set rate; one pull + one push → yaw rate higher and |forward speed| ≈ 0; both pushed → speed backward |
| Rowboat: release | let go of one oar mid-drive → oar stays in the oarlock, trails, regrab by the handle works 10/10 |
| Collision: static ram | boat at max speed and at 2 × max speed, head-on into a thick rock, a 0.15 m pier pile, a sharp edge, a wall and the level boundary → hull penetration (`Physics.ComputePenetration`) ≤ 2 cm on every fixed step; never on the far side; repeated at dt 1/45 |
| Collision: glancing | 30° hit at max speed on each static shape → slides along and leaves; no sticking; vertical speed after < 0.3 m/s (no launch) |
| Collision: shallows | row onto the shore and a submerged rock → the hull stops on it (grounds), never sinks into the seabed |
| Collision: props | boat at max speed into a crate, a log lying across its path and a buoy → no body passes through another; the prop is pushed, no explosion (no speed above 2 × the impact speed) |
| Collision: boats | two boats head-on at max speed each, and side-on → penetration ≤ 2 cm, both stay on their own side |
| Collision: moving scenery | a closing gate/drawbridge meets the boat, and pins it against a pier → the mover stops or reverses (crush rule), boat penetration ≤ 2 cm |
| Collision: pinned | current + moderate sea pushing the boat onto a rock and onto another boat for 60 s → penetration ≤ 2 cm, no growing jitter, no NaN |
| Collision: player | hands rowing and shoving toward an obstacle for 10 s at full strength → penetration ≤ 2 cm; oar blade swept into rock, pile, prop and another boat stops at each (penetration ≤ 2 cm, pivot error ≤ 1 mm) |
| Collision: overlap start | boat spawned 5 cm inside a rock and inside another boat → separated within 0.5 s, peak speed ≤ `maxDepenetrationVelocity` |
| Collision: layer matrix | EditMode test: the boat layer ignores no layer outside the "not solid, by design" list |
| Collision: coverage | every renderer in the boat's reachable area has a collider on a solid layer or is on the "not solid" list; a sweep of the hull bounds around each solid object hits its collider |
| Determinism | same seed and start pose → same result within tolerance |
| Cost | hull + blades ≤ the physics budget in `<PERF_DOC>`; 0 B GC per frame |
