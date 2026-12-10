using System.IO;
using __NAMESPACE__.Core.Save;
using NUnit.Framework;

namespace __NAMESPACE__.Core.Tests
{
    public sealed class SaveStoreTests
    {
        private string dir;
        private SaveStore store;

        [SetUp]
        public void SetUp()
        {
            dir = Path.Combine(Path.GetTempPath(), "save-tests-" + System.Guid.NewGuid().ToString("N"));
            store = new SaveStore(dir);
        }

        [TearDown]
        public void TearDown()
        {
            if (Directory.Exists(dir))
            {
                Directory.Delete(dir, true);
            }
        }

        [Test]
        public void TryLoad_NoFile_ReturnsNone()
        {
            Assert.AreEqual(SaveLoadResult.None, store.TryLoad(out SaveData data));
            Assert.IsNull(data);
        }

        [Test]
        public void SaveThenLoad_RoundTripsFields()
        {
            SaveData d = SaveData.CreateNew();
            d.scene = "Level01";
            d.playSeconds = 12.5f;
            d.SetFlag("met_guide");
            store.Save(d);

            Assert.AreEqual(SaveLoadResult.Loaded, store.TryLoad(out SaveData loaded));
            Assert.AreEqual("Level01", loaded.scene);
            Assert.AreEqual(12.5f, loaded.playSeconds, 1e-4f);
            Assert.IsTrue(loaded.HasFlag("met_guide"));
            Assert.AreEqual(SaveData.CurrentVersion, loaded.version);
        }

        [Test]
        public void TryLoad_CorruptMainFile_UsesBackup()
        {
            SaveData first = SaveData.CreateNew();
            first.scene = "Level01";
            store.Save(first);
            SaveData second = SaveData.CreateNew();
            second.scene = "Level02";
            store.Save(second);
            File.WriteAllText(store.FilePath, "{ not json");

            Assert.AreEqual(SaveLoadResult.RecoveredFromBackup, store.TryLoad(out SaveData loaded));
            Assert.AreEqual("Level01", loaded.scene);
        }

        [Test]
        public void TryLoad_CorruptWithoutBackup_ReturnsCorrupt()
        {
            Directory.CreateDirectory(dir);
            File.WriteAllText(store.FilePath, "{ not json");
            Assert.AreEqual(SaveLoadResult.Corrupt, store.TryLoad(out SaveData loaded));
            Assert.IsNull(loaded);
        }

        [Test]
        public void TryLoad_Version0File_IsMigrated()
        {
            Directory.CreateDirectory(dir);
            File.WriteAllText(store.FilePath, "{\"scene\":\"Old\",\"playSeconds\":3.0}");
            Assert.AreEqual(SaveLoadResult.Loaded, store.TryLoad(out SaveData loaded));
            Assert.AreEqual(SaveData.CurrentVersion, loaded.version);
            Assert.AreEqual("Old", loaded.scene);
            Assert.IsNotNull(loaded.flags);
        }

        [Test]
        public void Upgrade_NewerVersion_Throws()
        {
            var d = new SaveData { version = SaveData.CurrentVersion + 1 };
            Assert.Throws<System.InvalidOperationException>(() => SaveMigrations.Upgrade(d));
        }
    }
}
