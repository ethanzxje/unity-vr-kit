---
paths:
  - "Assets/**/*.unity"
  - "Assets/**/*.prefab"
  - "Assets/**/*.asset"
  - "Assets/**/*.meta"
  - "ProjectSettings/**"
  - "Packages/**"
  - "Assets/XR/**"
  - "Assets/Plugins/**"
---

# Unity asset, settings and package rules

Use skill `unity-authoring` for scenes/prefabs/ScriptableObject assets; settings and packages through the Editor API.
A PreToolUse hook denies edits to `.meta`/generated files and asks before raw edits of scenes, prefabs and settings.

- **Never hand-edit YAML** of `.unity`/`.prefab`/`.asset`: fileIDs and GUIDs break silently. Build them with an
  idempotent C# builder in `<BUILDERS_DIR>/` (values: `.claude/project.env`) run via `unity command script eval`,
  or with `unity command gameobject|component|prefab|material ...` for one-off changes, then save.
- Generated scenes are recreated by their builder (`<SCENE_BUILD_ALL>`) — change the builder, not the scene.
- `.meta` files: never create, edit or delete by hand. Unity writes them on import. Move/rename/delete assets with
  `unity command asset move|delete` so the GUID follows. Commit every asset together with its `.meta`
  (the kit lint with `--meta` checks orphans, duplicates and untracked metas).
- Never touch `Library/`, `Temp/`, `Logs/`, `UserSettings/`, `*.csproj`, `packages-lock.json`.
- Do not overwrite or close a scene the user has open with unsaved changes; builders refuse to (check
  `unity command scene list_open` → `isDirty`).
- Project/XR settings: change them through the Editor API (`unity command settings ...`, `script eval` with
  `PlayerSettings`/`OpenXRSettings`) only for an approved roadmap item; review the `ProjectSettings/` diff before
  committing and explain each changed line.
- Packages: adding/upgrading/removing needs the user's OK (CLAUDE.md). Keep all Meta packages on one matching version
  (see `Packages/manifest.json`); `unity command package add --name <id>@<version> --confirm true`.
- If the `unity` CLI fails or the Editor is in Safe Mode (compile errors), fix the cause or tell the user — never fall
  back to editing asset YAML by hand.
