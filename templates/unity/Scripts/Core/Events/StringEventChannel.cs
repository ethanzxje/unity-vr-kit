using UnityEngine;

namespace __NAMESPACE__.Core.Events
{
    /// <summary>Event channel carrying a string.</summary>
    [CreateAssetMenu(menuName = "__NAMESPACE__/Events/String Event Channel", fileName = "StringEvent")]
    public sealed class StringEventChannel : EventChannel<string>
    {
    }
}
