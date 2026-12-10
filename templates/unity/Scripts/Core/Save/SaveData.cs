using System;
using System.Collections.Generic;

namespace __NAMESPACE__.Core.Save
{
    /// <summary>
    /// Everything a save game holds (JsonUtility-serializable: public fields, no dictionaries or properties).
    /// Bump <see cref="CurrentVersion"/> and add a step to <see cref="SaveMigrations"/> whenever a field changes
    /// meaning or is removed; new fields with defaults need no migration.
    /// </summary>
    [Serializable]
    public sealed class SaveData
    {
        /// <summary>Version written by this build.</summary>
        public const int CurrentVersion = 1;

        // No initializer on purpose: a file without "version" reads as 0 and gets migrated.
        public int version;
        public string scene = "";
        public string checkpoint = "";
        public float playSeconds;
        public List<string> flags = new List<string>();

        /// <summary>A fresh save at the current version.</summary>
        public static SaveData CreateNew()
        {
            return new SaveData { version = CurrentVersion };
        }

        /// <summary>True when the named story/progress flag is set.</summary>
        public bool HasFlag(string flag)
        {
            return flags != null && flags.Contains(flag);
        }

        /// <summary>Set a story/progress flag (idempotent).</summary>
        public void SetFlag(string flag)
        {
            if (flags == null)
            {
                flags = new List<string>();
            }
            if (!flags.Contains(flag))
            {
                flags.Add(flag);
            }
        }
    }
}
