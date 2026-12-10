using UnityEngine;

namespace __NAMESPACE__.Core.Events
{
    /// <summary>Event channel carrying a float.</summary>
    [CreateAssetMenu(menuName = "__NAMESPACE__/Events/Float Event Channel", fileName = "FloatEvent")]
    public sealed class FloatEventChannel : EventChannel<float>
    {
    }
}
