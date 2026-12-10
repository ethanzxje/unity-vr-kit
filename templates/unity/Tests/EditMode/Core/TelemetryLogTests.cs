using System.IO;
using __NAMESPACE__.Core.Telemetry;
using NUnit.Framework;

namespace __NAMESPACE__.Core.Tests
{
    public sealed class TelemetryLogTests
    {
        [Test]
        public void Write_ProducesOneJsonLinePerEvent()
        {
            var sw = new StringWriter();
            var log = new TelemetryLog(sw);
            log.Write(1.5, "level_start", "Level01");
            log.Write(2.25, "puzzle_solved", "");
            Assert.AreEqual(
                "{\"t\":1.500,\"e\":\"level_start\",\"d\":\"Level01\"}\n{\"t\":2.250,\"e\":\"puzzle_solved\",\"d\":\"\"}\n",
                sw.ToString());
            Assert.AreEqual(2, log.Count);
        }

        [Test]
        public void Write_EscapesQuotesBackslashesAndControlChars()
        {
            var sw = new StringWriter();
            new TelemetryLog(sw).Write(0, "note", "a\"b\\c\nd\u0001");
            StringAssert.Contains("\"d\":\"a\\\"b\\\\c\\nd\\u0001\"", sw.ToString());
        }

        [Test]
        public void Write_NullData_WritesEmptyString()
        {
            var sw = new StringWriter();
            new TelemetryLog(sw).Write(0, "x", null);
            StringAssert.Contains("\"d\":\"\"", sw.ToString());
        }
    }
}
