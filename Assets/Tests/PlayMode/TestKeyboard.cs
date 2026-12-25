using System;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

/// A keyboard for tests. Dispose it at the end of the test.
public sealed class TestKeyboard : IDisposable
{
    readonly InputSettings.BackgroundBehavior background = InputSystem.settings.backgroundBehavior;
    readonly InputSettings.EditorInputBehaviorInPlayMode editor = InputSystem.settings.editorInputBehaviorInPlayMode;
    readonly Keyboard keyboard;

    public TestKeyboard()
    {
        // Unity has no focus when tests run in the background. A keyboard added before this would stay switched off
        InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
        InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
        keyboard = InputSystem.AddDevice<Keyboard>();
    }

    /// Holds these keys down and lets go of all others.
    public void Hold(params Key[] keys) => InputSystem.QueueStateEvent(keyboard, new KeyboardState(keys));

    public void Dispose()
    {
        InputSystem.RemoveDevice(keyboard);
        InputSystem.settings.backgroundBehavior = background;
        InputSystem.settings.editorInputBehaviorInPlayMode = editor;
    }
}
