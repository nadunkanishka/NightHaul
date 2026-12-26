#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

public class TrailerTests : DrivingTest
{
    static readonly string[] Trailers = { "Box", "Egg", "Flatbed", "HighSide", "Livestock", "Log", "Lowboy", "Tank" };
    static readonly string[] Semis = { "Truck_Semi_2Seat", "Truck_Semi_4Seat" };
    static IEnumerable<object[]> Pairs => Semis.SelectMany(s => Trailers.Select(t => new object[] { s, t }));

    float Gap(Trailer trailer) => Vector3.Distance(trailer.Pin.position, Truck.Hitch.position);
    float Bend(Trailer trailer) => Vector3.Angle(trailer.transform.forward, Truck.transform.forward);

    /// Parks a trailer with its pin this far behind the hitch.
    Trailer Park(string name, float behind, float heading = 0)
    {
        var place = Truck.Hitch.position - Truck.transform.forward * behind;
        var trailer = Add($"Trailers/Trailer_{name}", new Vector3(place.x, Site.y, place.z), heading).GetComponent<Trailer>();
        Run(2);
        return trailer;
    }

    void BackUpAndHitch(Trailer trailer)
    {
        Run(30, -1, until: () => Gap(trailer) < Truck.Speed * Truck.Speed / 10 + 0.1f); // brake in time
        Run(1, 0, 0, true);
        Assert.AreEqual(trailer, Truck.TrailerInReach, $"not in reach, the gap is {Gap(trailer):0.00} m");
        Truck.ToggleTrailer();
        Run(4);
        Assert.AreEqual(Truck, trailer.Truck);
        Assert.IsFalse(trailer.Busy, "still busy after 4 seconds");
        Assert.Less(Gap(trailer), 0.02f, "metres between the pin and the hitch");
    }

    [TestCaseSource(nameof(Trailers))]
    public void ParkedTrailerStandsStill(string name)
    {
        Place("Truck_Semi_2Seat");
        var trailer = Park(name, 10);
        var before = trailer.transform.position;
        Run(5);
        Debug.Log($"DATA {name} parked y {trailer.transform.position.y - Site.y:0.000} up {trailer.transform.up.y:0.0000}");
        Assert.AreEqual(Site.y, trailer.transform.position.y, 0.04f, "height");
        Assert.Greater(trailer.transform.up.y, 0.9995f, "it leans");
        Assert.Less((trailer.transform.position - before).magnitude, 0.02f, "it creeps");
    }

    /// Backs up, hitches, speeds up, turns both ways and stops.
    [TestCaseSource(nameof(Pairs))]
    public void HitchesAndPulls(string semi, string name)
    {
        Place(semi);
        var trailer = Park(name, 5);
        Assert.IsNull(Truck.TrailerInReach, "in reach from 5 m");
        BackUpAndHitch(trailer);

        var widest = 0f;
        bool Measure() { widest = Mathf.Max(widest, Gap(trailer)); return false; }
        var to50 = Run(60, 1, until: () => Measure() || Kmh > 50);
        Run(4, 0.4f, 0.5f, until: Measure);
        var right = Truck.transform.eulerAngles.y;
        Run(4, 0.4f, -0.5f, until: Measure);
        var upright = LeastUpright;
        Run(6, 0.4f, until: Measure);
        var bend = Bend(trailer);
        var from = Truck.transform.position;
        var speed = Kmh;
        var stop = Run(20, -1, until: () => Measure() || Truck.Speed < 0.5f);
        Debug.Log($"DATA {semi} {name} 0-50 {to50:0.0}s heading {right:0} upright {upright:0.000} bend {bend:0.0} gap {widest:0.000} stop from {speed:0} in {stop:0.0}s {(Truck.transform.position - from).magnitude:0}m end bend {Bend(trailer):0.0}");
        Assert.That(to50, Is.InRange(10, 30), "seconds to 50 km/h");
        Assert.That(right, Is.InRange(10, 170), "it did not turn right");
        Assert.Greater(upright, 0.97f, "it leans too far");
        Assert.Less(bend, 5, "the trailer does not follow straight");
        Assert.Less(stop, 7, "seconds to stop");
        Assert.Less(Bend(trailer), 10, "it folds when it brakes");
        Assert.Less(widest, 0.05f, "the pin leaves the hitch");
    }

    /// Full lock with one key, at walking pace and at top speed, must not tip an empty trailer.
    /// Carpet road is the hardest: the more a tyre grips, the easier it tips.
    [Test]
    public void FullLockDoesNotTipIt([ValueSource(nameof(Trailers))] string name, [Values("Gravel", "Asphalt")] string surface)
    {
        Place("Truck_Semi_2Seat");
        Surface(surface);
        var trailer = Park(name, 3);
        BackUpAndHitch(trailer);
        Run(12, 0.3f, 1);
        var (slow, bend) = (LeastUpright, Bend(trailer));
        Run(10, 0.3f);
        Run(90, 1, until: () => Kmh > 75);
        var top = Kmh;
        Run(3, 1, 1);
        var fast = LeastUpright;
        Run(5, 1, -1);
        Debug.Log($"DATA {name} {surface} slow {slow:0.000} bend {bend:0} top {top:0} right {fast:0.000} left {LeastUpright:0.000} gap {Gap(trailer):0.000}");
        Assert.Greater(bend, 15, "it did not bend in a tight turn");
        Assert.Greater(top, 75, "km/h");
        Assert.Greater(Mathf.Min(slow, fast, LeastUpright), 0.95f, "it leans too far");
        Assert.Less(Gap(trailer), 0.05f, "the pin left the hitch");
    }

    [TestCaseSource(nameof(Trailers))]
    public void ReversesAndFoldsWithoutTrouble(string name)
    {
        Place("Truck_Semi_2Seat");
        var trailer = Park(name, 3);
        BackUpAndHitch(trailer);
        var from = trailer.transform.position;
        Run(5, -1);
        var (back, bend) = (from.z - trailer.transform.position.z, Bend(trailer));
        Run(25, -1, 1); // hold the steering until it is folded up
        Debug.Log($"DATA {name} back {back:0.0}m bend {bend:0.0} folded {Bend(trailer):0} upright {LeastUpright:0.000} gap {Gap(trailer):0.000}");
        Assert.Greater(back, 5, "metres reversed");
        Assert.Less(bend, 10, "it does not reverse straight"); // a little is normal: backwards, a trailer drifts further off by itself
        Assert.That(Bend(trailer), Is.InRange(40, 90), "degrees folded");
        Assert.Greater(LeastUpright, 0.95f, "it leans too far");
        Assert.Less(Gap(trailer), 0.05f, "the pin left the hitch");
    }

    [Test]
    public void ParksOneTrailerAndTakesAnother()
    {
        Place("Truck_Semi_2Seat");
        var first = Park("Log", 3);
        BackUpAndHitch(first);
        Run(6, 1);
        Truck.ToggleTrailer();
        Run(1, 1);
        Assert.AreEqual(Truck, first.Truck, "it let go while driving");

        Run(20, -1, until: () => Truck.Speed < 0.3f);
        Run(1, 0, 0, true);
        Truck.ToggleTrailer();
        Run(3);
        Assert.IsNull(first.Truck, "it did not let go");
        Assert.IsNull(Truck.Trailer);
        var parked = first.transform.position;
        Run(8, 1);
        Assert.Greater(Gap(first), 10, "the truck did not drive away");
        Assert.Less((first.transform.position - parked).magnitude, 0.05f, "the parked trailer moved");
        Assert.AreEqual(Site.y, first.transform.position.y, 0.04f, "the parked trailer sank");

        Run(20, -1, until: () => Truck.Speed < 0.3f);
        Run(1, 0, 0, true);
        BackUpAndHitch(Park("Lowboy", 3));
    }

    [TestCase("Truck_Semi_2Seat", 0.2f, 0, true)]
    [TestCase("Truck_Semi_2Seat", 0.2f, 10, true)]
    [TestCase("Truck_Semi_2Seat", 0.7f, 0, false, TestName = "HitchesOnlyInReach(too far)")]
    [TestCase("Truck_Semi_2Seat", 0.2f, 25, false, TestName = "HitchesOnlyInReach(too crooked)")]
    public void HitchesOnlyInReach(string semi, float behind, float heading, bool can)
    {
        Place(semi);
        var trailer = Park("Flatbed", behind, heading);
        Truck.ToggleTrailer();
        Run(4);
        Assert.AreEqual(can, trailer.Truck == Truck);
        if (!can) return;
        Assert.Less(Gap(trailer), 0.02f, "metres between the pin and the hitch");
        Assert.Greater(trailer.transform.up.y, 0.999f, "it leans");
    }

    [Test]
    public void DumpTruckHasNoHitch()
    {
        Place("Truck_Dump_2Seat");
        Assert.IsNull(Truck.Hitch);
        Truck.ToggleTrailer();
        Assert.IsNull(Truck.Trailer);
    }

    /// In the test scene: S and H fetch the trailer behind the truck, W pulls it, and 1 puts both back.
    [UnityTest]
    public IEnumerator SceneTrailerCanBeHitched([Values("DriveTest", "LoopTest")] string scene)
    {
        Physics.simulationMode = SimulationMode.FixedUpdate;
        yield return EditorSceneManager.LoadSceneAsyncInPlayMode($"Assets/Scenes/{scene}.unity", new LoadSceneParameters(LoadSceneMode.Single));
        yield return null;
        using var keyboard = new TestKeyboard();
        Assert.AreEqual(8, Object.FindObjectsByType<Trailer>().Length);
        var truck = Object.FindAnyObjectByType<TruckPicker>().Trucks[0].GetComponent<Truck>();
        var start = truck.transform.position;

        keyboard.Hold(Key.S);
        var target = Object.FindObjectsByType<Trailer>().OrderBy(t => Vector3.Distance(t.Pin.position, truck.Hitch.position)).First();
        var parked = target.transform.position;
        for (var time = 0f; time < 20 && Vector3.Distance(target.Pin.position, truck.Hitch.position) > truck.Speed * truck.Speed / 10 + 0.1f; time += Time.deltaTime) yield return null;
        keyboard.Hold(Key.Space);
        yield return new WaitForSeconds(1);
        keyboard.Hold(Key.H);
        yield return new WaitForSeconds(3);
        Assert.AreEqual(target, truck.Trailer, "H did not hitch it");
        var from = target.transform.position;
        keyboard.Hold(Key.W);
        yield return new WaitForSeconds(4);
        Assert.Greater(Vector3.Dot(target.transform.position - from, target.transform.forward), 5, "the trailer did not follow");

        keyboard.Hold(Key.Digit1);
        yield return new WaitForSeconds(1);
        Assert.IsNull(truck.Trailer);
        Assert.Less(Vector3.Distance(truck.transform.position, start), 0.2f, "the truck is not back");
        Assert.Less(Vector3.Distance(target.transform.position, parked), 0.3f, "the trailer is not back");
        Assert.Greater(Mathf.Min(truck.transform.up.y, target.transform.up.y), 0.999f, "one of them leans");
    }
}
#endif
