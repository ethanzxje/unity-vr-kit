using UnityEngine;

namespace __NAMESPACE__.Core.Events
{
    /// <summary>Event channel carrying a int.</summary>
    [CreateAssetMenu(menuName = "__NAMESPACE__/Events/Int Event Channel", fileName = "IntEvent")]
    public sealed class IntEventChannel : EventChannel<int>
    {
    }
}
