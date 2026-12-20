using System.Collections;
using NightHaul.Truck;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

/// Loads the DriveTest scene and drives the cab with a virtual keyboard.
public class DriveTest
{
    Keyboard keyboard;

    InputSettings.BackgroundBehavior background;
    InputSettings.EditorInputBehaviorInPlayMode editorInput;

    [SetUp]
    public void SetUp()
    {
        // batch mode has no focused Game view, so input would be dropped
        var s = InputSystem.settings;
        background = s.backgroundBehavior;
        editorInput = s.editorInputBehaviorInPlayMode;
        s.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
        s.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
        keyboard = InputSystem.AddDevice<Keyboard>();
    }

    [TearDown]
    public void TearDown()
    {
        InputSystem.RemoveDevice(keyboard);
        InputSystem.settings.backgroundBehavior = background;
        InputSystem.settings.editorInputBehaviorInPlayMode = editorInput;
    }

    void Hold(params Key[] keys) => InputSystem.QueueStateEvent(keyboard, new KeyboardState(keys));

    static void AssertHitched(TruckController truck, Trailer trailer, string when)
    {
        float gap = Vector3.Distance(truck.transform.Find("FifthWheel").position, trailer.transform.Find("Kingpin").position);
        Assert.Less(gap, 0.15f, $"trailer came off the hitch {when}");
        Assert.Less(Vector3.Angle(trailer.transform.up, Vector3.up), 30f, $"trailer rolled over {when}");
    }

    /// At rest every spring should sit inside its travel, not bottomed out (wheels in the arches) or hanging.
    static void AssertRideHeight(params TruckWheel[] wheels)
    {
        foreach (var w in wheels)
        {
            var c = w.collider;
            c.GetWorldPose(out var center, out _);
            float compression = c.suspensionDistance - Vector3.Dot(c.transform.position - center, c.transform.up);
            Debug.Log($"{c.name} compression {compression:0.00} m");
            Assert.That(compression, Is.InRange(0.03f, 0.2f), $"{c.name} spring at {compression:0.00} m of {c.suspensionDistance} m");
        }
    }

    [UnityTest]
    public IEnumerator TruckAndTrailerDriveTurnAndReverse()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        var trailer = Object.FindAnyObjectByType<Trailer>();
        Assert.IsNotNull(truck, "no truck in DriveTest");
        Assert.IsNotNull(trailer, "no trailer in DriveTest");
        yield return new WaitForSeconds(1.5f);
        AssertHitched(truck, trailer, "while parked");
        AssertRideHeight(truck.wheels);
        AssertRideHeight(trailer.wheels);
        Assert.Greater(truck.transform.position.y, -0.5f, "truck fell through the ground");
        Assert.Less(Mathf.Abs(truck.ForwardSpeed), 0.3f, "truck creeps while parked");

        Hold(Key.W);
        yield return new WaitForSeconds(6f);
        Debug.Log($"after 6 s throttle: {truck.ForwardSpeed * 3.6f:0} km/h, gear {truck.Gearbox.Gear}");
        Assert.Greater(truck.ForwardSpeed, 4f, "throttle should reach 15 km/h in 6 s");
        Assert.Greater(Vector3.Dot(trailer.GetComponent<Rigidbody>().linearVelocity, truck.transform.forward), 3f, "trailer should follow");
        AssertHitched(truck, trailer, "while driving");

        // slow down before the turn, like a driver would: full lock at 30 km/h rolls a loaded rig
        Hold(Key.S);
        for (float t = 0f; t < 6f && truck.ForwardSpeed > 4f; t += Time.deltaTime) yield return null;
        float yaw = truck.transform.eulerAngles.y;
        Hold(Key.W, Key.D);
        yield return new WaitForSeconds(3f);
        Debug.Log($"turn exit speed {truck.ForwardSpeed * 3.6f:0} km/h");
        float turned = Mathf.DeltaAngle(yaw, truck.transform.eulerAngles.y);
        Debug.Log($"turned {turned:0} deg right");
        Assert.Greater(turned, 20f, "D should turn right");
        AssertHitched(truck, trailer, "in the turn");

        Hold(Key.S);
        yield return new WaitForSeconds(10f);
        Debug.Log($"after 10 s brake: {truck.ForwardSpeed * 3.6f:0} km/h, reverse {truck.Gearbox.InReverse}");
        Assert.IsTrue(truck.Gearbox.InReverse, "holding brake when stopped should select reverse");
        Assert.Less(truck.ForwardSpeed, -0.5f, "should be rolling backwards");
        Assert.Less(Vector3.Angle(truck.transform.up, Vector3.up), 30f, "truck rolled over");
        AssertHitched(truck, trailer, "while reversing");
        Hold();
    }
}
