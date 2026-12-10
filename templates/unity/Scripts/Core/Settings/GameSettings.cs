using System;
using UnityEngine;

namespace __NAMESPACE__.Core.Settings
{
    /// <summary>
    /// Player options that travel with the player (comfort, audio, accessibility, language), stored as JSON per
    /// device by <see cref="GameSettingsStore"/>. Graphics options are per machine and live elsewhere
    /// (skill vr-graphics-settings). Defaults and limits are starting points: the real values come from the comfort
    /// and UI/UX docs; change them there first.
    /// </summary>
    [Serializable]
    public sealed class GameSettings
    {
        /// <summary>Version written by this build.</summary>
        public const int CurrentVersion = 1;

        public int version;

        [Header("Comfort")]
        public TurnMode turnMode = TurnMode.Snap;
        public float snapTurnDegrees = 45f;
        public float smoothTurnDegreesPerSecond = 90f;
        public VignetteLevel vignette = VignetteLevel.Low;
        public bool seatedMode;
        public float heightOffsetMeters;
        public Handedness dominantHand = Handedness.Right;

        [Header("Audio (0..1)")]
        public float masterVolume = 1f;
        public float musicVolume = 0.8f;
        public float effectsVolume = 1f;
        public float voiceVolume = 1f;

        [Header("Accessibility and language")]
        public bool subtitles = true;
        public string language = "";

        /// <summary>Defaults at the current version.</summary>
        public static GameSettings CreateDefault()
        {
            return new GameSettings { version = CurrentVersion };
        }

        /// <summary>Clamp every value into its valid range (after loading a file a player may have edited).</summary>
        public void Sanitize()
        {
            snapTurnDegrees = Mathf.Clamp(snapTurnDegrees, 15f, 90f);
            smoothTurnDegreesPerSecond = Mathf.Clamp(smoothTurnDegreesPerSecond, 30f, 180f);
            heightOffsetMeters = Mathf.Clamp(heightOffsetMeters, -1f, 1f);
            masterVolume = Mathf.Clamp01(masterVolume);
            musicVolume = Mathf.Clamp01(musicVolume);
            effectsVolume = Mathf.Clamp01(effectsVolume);
            voiceVolume = Mathf.Clamp01(voiceVolume);
            if (!Enum.IsDefined(typeof(TurnMode), turnMode))
            {
                turnMode = TurnMode.Snap;
            }
            if (!Enum.IsDefined(typeof(VignetteLevel), vignette))
            {
                vignette = VignetteLevel.Low;
            }
            if (!Enum.IsDefined(typeof(Handedness), dominantHand))
            {
                dominantHand = Handedness.Right;
            }
            if (language == null)
            {
                language = "";
            }
            version = CurrentVersion;
        }
    }
}
