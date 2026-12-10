using System;
using System.IO;
using System.Text;
using UnityEngine;

namespace __NAMESPACE__.Core.Telemetry
{
    /// <summary>
    /// Records playtest events from <see cref="TelemetryEventChannel"/> to
    /// <c>persistentDataPath/telemetry/session-&lt;time&gt;.jsonl</c> (skill playtest reads these files).
    /// On in development builds and the Editor; off in release builds unless <c>enableInRelease</c> is set — and then
    /// only with the player's consent (privacy policy). Raise events only on real game events, never per frame.
    /// </summary>
    public sealed class TelemetryRecorder : MonoBehaviour
    {
        [SerializeField] private TelemetryEventChannel channel;
        [SerializeField] private bool enableInRelease;

        private TelemetryLog log;
        private float startTime;

        /// <summary>Path of the current session file, empty when recording is off.</summary>
        public string FilePath { get; private set; } = "";

        private void Awake()
        {
            if (!(Debug.isDebugBuild || enableInRelease))
            {
                enabled = false;
                return;
            }
            string dir = Path.Combine(Application.persistentDataPath, "telemetry");
            Directory.CreateDirectory(dir);
            FilePath = Path.Combine(dir, "session-" + DateTime.Now.ToString("yyyyMMdd-HHmmss") + ".jsonl");
            log = new TelemetryLog(new StreamWriter(FilePath, false, new UTF8Encoding(false)));
            startTime = Time.realtimeSinceStartup;
        }

        private void OnEnable()
        {
            if (channel != null && log != null)
            {
                channel.Raised += Record;
            }
        }

        private void OnDisable()
        {
            if (channel != null)
            {
                channel.Raised -= Record;
            }
            if (log != null)
            {
                log.Flush();
            }
        }

        private void OnApplicationPause(bool paused)
        {
            if (paused && log != null)
            {
                log.Flush();
            }
        }

        private void OnDestroy()
        {
            if (log != null)
            {
                log.Dispose();
                log = null;
            }
        }

        private void Record(TelemetryEvent e)
        {
            log.Write(Time.realtimeSinceStartup - startTime, e.Name, e.Data);
        }
    }
}
