using System;
using UnityEngine;

namespace __NAMESPACE__.Core.Events
{
    /// <summary>Event channel without a payload (e.g. "pause requested", "level completed").</summary>
    [CreateAssetMenu(menuName = "__NAMESPACE__/Events/Void Event Channel", fileName = "VoidEvent")]
    public sealed class VoidEventChannel : ScriptableObject
    {
        /// <summary>Raised by <see cref="Raise"/>.</summary>
        public event Action Raised;

        /// <summary>Number of current listeners (tests and debugging).</summary>
        public int ListenerCount => Raised == null ? 0 : Raised.GetInvocationList().Length;

        /// <summary>Notify every listener.</summary>
        public void Raise()
        {
            Raised?.Invoke();
        }
    }
}
