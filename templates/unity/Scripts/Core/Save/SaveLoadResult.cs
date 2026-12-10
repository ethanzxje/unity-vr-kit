namespace __NAMESPACE__.Core.Save
{
    /// <summary>Outcome of <see cref="SaveStore.TryLoad"/>; the caller tells the player about Corrupt.</summary>
    public enum SaveLoadResult
    {
        /// <summary>No save yet: start a new game.</summary>
        None,
        /// <summary>The save file was read and upgraded.</summary>
        Loaded,
        /// <summary>The save file was unreadable; the backup from the previous write was used.</summary>
        RecoveredFromBackup,
        /// <summary>Save and backup are unreadable or from a newer build; nothing was loaded.</summary>
        Corrupt,
    }
}
