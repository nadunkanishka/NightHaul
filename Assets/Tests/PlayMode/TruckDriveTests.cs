#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using Object = UnityEngine.Object;

public class TruckDriveTests
{
    static readonly string[] Trucks = { "Truck_Semi_2Seat", "Truck_Semi_4Seat", "Truck_Dump_2Seat", "Truck_Dump_4Seat" };
    static readonly string[] Dumps = { "Truck_Dump_2Seat", "Truck_Dump_4Seat" };

    // High up, clear of a scene that an earlier test left open
    static readonly Vector3 Site = new(0, 500, 0);

    readonly List<GameObject> things = new();
    Truck truck;
    float leastUpright;

    [SetUp]
    public void StepPhysicsByHand() => Physics.simulationMode = SimulationMode.Script;

    [TearDown]
    public void CleanUp()
    {
        Physics.simulationMode = SimulationMode.FixedUpdate;
        foreach (var thing in things) Object.DestroyImmediate(thing);
        things.Clear();
    }

    void Place(string name)
    {
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.transform.localScale = new Vector3(4000, 1, 4000);
        ground.transform.position = Site + Vector3.down * 0.5f;
        things.Add(ground);
        var made = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Trucks/{name}.prefab"), Site, Quaternion.identity);
        things.Add(made);
        made.GetComponent<TruckControls>().enabled = false;
        truck = made.GetComponent<Truck>();
        Run(2); // settle on the wheels
    }

    /// Drives for some seconds, or until the condition is met. Returns the seconds it took.
    float Run(float seconds, float throttle = 0, float steer = 0, bool handbrake = false, Func<bool> until = null)
    {
        (truck.Throttle, truck.Steer, truck.Handbrake) = (throttle, steer, handbrake);
        leastUpright = 1;
        for (var time = 0f; time < seconds; time += Time.fixedDeltaTime)
        {
            if (until != null && until()) return time;
            truck.Drive();
            Physics.Simulate(Time.fixedDeltaTime);
            leastUpright = Mathf.Min(leastUpright, truck.transform.up.y);
        }
        return seconds;
    }

    float Kmh => truck.Speed * 3.6f;

    [TestCaseSource(nameof(Trucks))]
    public void StandsLevelAndStill(string name)
    {
        Place(name);
        Assert.AreEqual(Site.y, truck.transform.position.y, 0.05f, "ride height");
        Assert.Greater(truck.transform.up.y, 0.9995f, "it leans");
        var before = truck.transform.position;
        Run(5);
        Assert.Less((truck.transform.position - before).magnitude, 0.02f, "it creeps");
    }

    [TestCaseSource(nameof(Trucks))]
    public void SpeedsUpSlowlyThenStops(string name)
    {
        Place(name);
        var to50 = Run(60, 1, until: () => Kmh > 50);
        var to75 = to50 + Run(60, 1, until: () => Kmh > 75);
        Run(20, 1);
        Debug.Log($"DATA {name} 0-50 {to50:0.0}s 0-75 {to75:0.0}s top {Kmh:0.0} gear {truck.Gear} drift {truck.transform.position.x:0.00}");
        Assert.That(to50, Is.InRange(8, 20), "seconds to 50 km/h");
        Assert.AreEqual(80, Kmh, 3, "top speed");
        Assert.Less(Mathf.Abs(truck.transform.position.x), 5, "it pulls to one side");

        var from = truck.transform.position;
        var time = Run(20, -1, until: () => truck.Speed < 0.5f);
        Debug.Log($"DATA {name} brake {time:0.0}s {(truck.transform.position - from).magnitude:0}m upright {leastUpright:0.000}");
        Assert.That(time, Is.InRange(3, 7), "seconds to stop");
        Assert.Greater(leastUpright, 0.98f, "it nearly tips over its nose");
    }

    [TestCaseSource(nameof(Trucks))]
    public void BrakesFirstThenReverses(string name)
    {
        Place(name);
        Run(5, 1);
        var furthest = 0f;
        Run(10, -1, until: () => { furthest = Mathf.Max(furthest, truck.transform.position.z); return false; });
        Assert.AreEqual(-12, Kmh, 2, "reverse speed");
        Assert.Less(truck.transform.position.z, furthest - 5, "metres reversed");
    }

    /// Full lock at walking pace and at top speed. The driver can do this with one key, so it must not tip an empty truck.
    [TestCaseSource(nameof(Trucks))]
    public void FullLockTurnsWithoutTipping(string name)
    {
        Place(name);
        Run(30, 0.5f, until: () => Kmh > 12);
        var before = truck.transform.forward;
        Run(3, 0, 1);
        var turned = Vector3.SignedAngle(before, truck.transform.forward, Vector3.up);
        Run(60, 1, until: () => Kmh > 75);
        before = truck.transform.forward;
        Run(2, 1, 1);
        var fast = Vector3.SignedAngle(before, truck.transform.forward, Vector3.up);
        var upright = leastUpright;
        Run(4, 1, -1); // and straight over to the other side
        Debug.Log($"DATA {name} slow turn {turned:0} fast turn {fast:0} upright {upright:0.000} {leastUpright:0.000} at {Kmh:0}");
        Assert.Greater(turned, 40, "degrees turned right at low speed");
        Assert.Greater(fast, 10, "degrees turned right at top speed");
        Assert.Greater(Mathf.Min(upright, leastUpright), 0.95f, "it leans too far");
    }

    [TestCaseSource(nameof(Trucks))]
    public void HandbrakeStopsIt(string name)
    {
        Place(name);
        Run(30, 1, until: () => Kmh > 30);
        Assert.Less(Run(10, 1, 0, true, () => truck.Speed < 0.3f), 6, "seconds to stop");
    }

    [TestCaseSource(nameof(Dumps))]
    public void LoadStaysInTheBedOnACarefulDrive(string name)
    {
        Place(name);
        var bed = truck.GetComponentsInChildren<MeshFilter>().Single(p => p.name == "SM_Truck_Bed").transform;
        var crates = Enumerable.Range(0, 6).Select(i =>
        {
            var crate = GameObject.CreatePrimitive(PrimitiveType.Cube);
            things.Add(crate);
            crate.transform.localScale = Vector3.one * 0.6f;
            crate.transform.position = bed.TransformPoint(i % 2 * 0.8f - 0.4f, 0.55f, i / 2 * 0.8f + 0.4f);
            crate.AddComponent<Rigidbody>().mass = 80;
            return crate.transform;
        }).ToArray();
        Run(2);
        Run(20, 0.6f, until: () => Kmh > 35);
        Run(6, 0.3f, 0.4f);
        Run(6, 0.3f, -0.4f);
        Run(20, -0.4f, until: () => truck.Speed < 0.5f);
        foreach (var crate in crates)
        {
            var place = bed.InverseTransformPoint(crate.position);
            Debug.Log($"DATA {name} crate {place}");
            Assert.That(place.x, Is.InRange(-1.1f, 1.1f), "sideways");
            Assert.That(place.y, Is.InRange(0.1f, 1.6f), "height");
            Assert.That(place.z, Is.InRange(-0.1f, 2.8f), "along the bed");
        }
    }

    /// Each truck in the test scene can be picked, and the W and D keys drive it.
    [UnityTest]
    public IEnumerator SceneCanBeDriven()
    {
        Physics.simulationMode = SimulationMode.FixedUpdate;
        yield return EditorSceneManager.LoadSceneAsyncInPlayMode("Assets/Scenes/DriveTest.unity", new LoadSceneParameters(LoadSceneMode.Single));
        yield return null;
        using var keyboard = new TestKeyboard();
        var picker = Object.FindAnyObjectByType<TruckPicker>();
        Assert.AreEqual(4, picker.Trucks.Length);
        for (var i = 0; i < 4; i++)
        {
            keyboard.Hold(Key.Digit1 + i);
            yield return new WaitForSeconds(0.2f);
            var picked = picker.Trucks[i].transform;
            Assert.AreEqual(picked, picker.View.Target);
            var start = picked.position;
            keyboard.Hold(Key.W);
            yield return new WaitForSeconds(3);
            keyboard.Hold(Key.W, Key.D);
            yield return new WaitForSeconds(1.5f);
            Assert.Greater(picked.position.z - start.z, 5, $"{picked.name} did not drive");
            Assert.Greater(picked.forward.x, 0.05f, $"{picked.name} did not turn right");
            Assert.Greater(picked.up.y, 0.98f, $"{picked.name} leans");
        }
    }
}
#endif
