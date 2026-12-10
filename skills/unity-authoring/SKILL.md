---
name: unity-authoring
model: inherit
effort: medium
description: Create or change Unity scenes, prefabs, ScriptableObject data assets and materials for a Unity game without hand-editing YAML — idempotent C# builders in the project's builders folder run through the unity CLI, plus CLI commands for one-off edits. Use whenever a scene, prefab, event channel asset, puzzle/chapter data asset or material has to be created, wired or changed.
when_to_use: create scene, edit scene, add object to scene, prefab, ScriptableObject asset, event channel asset, wire references, material, build list, scene builder
allowed-tools: Bash(unity command *) Bash(unity status *) Bash("${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh" *)
---

# Authoring scenes, prefabs and assets by code

`<KEY>` = value in `.claude/project.env` (the project profile).

Unity YAML (`.unity`, `.prefab`, `.asset`, `.mat`, `.meta`) is **never written by hand**: one wrong fileID or GUID
silently breaks references. Two routes, both reviewable and repeatable:

| Need | Route |
|---|---|
| Structure that will be rebuilt or grows (scenes, rigs, prefabs with many parts, chapter layouts, data sets) | **Builder**: static C# method in `<BUILDERS_DIR>/<Thing>Builder.cs`, namespace `<EDITOR_NAMESPACE>.Builders`, run via CLI |
| One-off tweak in an existing object (a field value, add a component, place one prefab) | **CLI**: `unity command gameobject|component|prefab|material|asset ...`, then `unity command scene save` |

Builder to copy from: the one `<SCENE_BUILD_ALL>` lives in (generated scenes, build list, refuses to replace scenes
with unsaved changes).

## Builder rules

1. **Idempotent**: running it twice gives the same result. Scenes: recreate from `NewScene` (generated scenes are owned
   by the builder). Prefabs: build a temp GameObject, `PrefabUtility.SaveAsPrefabAsset(go, path)`, `DestroyImmediate(go)`.
   Data assets: load if it exists, otherwise `AssetDatabase.CreateAsset`, then set fields.
2. **Return a string summary** (what was built, counts) so the CLI caller can read it; throw on bad input.
3. **Wire references through `SerializedObject`** (works for private `[SerializeField]` fields, records undo/dirty):
   ```csharp
   var so = new SerializedObject(component);
   so.FindProperty("itemCollected").objectReferenceValue = AssetDatabase.LoadAssetAtPath<StringEventChannel>(
       "<EVENTS_DIR>/ItemCollected.asset");
   so.ApplyModifiedPropertiesWithoutUndo();   // FindProperty returns null on a typo → check and throw
   ```
4. Prefab instances in scenes: `PrefabUtility.InstantiatePrefab(asset, scene)` (keeps the prefab link), never
   `Object.Instantiate` for authoring.
5. Folders: `AssetDatabase.CreateFolder` (or `unity command asset create_folder`), so they get `.meta` files.
6. After writing assets: `AssetDatabase.SaveAssets()`; scenes: `EditorSceneManager.SaveScene`.
7. New scene → add it to the scene builder's build list (`<PERSISTENT_SCENE>` stays first).
8. Units/axes: meters, Y up, +Z forward; a model's front faces +Z.

## Running

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh"        # compile the builder first
unity command script eval --code 'return <SCENE_BUILD_ALL>();' --project-path . --result-only
unity command scene get_hierarchy --project-path . --result-only     # check the result
```
`script eval` cannot see code that has not been compiled yet: always verify (recompile) after editing a builder.
Before replacing scenes: `unity command scene list_open --result-only` — if a scene `isDirty`, stop and ask the user.

## CLI one-offs (verified commands, unity CLI 1.1)

```bash
unity command gameobject find --name Spawn_01 --project-path . --result-only            # → instanceId, hierarchyPath
unity command component add --target /Environment/Spawn_01 --type BoxCollider --project-path .
unity command component set_field --help                                                # values, ObjectRefs, arrays
unity command prefab instantiate --prefab <CODE_ROOT>/Prefabs/Player.prefab --project-path .
unity command asset create --path <EVENTS_DIR>/ItemCollected.asset --type <NAMESPACE>.Core.Events.StringEventChannel --project-path .
unity command material set_properties --material <CODE_ROOT>/Art/Materials/M_Example.mat --properties '{"_BaseColor":[1,1,1,1]}' --dry-run true --project-path .
unity command scene save --project-path .
```
Batch several mutations with `unity command job batch` (transactional, one Undo step). Read parameters with
`unity command <group> <name> --help` instead of guessing.

## Safe one-off edits

- Fix the property; never delete and recreate a GameObject to "reset" it (references and overrides are lost).
- Before changing a shared asset (material, profile, prefab), find who uses it and say so in the reply.
- `script eval` mutations meant to be reverted by the user: wrap them in one undo group
  (`UnityEditor.Undo.IncrementCurrentGroup()` → `SetCurrentGroupName("…")` → `RegisterCompleteObjectUndo` /
  `RegisterCreatedObjectUndo` → `CollapseUndoOperations(group)`). Builders that regenerate a scene do not need it.

## Checking the result

- `scene get_hierarchy`, `component get_fields --target <path> --component <Type>` (are references set?).
- Screenshot in Play mode (skill `unity-verify` §3) for anything visual; open the PNG and look at it.
- `verify.sh` must stay green (console has no missing-reference errors).
- Data assets (`.asset`) are text: review the git diff — it should only contain the fields you meant to change.
