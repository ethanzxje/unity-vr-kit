using System.Collections;
using UnityEngine;

namespace __NAMESPACE__.Core.Flow
{
    /// <summary>
    /// Fades the whole view of both eyes to a color and back (comfort rule: every scene change, teleport and
    /// load happens behind a fade). Sits on a quad parented to the XR camera; its material uses the
    /// __NAMESPACE__/ScreenFade shader, which draws a full-screen triangle in clip space for each eye, so the quad's
    /// size and distance do not matter as long as it stays in front of the camera (not frustum-culled).
    /// The renderer is disabled while fully transparent, so the fader costs nothing during play.
    /// </summary>
    [RequireComponent(typeof(MeshRenderer))]
    public sealed class ScreenFader : MonoBehaviour
    {
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        [SerializeField] private Color color = Color.black;
        [Tooltip("Seconds to fade to opaque. Value from the comfort doc (fade duration).")]
        [SerializeField] private float fadeOutSeconds = 0.2f;
        [Tooltip("Seconds to fade back to clear. Value from the comfort doc (fade duration).")]
        [SerializeField] private float fadeInSeconds = 0.2f;
        [Tooltip("Start fully opaque; GameFlow fades in once the first scene is ready.")]
        [SerializeField] private bool startOpaque = true;

        private MeshRenderer meshRenderer;
        private MaterialPropertyBlock block;
        private float alpha;

        /// <summary>Current opacity, 0 = clear, 1 = fully covered.</summary>
        public float Alpha => alpha;

        private void Awake()
        {
            meshRenderer = GetComponent<MeshRenderer>();
            block = new MaterialPropertyBlock();
            SetAlpha(startOpaque ? 1f : 0f);
        }

        /// <summary>Fade to <paramref name="target"/> opacity (0..1); yield it from a coroutine.</summary>
        public IEnumerator FadeTo(float target)
        {
            target = Mathf.Clamp01(target);
            float duration = target > alpha ? fadeOutSeconds : fadeInSeconds;
            float start = alpha;
            float t = 0f;
            while (t < duration)
            {
                // Unscaled time: fades must also work while the game is paused (timeScale 0).
                t += Time.unscaledDeltaTime;
                SetAlpha(Mathf.Lerp(start, target, duration > 0f ? t / duration : 1f));
                yield return null;
            }
            SetAlpha(target);
        }

        /// <summary>Set the opacity at once (no animation).</summary>
        public void SetAlpha(float value)
        {
            alpha = Mathf.Clamp01(value);
            if (meshRenderer == null)
            {
                return;
            }
            Color c = color;
            c.a = alpha;
            block.SetColor(ColorId, c);
            meshRenderer.SetPropertyBlock(block);
            meshRenderer.enabled = alpha > 0f;
        }
    }
}
