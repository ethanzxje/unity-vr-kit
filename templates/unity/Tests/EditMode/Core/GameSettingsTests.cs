using System.IO;
using __NAMESPACE__.Core.Settings;
using NUnit.Framework;

namespace __NAMESPACE__.Core.Tests
{
    public sealed class GameSettingsTests
    {
        private string dir;

        [SetUp]
        public void SetUp()
        {
            dir = Path.Combine(Path.GetTempPath(), "settings-tests-" + System.Guid.NewGuid().ToString("N"));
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
        public void Load_NoFile_ReturnsDefaults()
        {
            var store = new GameSettingsStore(dir);
            GameSettings s = store.Load();
            Assert.AreEqual(TurnMode.Snap, s.turnMode);
            Assert.AreEqual(GameSettings.CurrentVersion, s.version);
            Assert.IsFalse(store.LastLoadWasReset);
        }

        [Test]
        public void SaveThenLoad_RoundTrips()
        {
            var store = new GameSettingsStore(dir);
            GameSettings s = GameSettings.CreateDefault();
            s.turnMode = TurnMode.Smooth;
            s.dominantHand = Handedness.Left;
            s.musicVolume = 0.25f;
            s.language = "vi";
            store.Save(s);

            GameSettings loaded = store.Load();
            Assert.AreEqual(TurnMode.Smooth, loaded.turnMode);
            Assert.AreEqual(Handedness.Left, loaded.dominantHand);
            Assert.AreEqual(0.25f, loaded.musicVolume, 1e-4f);
            Assert.AreEqual("vi", loaded.language);
        }

        [Test]
        public void Sanitize_OutOfRangeValues_AreClamped()
        {
            GameSettings s = GameSettings.CreateDefault();
            s.masterVolume = 3f;
            s.snapTurnDegrees = 500f;
            s.turnMode = (TurnMode)99;
            s.Sanitize();
            Assert.AreEqual(1f, s.masterVolume, 1e-6f);
            Assert.LessOrEqual(s.snapTurnDegrees, 90f);
            Assert.AreEqual(TurnMode.Snap, s.turnMode);
        }

        [Test]
        public void Load_CorruptFile_ResetsAndReports()
        {
            Directory.CreateDirectory(dir);
            File.WriteAllText(Path.Combine(dir, "settings.json"), "{ broken");
            var store = new GameSettingsStore(dir);
            GameSettings s = store.Load();
            Assert.IsTrue(store.LastLoadWasReset);
            Assert.AreEqual(TurnMode.Snap, s.turnMode);
        }
    }
}
