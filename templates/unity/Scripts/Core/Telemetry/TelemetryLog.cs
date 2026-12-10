using System;
using System.Globalization;
using System.IO;

namespace __NAMESPACE__.Core.Telemetry
{
    /// <summary>
    /// Writes playtest events as JSON lines: {"t":12.345,"e":"level_start","d":"Level01"}. Plain C#: the writer
    /// is injected (a file in the game, a StringWriter in tests). Local only — nothing is sent anywhere.
    /// </summary>
    public sealed class TelemetryLog : IDisposable
    {
        private readonly TextWriter writer;

        public TelemetryLog(TextWriter writer)
        {
            this.writer = writer ?? throw new ArgumentNullException(nameof(writer));
        }

        /// <summary>Number of events written.</summary>
        public int Count { get; private set; }

        /// <summary>Append one event; <paramref name="seconds"/> is time since the session started.</summary>
        public void Write(double seconds, string name, string data)
        {
            writer.Write("{\"t\":");
            writer.Write(seconds.ToString("F3", CultureInfo.InvariantCulture));
            writer.Write(",\"e\":");
            WriteString(name);
            writer.Write(",\"d\":");
            WriteString(data);
            writer.Write("}\n");
            Count++;
        }

        /// <summary>Flush buffered lines to the underlying stream.</summary>
        public void Flush()
        {
            writer.Flush();
        }

        public void Dispose()
        {
            writer.Dispose();
        }

        private void WriteString(string s)
        {
            writer.Write('"');
            if (s != null)
            {
                foreach (char c in s)
                {
                    switch (c)
                    {
                        case '"': writer.Write("\\\""); break;
                        case '\\': writer.Write("\\\\"); break;
                        case '\n': writer.Write("\\n"); break;
                        case '\r': writer.Write("\\r"); break;
                        case '\t': writer.Write("\\t"); break;
                        default:
                            if (c < ' ')
                            {
                                writer.Write("\\u");
                                writer.Write(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                            }
                            else
                            {
                                writer.Write(c);
                            }
                            break;
                    }
                }
            }
            writer.Write('"');
        }
    }
}
