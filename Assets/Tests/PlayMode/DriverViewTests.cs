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
            Assert.AreEqual(truck.name.Contains("Semi") ? 3 : 2, Mirrors.Length, $"{truck.name}: mirror cameras");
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

    /// Outside, the mouse moves the camera all the way around the truck, and it keeps looking at the truck from above the ground.
    [UnityTest]
    public IEnumerator MouseLooksAroundOutside()
    {
        yield return Open();
        var mouse = InputSystem.AddDevice<Mouse>();
        try
        {
            yield return new WaitForSeconds(0.5f);
            var truck = picker.Trucks[0].transform;
            var middle = truck.TransformPoint(new Vector3(0, 1.8f, -2.5f));
            float Heading() => Mathf.DeltaAngle(truck.eulerAngles.y, view.transform.eulerAngles.y);
            Assert.AreEqual(0, Heading(), 1, "it does not start behind the truck");
            foreach (var (move, heading) in new[] { (new Vector2(750, 0), 90), (new Vector2(750, 0), 180), (new Vector2(750, 9000), -90), (new Vector2(0, -9000), -90) })
            {
                InputSystem.QueueStateEvent(mouse, new MouseState { delta = move });
                yield return new WaitForSeconds(0.2f);
                Assert.AreEqual(0, Mathf.DeltaAngle(heading, Heading()), 2, "degrees around the truck");
                Assert.Less(Vector3.Angle(middle - view.transform.position, view.transform.forward), 1, "it does not look at the truck");
                Assert.Greater(view.transform.position.y - truck.position.y, 1, "too close to the ground");
            }
            Assert.Greater(view.transform.position.y - truck.position.y, 10, "looking down does not lift the camera");
            yield return PressV();
            yield return PressV();
            Assert.AreEqual(0, Heading(), 1, "V twice does not put it back behind the truck");
            var hill = Terrain.CreateTerrainGameObject(new TerrainData { size = new Vector3(400, 10, 400) });
            Object.Destroy(hill.GetComponent<Collider>()); // only the camera meets it
            hill.transform.position = truck.position + new Vector3(-200, 8, -200);
            yield return null;
            yield return null;
            Assert.AreEqual(9, view.transform.position.y - truck.position.y, 0.2f, "it is inside the hill");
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
        foreach (var mirror in Mirrors.Where(m => !m.name.EndsWith("In")))
        {
            var its = mirror.name.EndsWith("L") ? -1 : 1;
            Assert.AreEqual(its == side, RedPixels(mirror.targetTexture) > 100, $"{mirror.name}, box on side {side}");
        }
    }

    /// The mirror inside a semi shows a red box behind the cab, and not the cab itself.
    [UnityTest]
    public IEnumerator InsideMirrorShowsWhatIsBehindTheCab()
    {
        yield return Open();
        foreach (var trailer in Object.FindObjectsByType<Trailer>()) trailer.gameObject.SetActive(false);
        yield return PressV();
        foreach (var truck in picker.Trucks.Where(t => t.name.Contains("Semi")))
        {
            picker.Pick(System.Array.IndexOf(picker.Trucks, truck));
            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.GetComponent<Renderer>().material = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { color = Color.red };
            box.transform.position = truck.transform.TransformPoint(new Vector3(0, 1.5f, -14));
            yield return new WaitForSeconds(0.3f);
            Assert.Greater(RedPixels(Mirrors.Single(m => m.name.EndsWith("In")).targetTexture), 100, truck.name);
            box.SetActive(false);
        }
    }

    /// Steering to the right turns the top of the steering wheel to the right, and the needles follow the speed and the engine.
    [UnityTest]
    public IEnumerator SteeringWheelAndNeedlesMove([Values(0, 1, 2, 3, 4)] int index)
    {
        yield return Open();
        picker.Pick(index);
        yield return new WaitForSeconds(0.2f);
        var truck = picker.Trucks[index].GetComponent<Truck>();
        Transform Part(string name) => truck.GetComponentsInChildren<Transform>().Single(p => p.name.EndsWith(name));
        Vector3 On(Vector3 direction) => truck.transform.InverseTransformDirection(direction);
        // Degrees clockwise for the driver. The up of each part points at the driver
        float Turned(Transform part, Vector3 from) => Vector3.SignedAngle(from, On(part.forward), On(part.up));

        var (wheel, speed, engine, fuel) = (Part("_SteeringWheel"), Part("_Needle_Speed"), Part("_Needle_Engine"), Part("_Needle_Fuel"));
        foreach (var part in new[] { wheel, speed, engine, fuel }) Assert.Less(On(part.up).z, -0.5f, $"{part.name} does not face the driver");
        var (wheelStart, speedStart, engineStart, fuelStart) = (On(wheel.forward), On(speed.forward), On(engine.forward), On(fuel.forward));
        keyboard.Hold(Key.D);
        yield return new WaitForSeconds(0.2f);
        Assert.That(Turned(wheel, wheelStart), Is.InRange(20, 170), "degrees of the steering wheel");
        keyboard.Hold(Key.W);
        yield return new WaitForSeconds(2.5f); // longer, and the tractor is at the ramps of the lowboy
        var top = truck.name == "Cargo_Tractor" ? 30 : 80;
        Assert.Greater(truck.Speed, 2, "it does not drive");
        Assert.AreEqual(truck.Speed * 3.6f / top * 0.8f * 260, Turned(speed, speedStart), 4, "degrees of the speed needle");
        Assert.Greater(Turned(engine, engineStart), 20, "degrees of the engine needle");
        Assert.AreEqual(0, Turned(fuel, fuelStart), 0.1f, "the fuel needle has nothing to show yet");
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
