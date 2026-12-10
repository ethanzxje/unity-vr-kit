using System.Collections;
using __NAMESPACE__.Core.Flow;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace __NAMESPACE__.Core.Tests
{
    public sealed class ScreenFaderTests
    {
        private GameObject go;

        [TearDown]
        public void TearDown()
        {
            Object.Destroy(go);
        }

        [UnityTest]
        public IEnumerator FadeTo_Clear_DisablesRendererAtZero()
        {
            go = GameObject.CreatePrimitive(PrimitiveType.Quad);
            ScreenFader fader = go.AddComponent<ScreenFader>();
            Assert.AreEqual(1f, fader.Alpha, 1e-6f, "starts opaque by default");

            yield return fader.FadeTo(0f);

            Assert.AreEqual(0f, fader.Alpha, 1e-6f);
            Assert.IsFalse(go.GetComponent<MeshRenderer>().enabled, "a clear fader must not draw");
        }

        [UnityTest]
        public IEnumerator FadeTo_Opaque_EnablesRenderer()
        {
            go = GameObject.CreatePrimitive(PrimitiveType.Quad);
            ScreenFader fader = go.AddComponent<ScreenFader>();
            fader.SetAlpha(0f);

            yield return fader.FadeTo(1f);

            Assert.AreEqual(1f, fader.Alpha, 1e-6f);
            Assert.IsTrue(go.GetComponent<MeshRenderer>().enabled);
        }
    }
}
