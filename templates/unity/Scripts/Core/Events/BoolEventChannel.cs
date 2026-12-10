using UnityEngine;

namespace __NAMESPACE__.Core.Events
{
    /// <summary>Event channel carrying a bool.</summary>
    [CreateAssetMenu(menuName = "__NAMESPACE__/Events/Bool Event Channel", fileName = "BoolEvent")]
    public sealed class BoolEventChannel : EventChannel<bool>
    {
    }
}
