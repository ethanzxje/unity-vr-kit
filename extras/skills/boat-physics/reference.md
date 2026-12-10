# Boat physics — reference

Research 2026-12-10. Kerner's article equations are images and part 2 could not be read, so the pressure-drag,
slamming and coefficient details below are marked "inference": verify before hard-coding, then tune by the
acceptance numbers in `SKILL.md`.

## 1. Hull (per-triangle method)

Source: J. Kerner, "Water interaction model for boats in video games" (Game Developer, 2015, parts 1–2):
gamedeveloper.com/programming/water-interaction-model-for-boats-in-video-games (+ `-part-2`).

- Classify each hull triangle by vertex depth: all above → drop; all below → keep; mixed → cut at the waterline (one
  vertex under → 1 triangle; two under → a quad = 2 triangles). Max submerged triangles = 2 × hull triangles, so
  buffers are preallocated. Budget in the article: under 1 ms per boat; vertex and triangle passes parallelize.
- Low triangle counts leave a residual torque (force applied at each triangle centre) and can tip the boat on flat
  water; more triangles cost more. A few hundred triangles for a small boat is inference.
- Hydrostatic (inference, standard): per submerged triangle `F = −ρ·g·h_c·A·n` at the triangle centre (h_c = depth of
  the centre, n = outward normal); Kerner keeps the vertical component. ρ ≈ 1000 kg/m³ fresh, ≈ 1025 sea water.
- Viscous resistance (inference, ITTC friction line): `F_v = ½·ρ·C_F·S_wet·|v|²` against the tangential flow;
  `C_F = 0.075 / (log10(Rn) − 2)²`, `Rn = v·L/ν`, ν ≈ 1e−6 m²/s.
- Pressure drag (inference): with `cosθ = n·v̂_i` per triangle: if cosθ > 0,
  `F = −(C_PD1·v/v_ref + C_PD2·(v/v_ref)²)·A·cosθ^f_P·n`; if cosθ < 0, suction with C_SD1, C_SD2, f_S.
- Slamming (inference): scales with the triangle's rate of change of submerged area/volume, clamped, only for
  triangles entering the water. Start without it.
- Air resistance (inference): `½·ρ_air·C_d·A_proj·v²` on the part above water; wind = air velocity in that term.
- Same force set in a Unity tutorial: blog.habrador.com/2016/05/making-realistic-boat-in-unity-part-2.html.
- Alternatives: voxel hulls (constant cost, discretization jitter); point probes (cheap, stable, no true displaced
  volume); triangles (most accurate, most cost) — ranking is inference.

## 2. Blades (oar, paddle)

- Blade force = drag + lift, both depending on angle of attack; in rowing, lift dominates early and late in the
  stroke and drag mid-stroke (macsphere.mcmaster.ca/handle/11375/8907).
- Measured / CFD lift and drag coefficients of an oar blade (Coppel et al.): ojs.ub.uni-konstanz.de/cpa/article/view/3132,
  link.springer.com/article/10.1007/s12283-009-0026-3 (transient flow differs a lot from steady; quarter-scale flume
  results differ from full scale). Kayak blades: ojs.ub.uni-konstanz.de/cpa/article/view/2874; a K1 CFD study reports
  Cd ≈ 2.0 at 90° and 4 m/s (par.nsf.gov/servlets/purl/10657462).
- Quadratic form `F = ½·ρ·C·A·v²` (rough estimate in US patent 10252134).
- Starting values (inference): Cd (normal) 1.2–2.0, Cl ≈ Cd·sin(2α)/2 or a table, blade area 0.08–0.12 m², recreational
  boat speed 1–2 m/s.
- Relative velocity at a blade point (inference): `v_rel = v_point(oar/paddle body) − v_water(current + wave orbital)`,
  where `v_point = v_body + ω × r` from the rigidbody (`GetPointVelocity`).
- Submerged fraction: `clamp01((h_water − h_tip) / blade_length)` per sample point; recovery in the air gives 0 force
  with no special case.
- Reaction (physics): the blade force acts on the oar/paddle body; a rowboat gets it through the oarlock joint (lever);
  a kayak through the hands and seat. With physics hands, apply each hand-drive force equal and opposite to the boat
  (closed system) — never add separate thrust to the hull.

## 3. Unity (6000.x)

Unity docs (docs.unity.com/en-us/engine/6000.6/script-reference/unityengine/rigidbody/):
- `inertiaTensor` is diagonal about the centre of mass, rotated by `inertiaTensorRotation`; auto from colliders until
  set (`ResetInertiaTensor` restores); zero components act as infinite.
- `centerOfMass` stops auto-updating once set (`ResetCenterOfMass`).
- `interpolation` is off by default; enable for what the player watches (boat, oars, hands); call
  `Physics.SyncTransforms` after moving transforms directly.
- `solverIterations` default `Physics.defaultSolverIterations`; higher = more stable, slower.
- `maxAngularVelocity` default 50 rad/s.
Inference: forces in `FixedUpdate` with `ForceMode.Force`; fixed step 1/90 (one step per frame at 90 Hz) or 1/180 for
stiffer blade/hull coupling; tests advance with `Physics.Simulate` under a fixed step, seeded wave phase and fixed start
pose.

## 4. Waves

- Sample an expensive water model once into a small height map at least the boat's projected size (Kerner).
- Gerstner (inference): CPU sum over the same waves as the shader; find the sample point under a world position by
  2–3 fixed-point iterations; orbital velocity = time derivative of the same sum.
- FFT/GPU water: async readback has latency — or evaluate a small CPU Gerstner set approximating the visible waves.
- Crest (github.com/wave-harmonic/crest, MIT) has a public API for buoyancy and drag; check the current class names
  in its docs before use (not verified here).

## 4b. Waves acting on the boat (research 2026-12-10, physics checked by hand)

Sea model (S2 Airy theory en.wikipedia.org/wiki/Airy_wave_theory; S3 Stewart, Ocean-Wave Spectra, geo.libretexts.org;
S5 GPU Gems ch. 1):
- Dispersion `ω² = g·k·tanh(k·h)`; deep water (h > L/2): `L = 1.56·T²`, `c = 1.56·T`; shallow (h < L/20): `c = √(g·h)`.
- Pierson-Moskowitz (fully developed): `Hs = 0.21·U²/g`, `ω_p = 0.877·g/U`; JONSWAP (fetch-limited, sheltered
  island water) = PM × peak factor γ ≈ 3.3.
- Components from a spectrum: `a_i = √(2·S(ω_i)·Δω_i)`; N equal-energy components: `a_i = (Hs/4)·√(2/N)`. 4–6
  components for physics, periods 0.6–1.6·Tp, directions ±30–45° of the wind, seeded phases (inference).
- Gerstner loops when `Σ Q_i·k_i·a_i > 1` (S5); Stokes breaking `H/L ≈ 1/7` (k·a ≈ 0.45); keep each component at
  k·a ≤ 0.3 (inference).

Forces (S9 Froude–Krylov force, en.wikipedia.org/wiki/Froude%E2%80%93Krylov_force):
- Per-triangle buoyancy against the local wave surface *is* the Froude–Krylov force; diffraction is negligible when the
  hull is much smaller than the wavelength (inference).
- Hydrostatic depth under the surface ignores the `e^{k·z}` decay of wave pressure: error at 0.15 m draft = 5 % at
  L 20 m, 15 % at L 6 m, 38 % at L 2 m (derivation). Fix in the physics sampler: scale each component's amplitude by
  `e^{−k·draft}`, drop components shorter than ~½ boat length.
- The same integral gives surge/sway on wave faces (`−ρ·g·V·∂η/∂x`) for free (derivation).
- Orbital velocity `u = a·ω·e^{k·z}` (S2): ~0.7 m/s in a rough set — the size of rowing speed. Subtract it (and the
  current) in every drag term: `v_rel = v_point − u_orbital − v_current`, or drag fights the waves.
- Stokes drift `ω·k·a²` ≈ 0.03–0.06 m/s: negligible; wind leeway dominates (derivation / inference).
- Radiation damping is why bobbing dies out; games skip added mass and add linear damping instead: heave/pitch
  ζ ≈ 0.3–0.5, roll ζ ≈ 0.08–0.15 (inference). Just Cause 3 also needed heavy, mainly vertical, speed damping because
  hydrostatics alone bounces like a spring (Kerner part 1).
- Wind: `F = ½·ρ_air·C_d·A·|U − v|·(U − v)` on the area above water, C_d ≈ 1, gusts ±30 % over 5–20 s (inference).

Small boat response (derivation for 4 × 1.2 m, 250 kg; formulas S13 metacentric height):
- Natural periods: heave ≈ 0.55 s (0.75 s with added mass), roll ≈ 1.4 s (kayak ≈ 1.1 s), pitch 0.5–0.8 s — all far
  below 2.5–6 s wave periods, so the boat *contours* the sea: heave ≈ wave height, pitch/roll ≈ wave slope.
- Drama comes from steepness and short 1–2 s chop near roll resonance, not from height; long swell feels calm.
- Dominant waves (5–9 m/s) pass under a rowboat (1–2.5 m/s); only short steep waves surf it; broaching emerges from
  per-triangle drag when the bow buries; capsize needs breaking crests about the beam's height (rule of thumb).
- Comfort: vertical-motion sickness peaks at 0.167 Hz and is worst below 0.5 Hz (O'Hanlon & McCauley 1973,
  apps.dtic.mil/sti/pdfs/AD0768215.pdf). Every realistic sea (T 2–6 s) is inside that band: choosing wave periods
  cannot fix it — limit what reaches the camera rig and cap storm slope and vertical acceleration.

Sea states for a rowboat (derivation from PM; WMO sea state 3 is "rough" here):

| State | Wind | Hs | Tp | L | max k·a | orbital u |
|---|---|---|---|---|---|---|
| Calm | 2 m/s | 0.1 m (+ optional 0.15 m swell at 7 s) | 1.6–2.5 s | 4–10 m | 0.1 | 0.1 m/s |
| Moderate | 4.6 m/s | 0.45 m | 3.4 s | 18 m | 0.2 | 0.4 m/s |
| Rough | 7.5 m/s | 1.2 m (+ 0.1 m chop at 2 s, gusts) | 5.5 s | 47 m | 0.3 | 0.7 m/s |

Cheap realism: Kelvin wake half-angle 19.47° (small at rowing speed, Froude ≈ 0.24) as a V foam/normal decal ∝ v²;
bow-slam splash when the bow's downward speed relative to the water exceeds ~1 m/s; oar splashes on blade entry/exit;
shoaling near islands by Green's law `H ∝ h^(−1/4)`, breaking at `H/h ≈ 0.78`, foam there; chop and a current field
near cliffs and headlands (inference except the formulas).

Numerics: semi-implicit Euler is stable for `ω_n·dt < 2` — here ≈ 0.13, so buoyancy is not stiff at 1/90 and needs no
sub-steps (derivation). Damping implicit `v *= 1/(1 + c·dt)`; clamp each drag/slam impulse so it cannot reverse
`v_rel`; evaluate waves at the fixed-step time, never `Time.time`. Unity: "true determinism with PhysX has other
challenges" — tests use tolerances.

## 4c. What shipped games do

| Game / tech | Water | Boat | What they fake |
|---|---|---|---|
| Just Cause 3 (Kerner articles) | height map sampled once around the hull | per-triangle hydrostatics, force below the triangle centre, < 1 ms/boat | heavy vertical damping |
| Atlas (GDC 2019, gpuopen.com) | NVIDIA WaveWorks (spectral) | force buoyancy tried, then a plane fit to the waves driving the ship transform, spring-filtered (server < 10 Hz) | kinematic ride, not forces |
| Sea of Thieves (SIGGRAPH 2018) | FFT ocean + GPU shallow water for splashes | not public | — |
| UE5 Water plugin | time-only Gerstner (cheap, deterministic) | Buoyancy component: sphere pontoons | pontoons approximate volume |
| Unity HDRP Water | FFT; CPU height via an iterative search that can fail | write your own | — |
| Crest (MIT) | GPU FFT; queries are async (lag) | `BoatProbes` force points | boat physics not a focus |
| Al Crepuscolo VR (kayak devlog) | no fluid sim | displaced water over time → thrust + yaw torque | turn torque tuned for sickness, slower reverse, auto-paddle option |
| PreviewLabs rowing (previewlabs.com/rowing-physics) | currents, no waves | oar + boat PhysX bodies, ~50 % more sideways than forward drag | haptics while the blade is in water; rubber-band oar that drops when hands drift apart |
| Kayak VR: Mirage (thevrdimension.com interview) | not public | "creative liberties" with water rushing past the paddle | comfort settings |
| Phantom: Covert Ops (nDreams) | not public | full paddle sim was hard to learn and uncomfortable → input mapped to forces | abstraction |

No public source for AC IV/Skull and Bones, Uncharted 4, Sailwind, Stormworks, Raft or any rowing sim.

Lessons: analytic Gerstner identical on CPU and in the shader (no readback lag); multi-point or per-triangle hull, not
a plane fit, so a narrow boat rolls; damping is required; haptics while the blade is wet; tune turn torque and offer
assists; sea state = ramped parameters with capped physical effect; keep a physics-side wave interface so the water
renderer can change.

## 5. Open references

| Repo | License | Use |
|---|---|---|
| wave-harmonic/crest | MIT | water + buoyancy provider; study probe code |
| Unity-Technologies/BoatAttack | Unity Companion License | study Jobs buoyancy and per-triangle `BoatPhysics.cs`; do not copy |
| Tearth/Real-Ship-Physics | Apache-2.0 | voxel hull buoyancy + drag on a Rigidbody |
| OetenStudio/Unity-WaterBuoyancy | MIT (per search result) | simple floating objects in water volumes |
| corentin-ryr/Boat-Simulation | none | read only (cut-triangle buoyancy) |
| gauravnba/WaterInteractionModel_UE4 | none | read only (Kerner port, slamming missing) |

No open-source kayak or rowing simulator was found.
