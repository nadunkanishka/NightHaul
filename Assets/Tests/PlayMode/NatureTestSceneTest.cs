#if UNITY_EDITOR
using System.Collections;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

public class NatureTestSceneTest
{
    /// The test scene holds every model, and the W key drives the truck down the road between them.
    [UnityTest]
    public IEnumerator SceneHasEveryModelAndCanBeDriven()
    {
        yield return EditorSceneManager.LoadSceneAsyncInPlayMode("Assets/Scenes/NatureTest.unity", new LoadSceneParameters(LoadSceneMode.Single));
        Assert.AreEqual(150, Object.FindObjectsByType<LODGroup>().Length, "models in the scene");
        var truck = Object.FindAnyObjectByType<TestTruck>();
        // Unity has no focus when tests run in the background. A keyboard added before this would stay switched off
        var settings = InputSystem.settings;
        var (background, editor) = (settings.backgroundBehavior, settings.editorInputBehaviorInPlayMode);
        settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
        settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
        var keyboard = InputSystem.AddDevice<Keyboard>();
        try
        {
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(Key.W));
            yield return new WaitForSeconds(4);
            Assert.Greater(truck.transform.position.z, 10, "distance driven");
            Assert.Less(Mathf.Abs(truck.transform.position.x), 1, "the truck pulls to one side");
            Assert.Greater(truck.transform.up.y, 0.98f, "the truck leans");
        }
        finally
        {
            InputSystem.RemoveDevice(keyboard);
            (settings.backgroundBehavior, settings.editorInputBehaviorInPlayMode) = (background, editor);
        }
    }
}
#endif
