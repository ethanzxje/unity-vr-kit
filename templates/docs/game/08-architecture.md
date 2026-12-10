# Architecture (always on for code)

## Conventions

- Logic in plain C# classes with EditMode tests; MonoBehaviours are thin bridges (read input → call logic → apply).
- Systems talk through ScriptableObject event channels (`<NAMESPACE>.Core.Events`), assets in `<EVENTS_DIR>`.
- One asmdef per module under `<CODE_ROOT>/Scripts/<Module>/`; dependencies point to `Core`.
- Only `<SCENE_FLOW_OWNER>` loads/unloads scenes, always behind the `ScreenFader`.
- Controllers are read only through `<INPUT_GATEWAY>`.
- Scenes, prefabs and data assets are built by idempotent builders in `<BUILDERS_DIR>`.

## Modules

| Module | Owns | Depends on | Events raised / listened |
|---|---|---|---|
| Core | event channels, fader, scene flow, save, settings, telemetry | — | |

## Scenes

| Scene | Built by | Contents | Loaded when |
|---|---|---|---|
| `<PERSISTENT_SCENE>` | SceneBuilder | XR rig, fader, audio, game flow | always (first in the build list) |

## Save data

Versioned JSON in `Application.persistentDataPath`; what is saved, when (checkpoints), migration rules per version.

## Test seams

| Feature | Seam (public member used by scenarios) |
|---|---|
