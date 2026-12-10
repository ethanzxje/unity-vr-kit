using System;
using System.IO;
using __NAMESPACE__.Core.Save;
using UnityEngine;

namespace __NAMESPACE__.Core.Settings
{
    /// <summary>
    /// Loads and saves <see cref="GameSettings"/> as JSON (atomic write). A missing or unreadable file gives the
    /// defaults and says so through <see cref="LastLoadWasReset"/>, so the UI can tell the player.
    /// </summary>
    public sealed class GameSettingsStore
    {
        private readonly string path;

        public GameSettingsStore(string directory, string fileName = "settings.json")
        {
            if (string.IsNullOrEmpty(directory))
            {
                throw new ArgumentException("Settings directory is empty.", nameof(directory));
            }
            path = Path.Combine(directory, fileName);
        }

        /// <summary>True when the last <see cref="Load"/> found an unreadable file and fell back to defaults.</summary>
        public bool LastLoadWasReset { get; private set; }

        /// <summary>Read the settings, or the defaults when there is no file yet.</summary>
        public GameSettings Load()
        {
            LastLoadWasReset = false;
            if (!AtomicFile.TryReadAllText(path, out string json))
            {
                return GameSettings.CreateDefault();
            }
            try
            {
                GameSettings s = JsonUtility.FromJson<GameSettings>(json);
                if (s != null)
                {
                    s.Sanitize();
                    return s;
                }
            }
            catch (ArgumentException)
            {
                // Malformed JSON: fall through to the defaults below.
            }
            LastLoadWasReset = true;
            return GameSettings.CreateDefault();
        }

        /// <summary>Sanitize and write the settings.</summary>
        public void Save(GameSettings settings)
        {
            if (settings == null)
            {
                throw new ArgumentNullException(nameof(settings));
            }
            settings.Sanitize();
            AtomicFile.WriteAllText(path, JsonUtility.ToJson(settings, true));
        }
    }
}
