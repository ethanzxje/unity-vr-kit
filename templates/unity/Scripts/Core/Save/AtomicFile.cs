using System.IO;

namespace __NAMESPACE__.Core.Save
{
    /// <summary>
    /// Crash-safe text files: write to "&lt;path&gt;.tmp", keep the previous file as "&lt;path&gt;.bak", then move the
    /// temp file into place. A crash or power loss mid-write leaves either the old file or the backup readable.
    /// </summary>
    public static class AtomicFile
    {
        /// <summary>Suffix of the backup kept from the previous write.</summary>
        public const string BackupSuffix = ".bak";

        /// <summary>Write <paramref name="text"/> to <paramref name="path"/> atomically (folder created if missing).</summary>
        public static void WriteAllText(string path, string text)
        {
            string dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir))
            {
                Directory.CreateDirectory(dir);
            }
            string tmp = path + ".tmp";
            File.WriteAllText(tmp, text);
            if (File.Exists(path))
            {
                File.Copy(path, path + BackupSuffix, true);
                File.Delete(path);
            }
            File.Move(tmp, path);
        }

        /// <summary>Read the file if it exists; false when it is missing.</summary>
        public static bool TryReadAllText(string path, out string text)
        {
            if (!File.Exists(path))
            {
                text = null;
                return false;
            }
            text = File.ReadAllText(path);
            return true;
        }
    }
}
