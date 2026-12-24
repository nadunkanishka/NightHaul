using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

public class StartSceneTest
{
    /// The first scene in the build list opens and has a camera, so the game shows something.
    [UnityTest]
    public IEnumerator FirstSceneOpensWithACamera()
    {
        yield return SceneManager.LoadSceneAsync(0);
        Assert.IsNotNull(Camera.main, "no main camera in the first scene");
    }
}
