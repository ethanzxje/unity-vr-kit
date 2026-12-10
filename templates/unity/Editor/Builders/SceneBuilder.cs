using System.Collections.Generic;
using System.Text;
using __NAMESPACE__.Core.Events;
using __NAMESPACE__.Core.Flow;
using __NAMESPACE__.Core.Telemetry;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace __EDITOR_NAMESPACE__.Builders
{
    /// <summary>
    /// Builds the persistent scene (XR rig, screen fader, game flow, telemetry) and the build list. Idempotent: the
    /// scene is recreated from scratch every run, assets are loaded or created. Run through the unity CLI:
    /// <c>unity command script eval --code 'return __EDITOR_NAMESPACE__.Builders.SceneBuilder.BuildAll();'</c>.
    /// Game builders for content scenes go next to this file and are called from <see cref="BuildAll"/>.
    /// </summary>
    public static class SceneBuilder
    {
        public const string CodeRoot = "__CODE_ROOT__";
        public const string EventsDir = "__EVENTS_DIR__";
        public const string ScenesDir = CodeRoot + "/Scenes";
        public const string PersistentScene = "__PERSISTENT_SCENE__";
        /// <summary>The project's XR rig prefab (Meta OVRCameraRig / XR Origin based), made by project-setup.</summary>
        public const string RigPrefabPath = CodeRoot + "/Prefabs/XRRig.prefab";
        public const string FadeMaterialPath = CodeRoot + "/Art/Materials/M_ScreenFade.mat";
        public const string FadeShader = "__NAMESPACE__/ScreenFade";

        /// <summary>Build everything this builder owns and return a summary for the CLI caller.</summary>
        public static string BuildAll()
        {
            BuilderUtil.RefuseDirtyScenes();
            var log = new StringBuilder();
            BuildPersistent(log);
            UpdateBuildList(log);
            AssetDatabase.SaveAssets();
            return log.ToString();
        }

        private static void BuildPersistent(StringBuilder log)
        {
            var loadRequested = BuilderUtil.LoadOrCreate<StringEventChannel>(EventsDir + "/LoadSceneRequested.asset");
            var sceneLoaded = BuilderUtil.LoadOrCreate<StringEventChannel>(EventsDir + "/SceneLoaded.asset");
            var telemetry = BuilderUtil.LoadOrCreate<TelemetryEventChannel>(EventsDir + "/Telemetry.asset");

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Camera eye = BuildRig(scene, log);

            // Fader: a quad in front of the eye camera; the shader covers each eye's whole view.
            GameObject faderGo = GameObject.CreatePrimitive(PrimitiveType.Quad);
            faderGo.name = "ScreenFader";
            Object.DestroyImmediate(faderGo.GetComponent<Collider>());
            faderGo.transform.SetParent(eye.transform, false);
            faderGo.transform.localPosition = new Vector3(0f, 0f, Mathf.Max(0.3f, eye.nearClipPlane * 2f));
            var faderRenderer = faderGo.GetComponent<MeshRenderer>();
            faderRenderer.sharedMaterial = FadeMaterial();
            faderRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            faderRenderer.receiveShadows = false;
            ScreenFader fader = faderGo.AddComponent<ScreenFader>();

            var flowGo = new GameObject("GameFlow");
            GameFlow flow = flowGo.AddComponent<GameFlow>();
            BuilderUtil.SetRef(flow, "fader", fader);
            BuilderUtil.SetRef(flow, "loadSceneRequested", loadRequested);
            BuilderUtil.SetRef(flow, "sceneLoaded", sceneLoaded);

            var telemetryGo = new GameObject("TelemetryRecorder");
            TelemetryRecorder recorder = telemetryGo.AddComponent<TelemetryRecorder>();
            BuilderUtil.SetRef(recorder, "channel", telemetry);

            // Fixed view for XR captures (kit tools/playmode/capture-xr.sh): standing eye height, looking along +Z.
            // Content scenes add their own CaptureView_<Name> transforms (skill level-design).
            var views = new GameObject("CaptureViews");
            var start = new GameObject("CaptureView_Start");
            start.transform.SetParent(views.transform, false);
            start.transform.localPosition = new Vector3(0f, 1.6f, 0f);

            BuilderUtil.EnsureFolder(ScenesDir);
            string path = ScenesDir + "/" + PersistentScene + ".unity";
            if (!EditorSceneManager.SaveScene(scene, path))
            {
                throw new System.InvalidOperationException($"Could not save {path}.");
            }
            log.AppendLine($"scene {path}: rig, ScreenFader, GameFlow, TelemetryRecorder, CaptureView_Start");
        }

        private static Camera BuildRig(Scene scene, StringBuilder log)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(RigPrefabPath);
            if (prefab != null)
            {
                var rig = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                Camera cam = rig.GetComponentInChildren<Camera>(true);
                if (cam == null)
                {
                    throw new System.InvalidOperationException($"{RigPrefabPath} has no Camera.");
                }
                log.AppendLine($"rig: {RigPrefabPath}");
                return cam;
            }
            // Placeholder until project-setup makes the real rig prefab: renders in XR but has no head tracking.
            var root = new GameObject("XRRig");
            var offset = new GameObject("CameraOffset");
            offset.transform.SetParent(root.transform, false);
            var eyeGo = new GameObject("CenterEyeAnchor");
            eyeGo.transform.SetParent(offset.transform, false);
            eyeGo.tag = "MainCamera";
            Camera eye = eyeGo.AddComponent<Camera>();
            eye.nearClipPlane = 0.05f;
            eyeGo.AddComponent<AudioListener>();
            log.AppendLine($"WARNING placeholder rig without head tracking: create {RigPrefabPath} (skill project-setup)");
            return eye;
        }

        private static Material FadeMaterial()
        {
            Shader shader = Shader.Find(FadeShader);
            if (shader == null)
            {
                throw new System.InvalidOperationException($"Shader '{FadeShader}' not found (is it imported and compiling?).");
            }
            var mat = AssetDatabase.LoadAssetAtPath<Material>(FadeMaterialPath);
            if (mat == null)
            {
                BuilderUtil.EnsureFolder(FadeMaterialPath.Substring(0, FadeMaterialPath.LastIndexOf('/')));
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, FadeMaterialPath);
            }
            mat.shader = shader;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// <summary>Persistent scene first, then every other scene under <see cref="ScenesDir"/> in name order.</summary>
        private static void UpdateBuildList(StringBuilder log)
        {
            var list = new List<EditorBuildSettingsScene>();
            string persistent = ScenesDir + "/" + PersistentScene + ".unity";
            list.Add(new EditorBuildSettingsScene(persistent, true));
            var others = new List<string>();
            foreach (string guid in AssetDatabase.FindAssets("t:Scene", new[] { ScenesDir }))
            {
                string p = AssetDatabase.GUIDToAssetPath(guid);
                if (p != persistent)
                {
                    others.Add(p);
                }
            }
            others.Sort(System.StringComparer.Ordinal);
            foreach (string p in others)
            {
                list.Add(new EditorBuildSettingsScene(p, true));
            }
            EditorBuildSettings.scenes = list.ToArray();
            log.AppendLine($"build list: {list.Count} scene(s), {PersistentScene} first");
        }
    }
}
