# Physics hands — reference

Research 2026-12-10 (Unity 6000.3, Meta XR SDK v209, ISDK docs as updated in 2026). "Inference" = standard practice,
not confirmed in a source. Verify version-sensitive API names with skill `xr-docs-research` before use.

## 1. What shipped games show

- Half-Life: Alyx has no arms (playtest result) and is less physics-driven than Boneworks; Valve cited the lack of
  force feedback in headsets; heavy objects need two hands. (uploadvr.com/half-life-alyx-boneworks-physics/)
- Boneworks simulates a full body with IK from head and hands; floating hands stuck to a heavy object "feel jarring"
  without connective art. (uploadvr.com/boneworks-body-vr-game-mechanic)
- Blade & Sorcery modders describe joint-driven hands: a joint pulls the hand to the target, a joint controls rotation,
  and a joint links hand and held item. (hackmd.io/@lyneca/dev-diary-2-climbing)
- Kayak VR: Mirage: each controller stands in for a hand on the paddle; plants, ice and debris react to paddle and
  kayak (gamingnexus.com/Article/7632). Internals not public.
- Common pattern (inference): tracked pose → force-driven physics hand → visual hand (+ ghost at the tracked pose).
  Moving the hand with forces instead of snapping removes slipping and clipping
  (courses.cs.washington.edu/courses/cse493v/25wi/public/report_11.pdf). No public numbers for max separation or mass
  ratios.

## 2. Meta XR Interaction SDK (v20x)

Pages: developers.meta.com/vr/documentation/unity/ — `unity-isdk-hand-grab-interaction`,
`unity-isdk-create-hand-grab-interactions`, `unity-isdk-creating-handgrab-poses`, `unity-isdk-grab-interaction`,
`unity-haptics-apis`, `unity-isdk-touch-hand-grab-interaction`, `unity-isdk-hand-grab-examples-scene`.

- Controller-driven hands: `OVRControllerDrivenHands`; add `FingerRawPinchInjector` for reliable controller grabs
  (trigger/grip).
- Hand grab: `HandGrabInteractor` + `HandGrabInteractable`, per-finger rules, `HandGrabPose` (pose, finger
  locked/constrained/free, optional surface), `SyntheticHand` overrides wrist + joints, `HandGrabStateVisual` wraps the
  fingers. Alignment: AlignOnGrab (default), AttractOnHover, AlignFingersOnHover, None; slippiness 0..1. Palm grab
  start/release thresholds 0.9 / 0.85. **Physics-less.**
- Transformers: `GrabFreeTransformer` (sets Transform, clips through colliders, handles two hands);
  `GrabFreePhysicsTransformer` (sets velocities in FixedUpdate; velocity factor 60, angular 0.6, max linear delta 100,
  max angular delta 200; needs "Kinematic while selected" off); `OneGrabPhysicsJointTransformer` (FixedJoint with
  infinite break force, or a custom ConfigurableJoint — the docs' door-on-hinge case); `TwoGrabRotateTransformer`
  (wheels, valves). `Grabbable._maxGrabPoints` limits hands; throw velocity by RANSAC.
- Touch Hand Grab is experimental and may cost performance.
- Haptics: `OVRInput.SetControllerVibration(frequency, amplitude 0..1, controller)` holds until changed and stops 2 s
  after the last call; parametric/PCM haptics (frequency control) on Touch Pro / Touch Plus and later; Haptics SDK is
  the recommended path; SystemHaptics has Grab/Release patterns.
- Meta recommends the Input System for new projects; OVRInput is legacy (still used by ISDK controller hands).
- Not provided: a rigidbody hand blocked by geometry, separation handling, finger collision (physics transformers move
  the held object, not the hand).

## 3. Drive formulas (Unity, per FixedUpdate)

- Velocity drive (inference, same shape as ISDK's follow):
  `v = ClampMagnitude((targetPos − rb.position) / dt · gain, vMax)`
  `q = targetRot · Inverse(rb.rotation)`; if `q.w < 0` negate `q` (shortest arc); `q.ToAngleAxis(out deg, out axis)`;
  `ω = ClampMagnitude(axis · deg · Deg2Rad / dt · gainRot, ωMax)`. Set `rb.linearVelocity` / `rb.angularVelocity`.
- PD as acceleration (mass-independent): `a = kp·(targetPos − pos) + kd·(targetVel − vel)`;
  `rb.AddForce(a, ForceMode.Acceleration)`; same for torque with the angle-axis error.
- ConfigurableJoint drive: `force = positionSpring·(targetPosition − position) + positionDamper·(targetVelocity −
  velocity)`, capped by Maximum Force; "Use Acceleration" makes it mass-independent; spring must be non-zero; Slerp
  drive for rotation; do not set two linear or two rotational targets at once.
  (docs.unity.com/en-us/engine/6000.6/manual/physics-section/physics-overview/joints-section/create-configurable-joint/)
- Collision detection: Discrete → Continuous Speculative → Continuous / Continuous Dynamic by need; a smaller fixed
  timestep is more stable and costs CPU (Unity 6 manual, physics optimization / frequency). Default 0.02 s; 90 Hz =
  0.0111 s.
- Haptics from force (inference): `amp = Clamp01((|joint.currentForce| − deadband) / Fref)`, smoothed.

## 4. Fingers

- Meta's controller-animation sample drives the animator from `PrimaryIndexTrigger` ("Trigger") and
  `PrimaryHandTrigger` ("Grip"); capacitive `Touch.PrimaryThumbRest` and near-touch exist; ISDK exposes
  `GetFingerPinchStrength()` (developers.meta.com/vr/documentation/unity/controller-animations/, unity-ovrinput).
- Per-finger curl blend (index ← trigger, middle/ring/pinky ← grip, thumb ← thumb touch), overridden by the grab pose
  while held. Hand tracking fallback: ISDK hands + `SyntheticHand`.

## 5. Comfort / feel

- No sourced data on discomfort from hand-controller separation — an open risk; measure it and set the limit in the
  comfort doc.
- Mitigations (inference): visual hand stops at the physics hand or a ghost is shown; soft max-separation snap; heavy
  objects get inertia through a lower velocity cap; two-hand requirement for heavy items; fixed-step drive, not snaps.

## 6. Open references

- Unity-NorthStar (github.com/oculus-samples/Unity-NorthStar), MIT (third-party files keep their own licenses): ISDK,
  hand tracking, Burst Verlet ropes with hand interaction; no physics-hand collision (inference).
- HPTK (github.com/jorgejgnz/HPTK), MIT, archived 2025-01-11: configurable hand physics (Unity 2019–2022).
- MinimalHandPhysics (github.com/unitycoder/MinimalHandPhysics), MIT, outdated Oculus Integration.
- ISDK samples ship with `com.meta.xr.sdk.interaction` (HandGrabExamples scene).
- Paid assets (Auto Hand, Hurricane VR) are references only; do not install without the user's OK.
