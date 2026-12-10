using System;
using System.IO;
using UnityEngine;

namespace __NAMESPACE__.Core.Save
{
    /// <summary>
    /// Reads and writes the save game as versioned JSON in one folder (in the game:
    /// <c>Application.persistentDataPath</c>; in tests: a temp folder). Plain C#: no scene access.
    /// </summary>
    public sealed class SaveStore
    {
        private readonly string path;

        public SaveStore(string directory, string fileName = "save.json")
        {
            if (string.IsNullOrEmpty(directory))
            {
                throw new ArgumentException("Save directory is empty.", nameof(directory));
            }
            path = Path.Combine(directory, fileName);
        }

        /// <summary>Full path of the save file.</summary>
        public string FilePath => path;

        /// <summary>Write the save atomically (the previous save stays as backup).</summary>
        public void Save(SaveData data)
        {
            if (data == null)
            {
                throw new ArgumentNullException(nameof(data));
            }
            data.version = SaveData.CurrentVersion;
            AtomicFile.WriteAllText(path, JsonUtility.ToJson(data, true));
        }

        /// <summary>Load and upgrade the save; falls back to the backup when the main file is unreadable.</summary>
        public SaveLoadResult TryLoad(out SaveData data)
        {
            bool mainExists = File.Exists(path);
            if (mainExists && TryParse(path, out data))
            {
                return SaveLoadResult.Loaded;
            }
            if (TryParse(path + AtomicFile.BackupSuffix, out data))
            {
                return SaveLoadResult.RecoveredFromBackup;
            }
            data = null;
            return mainExists ? SaveLoadResult.Corrupt : SaveLoadResult.None;
        }

        /// <summary>Delete the save and its backup (new game / reset).</summary>
        public void Delete()
        {
            File.Delete(path);
            File.Delete(path + AtomicFile.BackupSuffix);
        }

        private static bool TryParse(string file, out SaveData data)
        {
            data = null;
            if (!AtomicFile.TryReadAllText(file, out string json) || string.IsNullOrWhiteSpace(json))
            {
                return false;
            }
            try
            {
                data = JsonUtility.FromJson<SaveData>(json);
                if (data == null)
                {
                    return false;
                }
                SaveMigrations.Upgrade(data);
                return true;
            }
            catch (ArgumentException)
            {
                // Malformed JSON: report as unreadable so the caller tries the backup.
                data = null;
                return false;
            }
            catch (InvalidOperationException)
            {
                // From a newer build or no migration path: never overwrite it silently.
                data = null;
                return false;
            }
        }
    }
}
