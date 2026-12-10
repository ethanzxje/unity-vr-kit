---
paths:
  - "Assets/**/*.cs"
  - "Assets/**/*.asmdef"
---

# C# rules (Unity VR game)

`<KEY>` = value in `.claude/project.env` (the project profile).

Enforced automatically: the kit's lint (`tools/lint/lint.py` in the unity-vr-kit plugin, or `LINT` in the profile) runs after every Edit/Write of a `.cs`/`.asmdef` (PostToolUse hook) and in
`verify.sh`. Lint errors must be fixed, not suppressed; suppress a warning only with `// lint-ignore <RULE> <reason>`.
Architecture background: `<ARCH_DOC>`.

## Where code goes

| Kind | Folder | Namespace | Assembly |
|---|---|---|---|
| Runtime module | `<CODE_ROOT>/Scripts/<Module>/` | `<NAMESPACE>.<Module>[.Sub]` | `<NAMESPACE>.<Module>` |
| Editor tools, builders | `<CODE_ROOT>/Editor/` | `<EDITOR_NAMESPACE>[.Sub]` | `<EDITOR_NAMESPACE>` |
| EditMode tests | `<CODE_ROOT>/Tests/EditMode/<Module>/` | `<NAMESPACE>.<Module>.Tests` | `<NAMESPACE>.Tests.EditMode` |
| PlayMode tests | `<CODE_ROOT>/Tests/PlayMode/<Module>/` | `<NAMESPACE>.<Module>.Tests` | `<NAMESPACE>.Tests.PlayMode` |
| Experiments | `<SCRATCH_ROOT>/` (delete afterwards) | any | none |

- New module: the kit's `tools/unity/new_module.py <Module> --refs Core[,Other]` (skill `game-feature`) — never hand-write asmdef JSON.
  Package assemblies (`--packages`): look the name up in `Library/PackageCache/<pkg>@*/**/*.asmdef`, do not guess.
- Module dependencies point one way (`Core` ← everything). A cycle = wrong design: move the shared type to `Core` or
  talk through an event channel.
- Never name a namespace `…Editor` (it shadows `UnityEditor.Editor`) — hence `<EDITOR_NAMESPACE>`.

## Unity gotchas that break builds or data (lint IDs in brackets)

- A `MonoBehaviour`/`ScriptableObject` must live in a file with exactly its class name [CS003], one per file.
- `UnityEditor` in runtime code compiles in the Editor and **fails the player build** [CS060]. Wrap editor-only code
  in `#if UNITY_EDITOR … #endif` or move it to `<CODE_ROOT>/Editor/`.
- Unity `null`: destroyed `UnityEngine.Object`s compare `== null` but are not C# null. Never use `?.`, `??`, `is null`
  or pattern matching on Unity objects; use `if (obj != null)` / `if (obj)`.
- Renaming a serialized field loses its data in every scene/prefab/asset: add
  `[FormerlySerializedAs("oldName")]` (`UnityEngine.Serialization`) in the same change.
- Serialized fields: `[SerializeField] private` (not public fields); Unity does not serialize properties, dictionaries,
  interfaces or static fields. Use `[field: SerializeField]` for auto-properties only when necessary.
- Do not use constructors or field initializers that touch the Unity API in MonoBehaviours; use `Awake`
  (own setup) → `OnEnable` (subscribe) → `Start` (talk to others). Unsubscribe in `OnDisable` (event channels).
- Static state survives Play sessions when domain reload is off: reset it in
  `[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]`, or avoid statics.
- Physics in `FixedUpdate` (use `Time.fixedDeltaTime` semantics); input, haptics, visuals in `Update`.

## Architecture (`<ARCH_DOC>`)

- Logic = plain C# classes (no `MonoBehaviour`, ideally no `UnityEngine` beyond math types) with EditMode tests.
  MonoBehaviours are thin bridges: read inputs → call the logic → apply outputs.
- Systems talk through ScriptableObject event channels (`<NAMESPACE>.Core.Events.EventChannel<T>`; concrete channel =
  empty sealed subclass in its own file; assets in `<EVENTS_DIR>/`). No `Find*` [CS010], no singletons
  [CS014], no `DontDestroyOnLoad` [CS013] (persistent things live in the `<PERSISTENT_SCENE>` scene).
- Only `<SCENE_FLOW_OWNER>`/`SceneLoader` load or unload scenes [CS011], always behind a fade (`ScreenFader`).
- Testability hooks: features that need a headset expose a public seam (e.g. `<Feature>Controller.Simulate<Input>(...)`)
  so Play mode scripts and tests can drive them without XR input.

## Performance (`<PERF_DOC>`) — gameplay must allocate 0 bytes per frame

Per-frame methods (`Update`, `FixedUpdate`, `LateUpdate`, `On*Stay`, …) must not [CS020]: create collections or
arrays, use LINQ, build strings (`$""`, `+`, `string.Format`), call `GetComponent*`/`Camera.main`/`Find*`, compare
`.tag` (use `CompareTag`), use allocating physics queries (use `Physics.*NonAlloc` with a preallocated buffer), start
coroutines, or create closures. Cache in `Awake`. `Debug.Log` only behind a debug flag, never per frame.

## Comfort (`<COMFORT_DOC>`) — blocking

Never write the camera/rig transform except in the classes listed in `<RIG_WRITERS>` (rig follower, player-driven locomotion) [CS040]. No camera shake, bobbing, roll or pitch;
speed, turn rate and stopping within the limits in `<COMFORT_DOC>`; scene changes only through a fade.

## Meta XR / Unity APIs

Before calling an API you are not certain about, confirm it exists in the installed package
(`grep -rn "class OVRInput" Library/PackageCache/com.meta.xr.sdk.core@*/`) or via skill `xr-docs-research`.
Deprecated in ISDK 209: `OneGrabFreeTransformer`/`TwoGrabFreeTransformer` → `GrabFreeTransformer`.
Input: read controllers only through `<INPUT_GATEWAY>` [CS070]; never the legacy `UnityEngine.Input` (`GetAxis`, `GetKey`…) — it reads nothing under OpenXR; use `OVRInput` /
ISDK or the Input System. XR devices: check `InputDevice.isValid` before reading features; tracking origin is set
through the rig, not per script.

## Comments and text

English only [CS030]. XML `<summary>` on public types; comments explain *why*. Player-facing text goes into
Localization String Tables, never hard-coded [CS032].
