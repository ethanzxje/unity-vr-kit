using __NAMESPACE__.Core.Events;
using UnityEngine;

namespace __NAMESPACE__.Core.Telemetry
{
    /// <summary>Channel every system raises playtest events on; <see cref="TelemetryRecorder"/> writes them.</summary>
    [CreateAssetMenu(menuName = "__NAMESPACE__/Events/Telemetry Event Channel", fileName = "TelemetryEvent")]
    public sealed class TelemetryEventChannel : EventChannel<TelemetryEvent>
    {
    }
}
