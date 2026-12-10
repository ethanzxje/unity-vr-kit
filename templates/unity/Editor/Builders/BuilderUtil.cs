using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace __EDITOR_NAMESPACE__.Builders
{
    /// <summary>Helpers every builder uses: folders, load-or-create assets, checked SerializedObject wiring.</summary>
    public static class BuilderUtil
    {
        /// <summary>Create <paramref name="folder"/> (and parents) through the AssetDatabase so it gets a .meta.</summary>
        public static void EnsureFolder(string folder)
        {
            folder = folder.TrimEnd('/');
            if (AssetDatabase.IsValidFolder(folder))
            {
                return;
            }
            int slash = folder.LastIndexOf('/');
            if (slash <= 0)
            {
                throw new ArgumentException($"Folder '{folder}' must be under Assets/.");
            }
            string parent = folder.Substring(0, slash);
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, folder.Substring(slash + 1));
        }

        /// <summary>Load the asset at <paramref name="path"/>, or create it (ScriptableObject) when missing.</summary>
        public static T LoadOrCreate<T>(string path) where T : ScriptableObject
        {
            T asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset != null)
            {
                return asset;
            }
            EnsureFolder(path.Substring(0, path.LastIndexOf('/')));
            asset = ScriptableObject.CreateInstance<T>();
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }

        /// <summary>Set a serialized object reference; throws on a wrong property name instead of failing silently.</summary>
        public static void SetRef(UnityEngine.Object target, string property, UnityEngine.Object value)
        {
            var so = new SerializedObject(target);
            SerializedProperty p = so.FindProperty(property);
            if (p == null)
            {
                throw new InvalidOperationException($"{target.GetType().Name} has no serialized field '{property}'.");
            }
            p.objectReferenceValue = value;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        /// <summary>Set a serialized string field; throws on a wrong property name.</summary>
        public static void SetString(UnityEngine.Object target, string property, string value)
        {
            var so = new SerializedObject(target);
            SerializedProperty p = so.FindProperty(property);
            if (p == null)
            {
                throw new InvalidOperationException($"{target.GetType().Name} has no serialized field '{property}'.");
            }
            p.stringValue = value;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        /// <summary>Throw when any open scene has unsaved changes (a builder must never discard the user's work).</summary>
        public static void RefuseDirtyScenes()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene s = SceneManager.GetSceneAt(i);
                if (s.isDirty)
                {
                    throw new InvalidOperationException(
                        $"Scene '{s.path}' has unsaved changes: save or discard them first (ask the user).");
                }
            }
        }
    }
}
