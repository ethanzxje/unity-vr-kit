namespace __NAMESPACE__.Core.Telemetry
{
    /// <summary>One playtest event: a short name ("level_start", "puzzle_solved") and optional data.</summary>
    public readonly struct TelemetryEvent
    {
        public readonly string Name;
        public readonly string Data;

        public TelemetryEvent(string name, string data = "")
        {
            Name = name;
            Data = data;
        }
    }
}
