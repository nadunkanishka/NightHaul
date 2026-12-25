#if UNITY_EDITOR
using System.Collections;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

public class DriverViewTests
{
    TestKeyboard keyboard;
    DriverView view;
    TruckPicker picker;

    IEnumerator Open()
    {
        yield return EditorSceneManager.LoadSceneAsyncInPlayMode("Assets/Scenes/DriveTest.unity", new LoadSceneParameters(LoadSceneMode.Single));
        yield return null;
        keyboard = new TestKeyboard();
        view = Object.FindAnyObjectByType<DriverView>();
        picker = Object.FindAnyObjectByType<TruckPicker>();
    }

    IEnumerator PressV()
    {
        keyboard.Hold(Key.V);
        yield return new WaitForSeconds(0.1f);
        keyboard.Hold();
        yield return new WaitForSeconds(0.1f);
    }

    static Camera[] Mirrors => Object.FindObjectsByType<Camera>().Where(c => c.targetTexture).ToArray();

    [TearDown]
    public void LetGo()
    {
        keyboard?.Dispose();
        keyboard = null;
        Cursor.lockState = CursorLockMode.None;
    }

    /// V puts the camera at the driver's seat of each truck, facing forward, and V again puts everything back.
    [UnityTest]
    public IEnumerator VSitsInTheDriversSeat()
    {
        yield return Open();
        yield return PressV();
        for (var i = 0; i < picker.Trucks.Length; i++)
        {
            picker.Pick(i);
            yield return new WaitForSeconds(0.2f);
            var truck = picker.Trucks[i].transform;
            var eyes = truck.InverseTransformPoint(view.transform.position);
            var tractor = truck.name == "Cargo_Tractor"; // its seat is in the middle and lower
            Assert.That(eyes.x, tractor ? Is.InRange(-0.05f, 0.05f) : Is.InRange(-0.6f, -0.3f), $"{truck.name}: not on the driver's seat");
            Assert.That(eyes.y, tractor ? Is.InRange(1.8f, 2.1f) : Is.InRange(2.1f, 2.5f), $"{truck.name}: eye height");
            Assert.Less(Vector3.Angle(truck.forward, view.transform.forward), 1, $"{truck.name}: not facing forward");
            Assert.AreEqual(2, Mirrors.Length, $"{truck.name}: mirror cameras");
        }
        yield return PressV();
        Assert.IsFalse(view.Inside);
        Assert.IsEmpty(Mirrors, "the mirrors still cost time outside");
        Assert.Greater(Vector3.Distance(view.transform.position, picker.Trucks[^1].transform.position), 5, "the chase camera is not back");
    }

    /// The mouse turns the head to the right and up, and stops at the limits. The truck does not turn.
    [UnityTest]
    public IEnumerator MouseLooksAround()
    {
        yield return Open();
        var mouse = InputSystem.AddDevice<Mouse>();
        try
        {
            yield return PressV();
            var truck = picker.Trucks[0].transform;
            Vector3 Look() => truck.InverseTransformDirection(view.transform.forward);
            InputSystem.QueueStateEvent(mouse, new MouseState { delta = new Vector2(200, 100) });
            yield return new WaitForSeconds(0.2f);
            Assert.AreEqual(24, Mathf.Atan2(Look().x, Look().z) * Mathf.Rad2Deg, 1, "degrees to the right");
            Assert.AreEqual(12, Mathf.Asin(Look().y) * Mathf.Rad2Deg, 1, "degrees up");
            InputSystem.QueueStateEvent(mouse, new MouseState { delta = new Vector2(-9000, 0) });
            yield return new WaitForSeconds(0.2f);
            Assert.AreEqual(-130, Mathf.Atan2(Look().x, Look().z) * Mathf.Rad2Deg, 1, "the limit to the left");
        }
        finally { InputSystem.RemoveDevice(mouse); }
    }

    /// A red box behind the truck on one side shows in the mirror of that side only.
    [UnityTest]
    public IEnumerator MirrorsShowWhatIsBehind([Values(-1, 1)] int side)
    {
        yield return Open();
        yield return PressV();
        var truck = picker.Trucks[0].transform;
        var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
        box.GetComponent<Renderer>().material = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { color = Color.red };
        box.transform.position = truck.TransformPoint(new Vector3(side * 3, 1.5f, -14));
        yield return new WaitForSeconds(0.3f);
        foreach (var mirror in Mirrors)
        {
            var its = mirror.name.EndsWith("L") ? -1 : 1;
            Assert.AreEqual(its == side, RedPixels(mirror.targetTexture) > 100, $"{mirror.name}, box on side {side}");
        }
    }

    static int RedPixels(RenderTexture picture)
    {
        var before = RenderTexture.active;
        RenderTexture.active = picture;
        var copy = new Texture2D(picture.width, picture.height, TextureFormat.RGB24, false);
        copy.ReadPixels(new Rect(0, 0, picture.width, picture.height), 0, 0);
        RenderTexture.active = before;
        var count = copy.GetPixels32().Count(p => p.r > 200 && p.g < 60 && p.b < 60);
        Object.Destroy(copy);
        return count;
    }
}
#endif
