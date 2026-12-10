using System;
using System.Collections.Generic;

namespace __NAMESPACE__.Core.Save
{
    /// <summary>
    /// Upgrades a loaded <see cref="SaveData"/> step by step to <see cref="SaveData.CurrentVersion"/>.
    /// One case per old version; each case changes the data and raises <c>version</c> by one. Tested in EditMode.
    /// </summary>
    public static class SaveMigrations
    {
        /// <summary>Upgrade in place and return the same object. Throws for a save from a newer build.</summary>
        public static SaveData Upgrade(SaveData data)
        {
            if (data == null)
            {
                throw new ArgumentNullException(nameof(data));
            }
            if (data.version > SaveData.CurrentVersion)
            {
                throw new InvalidOperationException(
                    $"Save version {data.version} is newer than this build ({SaveData.CurrentVersion}).");
            }
            while (data.version < SaveData.CurrentVersion)
            {
                switch (data.version)
                {
                    case 0:
                        // v0 (prototype saves) had no flags list and no checkpoint.
                        if (data.flags == null)
                        {
                            data.flags = new List<string>();
                        }
                        if (data.checkpoint == null)
                        {
                            data.checkpoint = "";
                        }
                        data.version = 1;
                        break;
                    default:
                        throw new InvalidOperationException($"No migration from save version {data.version}.");
                }
            }
            return data;
        }
    }
}
