using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace __EDITOR_NAMESPACE__.Build
{
    /// <summary>
    /// Player builds for the profile's BUILD_ENTRY: <c>Build("windows" | "android", development)</c> returns a
    /// one-line summary or throws with the build errors. Output: Builds/windows/&lt;product&gt;.exe or
    /// Builds/android/&lt;product&gt;.apk (git-ignored). Scenes = the enabled build list (SceneBuilder writes it).
    /// Switching target platform reimports assets and can take minutes. Version and signing are set by skill release.
    /// </summary>
    public static class BuildScript
    {
        public const string OutputRoot = "__BUILDS_DIR__";

        public static string Build(string target, bool development)
        {
            BuildTarget buildTarget;
            BuildTargetGroup group;
            string folder;
            string extension;
            switch ((target ?? "").ToLowerInvariant())
            {
                case "windows":
                    buildTarget = BuildTarget.StandaloneWindows64;
                    group = BuildTargetGroup.Standalone;
                    folder = "windows";
                    extension = ".exe";
                    break;
                case "android":
                    buildTarget = BuildTarget.Android;
                    group = BuildTargetGroup.Android;
                    folder = "android";
                    extension = ".apk";
                    // Quest side-loading and the Meta store take an APK, not an app bundle.
                    EditorUserBuildSettings.buildAppBundle = false;
                    break;
                default:
                    throw new ArgumentException($"Unknown build target '{target}': use windows or android.");
            }

            string[] scenes = EnabledScenes();
            if (scenes.Length == 0)
            {
                throw new InvalidOperationException("Build list is empty: run the scene builder first.");
            }
            string product = SafeName(PlayerSettings.productName);
            string dir = Path.Combine(OutputRoot, folder);
            Directory.CreateDirectory(dir);
            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = Path.Combine(dir, product + extension),
                target = buildTarget,
                targetGroup = group,
                options = development ? BuildOptions.Development | BuildOptions.ConnectWithProfiler : BuildOptions.None,
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary s = report.summary;
            if (s.result != BuildResult.Succeeded)
            {
                throw new InvalidOperationException($"Build {s.result}: {report.SummarizeErrors()}");
            }
            // tools/build/build.sh reads the BuildResult name ("Succeeded") from this line.
            return $"{s.result} {folder} {(development ? "development" : "release")} {options.locationPathName} " +
                   $"{s.totalSize / (1024f * 1024f):F1} MB in {s.totalTime.TotalSeconds:F0} s, " +
                   $"{s.totalWarnings} warning(s), version {PlayerSettings.bundleVersion}";
        }

        private static string[] EnabledScenes()
        {
            var list = new List<string>();
            foreach (EditorBuildSettingsScene scene in EditorBuildSettings.scenes)
            {
                if (scene.enabled)
                {
                    list.Add(scene.path);
                }
            }
            return list.ToArray();
        }

        private static string SafeName(string name)
        {
            foreach (char c in Path.GetInvalidFileNameChars())
            {
                name = name.Replace(c, '_');
            }
            return string.IsNullOrWhiteSpace(name) ? Application.productName : name;
        }
    }
}
