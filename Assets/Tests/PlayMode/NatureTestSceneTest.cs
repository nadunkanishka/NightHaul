#if UNITY_EDITOR
using System.Collections;
using NightHaul;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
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
        var truck = Object.FindAnyObjectByType<Truck>();
        using var keyboard = new TestKeyboard();
        keyboard.Hold(Key.W);
        yield return new WaitForSeconds(4);
        Assert.Greater(truck.transform.position.z, 10, "distance driven");
        Assert.Less(Mathf.Abs(truck.transform.position.x), 1, "the truck pulls to one side");
        Assert.Greater(truck.transform.up.y, 0.98f, "the truck leans");
    }
}
#endif
