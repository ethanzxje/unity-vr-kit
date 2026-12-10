using System;
using UnityEngine;

namespace __NAMESPACE__.Core.Events
{
    /// <summary>
    /// Base of every typed event channel: a ScriptableObject asset that systems raise and listen to instead of
    /// referencing each other. Concrete channels are empty sealed subclasses in their own files (Unity cannot
    /// serialize a generic asset type). Listeners subscribe in OnEnable and unsubscribe in OnDisable.
    /// </summary>
    public abstract class EventChannel<T> : ScriptableObject
    {
        /// <summary>Raised with the value passed to <see cref="Raise"/>.</summary>
        public event Action<T> Raised;

        /// <summary>Number of current listeners (tests and debugging).</summary>
        public int ListenerCount => Raised == null ? 0 : Raised.GetInvocationList().Length;

        /// <summary>Notify every listener. Does not allocate when the value type is a struct.</summary>
        public void Raise(T value)
        {
            Raised?.Invoke(value);
        }
    }
}
