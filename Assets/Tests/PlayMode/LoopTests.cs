#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

/// Drives around the loop of the LoopTest scene.
public class LoopTests : DrivingTest
{
    const int Hill = 180, Mud = 570; // points of the road: halfway up the hill, and in the middle of the mud

    static readonly string[] Trailers = { "Box", "Egg", "Flatbed", "HighSide", "Livestock", "Log", "Lowboy", "Tank" };

    Road road;
    Trailer trailer;

    IEnumerator Open()
    {
        Physics.simulationMode = SimulationMode.FixedUpdate;
        yield return EditorSceneManager.LoadSceneAsyncInPlayMode("Assets/Scenes/LoopTest.unity", new LoadSceneParameters(LoadSceneMode.Single));
        yield return null;
        road = Object.FindAnyObjectByType<Road>();
    }

    /// Puts a truck on the road, with a trailer or without, and takes over from the keyboard.
    IEnumerator Open(string truck, string pulls, int point)
    {
        yield return Open();
        Physics.simulationMode = SimulationMode.Script;
        foreach (var controls in Object.FindObjectsByType<TruckControls>()) controls.enabled = false;
        Truck = Object.FindObjectsByType<Truck>().Single(t => t.name == truck);
        trailer = pulls == null ? null : Object.FindObjectsByType<Trailer>().Single(t => t.name == "Trailer_" + pulls);
        // The truck goes to the trailer, hitches it, and then both go to the road
        if (trailer)
        {
            Things.Add(trailer.gameObject);
            Truck.Body.Place(new Pose(trailer.Pin.position + trailer.transform.rotation * -Truck.transform.InverseTransformPoint(Truck.Hitch.position), trailer.transform.rotation));
            Physics.Simulate(Time.fixedDeltaTime);
            Truck.ToggleTrailer();
            Assert.AreEqual(trailer, Truck.Trailer, "hitched");
            Run(3);
        }
        PutAt(point);
    }

    /// For tests that put a truck beside the road, where a tree can stand.
    static void ClearTheForest() => GameObject.Find("Nature").SetActive(false);

    void PutAt(int point)
    {
        Truck.Body.Place(road.At(point));
        Physics.SyncTransforms();
        Truck.transform.SetPositionAndRotation(Truck.Body.position, Truck.Body.rotation);
        Truck.Recover();
        Run(2);
    }

    /// Steers along the road like a careful driver, for some seconds or a number of points. Returns the seconds it took.
    float Follow(float seconds, int distance, out float furthestOff)
    {
        var (at, driven, off, upright) = (road.Nearest(Truck.transform.position), 0, 0f, 1f);
        var time = 0f;
        for (; time < seconds && driven < distance; time += 0.1f)
        {
            // The road is searched only near the last place, because it is a loop
            var next = Enumerable.Range(at, 12).OrderBy(i => (road.At(i).position - Truck.transform.position).sqrMagnitude).First();
            (driven, at) = (driven + next - at, next);
            var toSide = Truck.transform.InverseTransformPoint(road.At(at + 4 + (int)(Truck.Speed / 3)).position);
            var bend = Enumerable.Range(1, 5).Max(i => Vector3.Angle(road.At(at + i * 4).forward, road.At(at + i * 4 + 4).forward)) * Mathf.Deg2Rad / 8; // of the tightest curve ahead, 1 / radius
            var speed = Mathf.Min(50 / 3.6f, Mathf.Sqrt(2 / Mathf.Max(bend, 0.001f)));
            Run(0.1f, Mathf.Clamp((speed - Truck.Speed) * 0.5f, -0.5f, 1), Mathf.Clamp(Mathf.Atan2(toSide.x, toSide.z) * 4, -1, 1));
            upright = Mathf.Min(upright, LeastUpright);
            off = Mathf.Max(off, Mathf.Abs(road.At(at).position.x - Truck.transform.position.x) < 50 ? Vector3.ProjectOnPlane(road.At(at).position - Truck.transform.position, Vector3.up).magnitude : 99);
        }
        (LeastUpright, furthestOff) = (upright, off);
        return time;
    }

    /// Step 2 is done when the truck pulls a trailer around the full loop, in about 2 minutes, over the hill and through the mud.
    [UnityTest]
    public IEnumerator PullsATrailerAroundTheLoop([Values("Truck_Semi_2Seat", "Truck_Semi_4Seat")] string truck, [ValueSource(nameof(Trailers))] string pulls)
    {
        yield return Open(truck, pulls, 0);
        CheckLap();
        Assert.AreEqual(trailer, Truck.Trailer, "the trailer came loose");
        Assert.Less(Vector3.Distance(trailer.Pin.position, Truck.Hitch.position), 0.05f, "metres between the pin and the hitch");
    }

    [UnityTest]
    public IEnumerator DumpTruckDrivesAroundTheLoop([Values("Truck_Dump_2Seat", "Truck_Dump_4Seat")] string truck)
    {
        yield return Open(truck, null, 0);
        CheckLap();
    }

    void CheckLap()
    {
        var time = Follow(240, road.Points.Length, out var off);
        Debug.Log($"DATA lap {Truck.name} {(trailer ? trailer.name : "-")} {time:0}s off {off:0.0}m upright {LeastUpright:0.000}");
        Assert.That(time, Is.InRange(90, 150), "seconds for one lap");
        Assert.Less(off, 3.2f, "metres from the middle of the road"); // further, and the wheels leave the road
        Assert.Greater(LeastUpright, 0.96f, "it nearly rolled over");
    }

    /// Every prop is there, stands on the ground, and leaves the road free. The pieces of the guardrail and the wires meet.
    [UnityTest]
    public IEnumerator PropsStandBesideTheRoad()
    {
        yield return Open();
        var props = GameObject.Find("Roadside").transform.Cast<Transform>().ToArray();
        Assert.AreEqual(18, props.Select(p => p.name).Distinct().Count(), "kinds of props");
        foreach (var prop in props)
        {
            var ground = Physics.RaycastAll(prop.position + Vector3.up * 20, Vector3.down, 40).Where(h => h.collider.GetComponent<Ground>()).Max(h => h.point.y);
            Assert.That(prop.position.y - ground, Is.InRange(-0.6f, 0.15f), $"{prop.name} at {prop.position}: metres above the ground");
            foreach (var part in prop.GetComponentsInChildren<Collider>())
                Assert.Greater(road.Points.Min(p => Vector3.Distance(part.ClosestPoint(p + Vector3.up), p + Vector3.up)), 4.5f, $"{prop.name} at {prop.position}: metres from the middle of the road");
        }
        var rails = props.Where(p => p.name.Contains("Guardrail")).ToArray();
        for (var i = 1; i < rails.Length; i++) Assert.Less(Vector3.Distance(rails[i - 1].Find("End").position, rails[i].position), 0.01f, $"metres between guardrails {i - 1} and {i}");
        var poles = props.Where(p => p.name.Contains("UtilityPole")).ToArray();
        foreach (var wires in props.Where(p => p.name.Contains("UtilityWires")))
            foreach (var end in new[] { wires.position, wires.Find("End").position })
                Assert.Less(poles.Min(p => Vector3.Distance(p.position, end)), 0.05f, "metres from the wires to the pole");
    }

    /// Every truck, trailer, load, road tile, roadside prop and nature model that is in Unity.
    [UnityTest]
    public IEnumerator EveryModelIsInTheScene()
    {
        yield return Open();
        var there = Object.FindObjectsByType<Transform>().Select(t => t.name).ToHashSet();
        var models = Directory.GetFiles("Assets/Models", "*.fbx", SearchOption.AllDirectories).Select(Path.GetFileNameWithoutExtension).ToArray();
        Assert.Greater(models.Length, 200);
        Assert.IsEmpty(models.Where(m => !there.Contains(m)), "models that are not in the scene");
    }

    /// The forest leaves both roads and the yard free, and stands on the ground.
    [UnityTest]
    public IEnumerator ForestStandsBesideTheRoad()
    {
        yield return Open();
        foreach (var plant in GameObject.Find("Nature").transform.Cast<Transform>())
        {
            var ground = Physics.RaycastAll(plant.position + Vector3.up * 50, Vector3.down, 100).Where(h => h.collider.GetComponent<Ground>()).ToArray();
            Assert.IsTrue(ground.All(h => h.collider is TerrainCollider), $"{plant.name} at {plant.position} stands on the road");
            Assert.Less(Mathf.Abs(ground.Max(h => h.point.y) - plant.position.y), 0.05f, $"{plant.name} at {plant.position}: metres above the ground");
            foreach (var part in plant.GetComponentsInChildren<Collider>())
                Assert.Greater(road.Points.Min(p => Vector3.Distance(part.ClosestPoint(p + Vector3.up), p + Vector3.up)), 5, $"{plant.name} at {plant.position}: metres from the middle of the road");
        }
    }

    /// The loads in the yard do not roll away or fall over.
    [UnityTest]
    public IEnumerator LoadsStandStillInTheYard()
    {
        yield return Open();
        yield return new WaitForSeconds(2);
        var loads = GameObject.Find("Loads").transform.Cast<Transform>().ToArray();
        var before = loads.Select(l => l.position).ToArray();
        yield return new WaitForSeconds(2);
        for (var i = 0; i < loads.Length; i++) Assert.Less(Vector3.Distance(before[i], loads[i].position), 0.03f, $"{loads[i].name} moves");
    }

    [UnityTest]
    public IEnumerator StartsAgainOnTheHillAndInTheMud([Values(Hill - 30, Mud)] int point)
    {
        yield return Open("Truck_Semi_4Seat", "Lowboy", point);
        var before = Truck.transform.position;
        Run(5);
        Assert.Less(Vector3.Distance(Truck.transform.position, before), 0.1f, "it rolls away");
        var time = Follow(60, 25, out _);
        Debug.Log($"DATA start at {point}: 50 m in {time:0.0}s");
        Assert.Less(time, 40, "seconds for 50 m");
    }

    [UnityTest]
    public IEnumerator MudIsSlowerAndSlippery()
    {
        yield return Open("Truck_Semi_2Seat", null, 0);
        var results = new[] { 20, Mud - 5 }.Select(point =>
        {
            PutAt(point);
            Run(3, 1);
            var speed = Kmh;
            Truck.Body.linearVelocity = Truck.transform.forward * 8;
            var from = Truck.transform.position;
            Run(10, -1, until: () => Truck.Speed < 0.5f);
            return (speed, brakes: Vector3.Distance(from, Truck.transform.position));
        }).ToArray();
        Debug.Log($"DATA carpet and mud: {results[0]} {results[1]}");
        Assert.Less(results[1].speed, results[0].speed * 0.85f, "km/h after 3 seconds");
        Assert.Greater(results[1].brakes, results[0].brakes * 1.15f, "metres to stop");
    }

    /// Lying on its side or its roof, beside the road or on it, the truck and its trailer come back upright and can drive on.
    [UnityTest]
    public IEnumerator ComesBackAfterARollover([Values(0, Hill, Mud, 440)] int point, [Values(90, 180)] int roll)
    {
        yield return Open("Truck_Semi_2Seat", "Tank", point);
        ClearTheForest();
        var pose = road.At(point);
        var fallen = new Pose(pose.position + pose.right * 12 + Vector3.up * 4, pose.rotation * Quaternion.Euler(0, 20, roll));
        Truck.Body.Place(fallen);
        trailer.PlaceBehind(fallen);
        Run(4);
        Assert.Less(Truck.transform.up.y, 0.6f, "it did not lie down");

        Truck.Recover();
        Run(3);
        var place = road.At(road.Nearest(Truck.transform.position));
        Assert.Greater(LeastUpright, 0.98f, "upright");
        Assert.Less(Vector3.Distance(place.position, Truck.transform.position), 1.5f, "metres from the middle of the road");
        Assert.Less(Vector3.Distance(pose.position, place.position), 20, "metres from where it fell");
        Assert.AreEqual(trailer, Truck.Trailer, "hitched");
        Assert.Less(Vector3.Distance(trailer.Pin.position, Truck.Hitch.position), 0.05f, "metres between the pin and the hitch");
        Assert.Less(Follow(30, 10, out _), 29, "seconds to drive on for 20 m");
    }

    [UnityTest]
    public IEnumerator ComesBackBesideAParkedTrailerNotInsideIt([ValueSource(nameof(Trailers))] string name)
    {
        yield return Open("Truck_Semi_2Seat", null, 60);
        ClearTheForest();
        var parked = Object.FindObjectsByType<Trailer>().Single(t => t.name == "Trailer_" + name);
        // The truck leaves first: two bodies in one place throw each other far away
        Truck.Body.Place(new Pose(road.At(60).position + Vector3.right * 8, Quaternion.Euler(0, 0, 90)));
        parked.Body.Place(road.At(60));
        Physics.SyncTransforms();
        Physics.Simulate(Time.fixedDeltaTime);
        Run(2);
        Truck.Recover();
        Run(3);
        Assert.Greater(LeastUpright, 0.98f, "upright");
        Assert.Less(Vector3.Distance(parked.transform.position, road.At(60).position), 0.5f, "it pushed the parked trailer");
    }

    /// With the keys: a short press of R does nothing, holding it for 2 seconds puts the truck on the road.
    [UnityTest]
    public IEnumerator HoldingRBringsItBack()
    {
        yield return Open();
        using var keyboard = new TestKeyboard();
        var truck = Object.FindAnyObjectByType<TruckPicker>().Trucks[0].transform;
        var start = truck.position;
        keyboard.Hold(Key.R);
        yield return new WaitForSeconds(1);
        keyboard.Hold();
        yield return new WaitForSeconds(1.5f);
        Assert.Less(Vector3.Distance(start, truck.position), 0.5f, "a short press moved it");
        keyboard.Hold(Key.R);
        yield return new WaitForSeconds(2.5f);
        Assert.Less(Vector3.Distance(road.At(road.Nearest(truck.position)).position, truck.position), 1, "it is not on the road");
    }
}
#endif
