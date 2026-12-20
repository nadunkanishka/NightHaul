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

    [UnityTest]
    public IEnumerator CabDrivesTurnsAndReverses()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        Assert.IsNotNull(truck, "no truck in DriveTest");
        yield return new WaitForSeconds(1.5f);
        Assert.Greater(truck.transform.position.y, -0.5f, "truck fell through the ground");
        Assert.Less(Mathf.Abs(truck.ForwardSpeed), 0.3f, "truck creeps while parked");

        Hold(Key.W);
        yield return new WaitForSeconds(6f);
        Debug.Log($"after 6 s throttle: {truck.ForwardSpeed * 3.6f:0} km/h, gear {truck.Gearbox.Gear}");
        Assert.Greater(truck.ForwardSpeed, 4f, "throttle should reach 15 km/h in 6 s");

        float yaw = truck.transform.eulerAngles.y;
        Hold(Key.W, Key.D);
        yield return new WaitForSeconds(3f);
        float turned = Mathf.DeltaAngle(yaw, truck.transform.eulerAngles.y);
        Debug.Log($"turned {turned:0} deg right");
        Assert.Greater(turned, 20f, "D should turn right");

        Hold(Key.S);
        yield return new WaitForSeconds(10f);
        Debug.Log($"after 10 s brake: {truck.ForwardSpeed * 3.6f:0} km/h, reverse {truck.Gearbox.InReverse}");
        Assert.IsTrue(truck.Gearbox.InReverse, "holding brake when stopped should select reverse");
        Assert.Less(truck.ForwardSpeed, -0.5f, "should be rolling backwards");
        Assert.Less(Vector3.Angle(truck.transform.up, Vector3.up), 30f, "truck rolled over");
        Hold();
    }
}
