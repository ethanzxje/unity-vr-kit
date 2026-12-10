using System.Collections;
using __NAMESPACE__.Core.Events;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace __NAMESPACE__.Core.Flow
{
    /// <summary>
    /// The only owner of scene changes (lint CS011). Lives in the persistent scene; loads one content scene at a time
    /// additively, always behind the <see cref="ScreenFader"/>. Other systems request a scene by raising
    /// <c>loadSceneRequested</c> with the scene name; <c>sceneLoaded</c> is raised once the new scene is active and
    /// the view is clear again.
    /// </summary>
    public sealed class GameFlow : MonoBehaviour
    {
        [SerializeField] private ScreenFader fader;
        [SerializeField] private StringEventChannel loadSceneRequested;
        [SerializeField] private StringEventChannel sceneLoaded;
        [Tooltip("Scene loaded at start when no content scene is open yet (empty = stay in the persistent scene).")]
        [SerializeField] private string firstScene = "";

        private string currentScene = "";
        private bool busy;

        /// <summary>True while a scene change (fade, unload, load) is running.</summary>
        public bool IsBusy => busy;

        /// <summary>Name of the active content scene, empty when none.</summary>
        public string CurrentScene => currentScene;

        private void OnEnable()
        {
            if (loadSceneRequested != null)
            {
                loadSceneRequested.Raised += Load;
            }
        }

        private void OnDisable()
        {
            if (loadSceneRequested != null)
            {
                loadSceneRequested.Raised -= Load;
            }
        }

        private void Start()
        {
            // Play pressed with a content scene already open next to the persistent one: adopt it (fast iteration).
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene s = SceneManager.GetSceneAt(i);
                if (s != gameObject.scene && s.isLoaded)
                {
                    currentScene = s.name;
                    SceneManager.SetActiveScene(s);
                    break;
                }
            }
            if (currentScene.Length > 0 || string.IsNullOrEmpty(firstScene))
            {
                StartCoroutine(fader.FadeTo(0f));
                return;
            }
            Load(firstScene);
        }

        /// <summary>Change to <paramref name="sceneName"/> behind a fade. Ignored (with a warning) while busy.</summary>
        public void Load(string sceneName)
        {
            if (busy)
            {
                Debug.LogWarning($"GameFlow: '{sceneName}' requested while a scene change is running; ignored.");
                return;
            }
            StartCoroutine(LoadRoutine(sceneName));
        }

        private IEnumerator LoadRoutine(string sceneName)
        {
            busy = true;
            yield return fader.FadeTo(1f);
            if (Application.CanStreamedLevelBeLoaded(sceneName) == false)
            {
                // Not in the build list: stay where we are, visibly, instead of leaving the player in black.
                Debug.LogError($"GameFlow: scene '{sceneName}' is not in the build list (run the scene builder).");
                yield return fader.FadeTo(0f);
                busy = false;
                yield break;
            }
            if (currentScene.Length > 0)
            {
                AsyncOperation unload = SceneManager.UnloadSceneAsync(currentScene);
                while (unload != null && !unload.isDone)
                {
                    yield return null;
                }
            }
            AsyncOperation load = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Additive);
            while (load != null && !load.isDone)
            {
                yield return null;
            }
            SceneManager.SetActiveScene(SceneManager.GetSceneByName(sceneName));
            currentScene = sceneName;
            yield return fader.FadeTo(0f);
            busy = false;
            if (sceneLoaded != null)
            {
                sceneLoaded.Raise(sceneName);
            }
        }
    }
}
