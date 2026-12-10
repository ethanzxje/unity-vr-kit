using __NAMESPACE__.Core.Events;
using NUnit.Framework;
using UnityEngine;

namespace __NAMESPACE__.Core.Tests
{
    public sealed class EventChannelTests
    {
        private IntEventChannel channel;
        private VoidEventChannel voidChannel;

        [SetUp]
        public void SetUp()
        {
            channel = ScriptableObject.CreateInstance<IntEventChannel>();
            voidChannel = ScriptableObject.CreateInstance<VoidEventChannel>();
        }

        [TearDown]
        public void TearDown()
        {
            Object.DestroyImmediate(channel);
            Object.DestroyImmediate(voidChannel);
        }

        [Test]
        public void Raise_WithListener_PassesValue()
        {
            int received = 0;
            channel.Raised += v => received = v;
            channel.Raise(42);
            Assert.AreEqual(42, received);
        }

        [Test]
        public void Raise_WithoutListeners_DoesNotThrow()
        {
            Assert.DoesNotThrow(() => channel.Raise(1));
            Assert.DoesNotThrow(() => voidChannel.Raise());
        }

        [Test]
        public void Unsubscribe_RemovesListener()
        {
            int calls = 0;
            void Handler(int v) => calls++;
            channel.Raised += Handler;
            channel.Raised -= Handler;
            channel.Raise(1);
            Assert.AreEqual(0, calls);
            Assert.AreEqual(0, channel.ListenerCount);
        }

        [Test]
        public void VoidRaise_CallsEveryListener()
        {
            int calls = 0;
            voidChannel.Raised += () => calls++;
            voidChannel.Raised += () => calls++;
            voidChannel.Raise();
            Assert.AreEqual(2, calls);
        }
    }
}
