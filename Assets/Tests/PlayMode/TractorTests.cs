#if UNITY_EDITOR
using System.Collections;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

public class TractorTests : DrivingTest
{
    const float FrontAxle = 1.08f; // from the origin of the tractor
    const float DeckMiddle = -4.3f; // of the lowboy's low deck, from its pin
    // From touching the front step to all wheels clear of the slope behind them
    static NUnit.Framework.Constraints.RangeConstraint OnTheDeck => Is.InRange(-4.5f, -3.7f);

    /// Parks the lowboy with its tail towards the tractor, this many metres from the hinges of its ramps to the front axle.
    Trailer ParkInFront(float gap)
    {
        var trailer = Add("Trailers/Trailer_Lowboy", Site + Vector3.forward * (gap + FrontAxle + 9.16f), 0).GetComponent<Trailer>();
        Run(2);
        return trailer;
    }

    /// Where the middle of the tractor is on the trailer: sideways, up and along.
    Vector3 PlaceOn(Trailer trailer) => trailer.transform.InverseTransformPoint(Truck.transform.TransformPoint(0, 0, -0.07f));

    /// The ramps come down, the tractor drives up them into the low deck, stands still there, and backs out again.
    /// Also with half the pedal, and after a stop halfway up.
    [Test]
    public void DrivesOntoTheLowboyAndOffAgain([Values(1, 0.5f)] float pedal, [Values] bool stopOnRamp)
    {
        Place("Cargo_Tractor", "Cargo");
        var trailer = ParkInFront(5);
        Truck.RampsInReach.ToggleRamps();
        Run(3);
        if (stopOnRamp)
        {
            Run(10, pedal, until: () => PlaceOn(trailer).z > -9.9f);
            Run(1.5f, 0, 0, true);
        }
        var time = Run(40, pedal, until: () => PlaceOn(trailer).z > DeckMiddle - 2.7f);
        var upright = LeastUpright;
        Run(5, 0.3f, until: () => PlaceOn(trailer).z > DeckMiddle - 0.1f);
        Run(3, 0, 0, true);
        var place = PlaceOn(trailer);
        Debug.Log($"DATA tractor loaded in {time:0.0}s at {place} upright {upright:0.000}");
        Assert.AreEqual(0, place.x, 0.15f, "metres from the middle of the deck");
        Assert.AreEqual(0.72f, place.y, 0.15f, "height of the low deck");
        Assert.That(place.z, OnTheDeck, "metres behind the pin");
        Assert.Greater(upright, 0.8f, "it nearly tips over backwards");

        Assert.AreEqual(trailer, Truck.RampsInReach, "the ramps are out of reach from the deck");
        Truck.RampsInReach.ToggleRamps();
        Run(5, 0, 0, true);
        Assert.IsFalse(trailer.RampsDown, "the ramps did not close behind it");
        Assert.Less((PlaceOn(trailer) - place).magnitude, 0.05f, "it does not stand still on the deck");

        trailer.ToggleRamps();
        Run(3, 0, 0, true);
        time = Run(20, -1, until: () => PlaceOn(trailer).z < -14);
        Debug.Log($"DATA tractor off in {time:0.0}s at {PlaceOn(trailer)} upright {LeastUpright:0.000}");
        Assert.Less(time, 20, "it did not get off");
        Run(2);
        Assert.Greater(Truck.transform.up.y, 0.999f, "it does not stand on its wheels");
        Assert.AreEqual(Site.y, trailer.transform.position.y, 0.05f, "the trailer sank or tipped");
    }

    [Test]
    public void DrivesTurnsAndStops()
    {
        Place("Cargo_Tractor", "Cargo");
        Assert.AreEqual(Site.y, Truck.transform.position.y, 0.06f, "ride height");
        Assert.Greater(Truck.transform.up.y, 0.999f, "it leans");
        var before = Truck.transform.position;
        Run(5);
        Assert.Less((Truck.transform.position - before).magnitude, 0.02f, "it creeps");

        var to25 = Run(30, 1, until: () => Kmh > 25);
        Run(10, 1);
        var top = Kmh;
        Run(3, 1, 1);
        var (upright, heading) = (LeastUpright, Vector3.SignedAngle(Vector3.forward, Truck.transform.forward, Vector3.up));
        Run(4, 1, -1);
        upright = Mathf.Min(upright, LeastUpright);
        Run(5, 1);
        var stop = Run(10, 0, 0, true, () => Truck.Speed < 0.3f);
        Run(6, -1);
        Debug.Log($"DATA tractor 0-25 {to25:0.0}s top {top:0.0} heading {heading:0} upright {upright:0.000} stop {stop:0.0}s reverse {Kmh:0.0}");
        Assert.That(to25, Is.InRange(2, 15), "seconds to 25 km/h");
        Assert.AreEqual(30, top, 2, "top speed");
        Assert.Greater(heading, 40, "degrees turned right");
        Assert.Greater(upright, 0.95f, "it leans too far");
        Assert.Less(stop, 5, "seconds to stop");
        Assert.AreEqual(-12, Kmh, 2, "reverse speed");
    }

    [Test]
    public void RampsWaitForWhatIsInTheirWay()
    {
        Place("Cargo_Tractor", "Cargo");
        var trailer = ParkInFront(1.2f); // the ramps would come down on its hood
        trailer.ToggleRamps();
        Assert.IsFalse(trailer.RampsDown, "they came down on the tractor");
        Run(3, -1);
        Run(2, 0, 0, true);
        trailer.ToggleRamps();
        Assert.IsTrue(trailer.RampsDown);
    }

    /// A semi can move the ramps of its trailer, and does not drive off with them down.
    [Test]
    public void SemiWaitsUntilTheRampsAreUp()
    {
        Place("Truck_Semi_2Seat");
        var pin = Truck.Hitch.position;
        var trailer = Add("Trailers/Trailer_Lowboy", new Vector3(pin.x, Site.y, pin.z - 0.1f), 0).GetComponent<Trailer>();
        Run(2);
        Truck.ToggleTrailer();
        Run(4);
        Truck.RampsInReach.ToggleRamps();
        Run(3);
        var from = Truck.transform.position;
        Run(4, 1);
        Assert.Less(Vector3.Distance(from, Truck.transform.position), 0.1f, "it drove off with its ramps down");
        trailer.ToggleRamps();
        Run(3);
        Run(4, 1);
        Assert.Greater(Vector3.Distance(from, Truck.transform.position), 3, "it does not drive");
    }

    /// With the keys, in both test scenes: 5 picks the tractor, G opens the ramps and W drives up them.
    [UnityTest]
    public IEnumerator SceneTractorCanBeLoaded([Values("DriveTest", "LoopTest")] string scene)
    {
        Physics.simulationMode = SimulationMode.FixedUpdate;
        yield return EditorSceneManager.LoadSceneAsyncInPlayMode($"Assets/Scenes/{scene}.unity", new LoadSceneParameters(LoadSceneMode.Single));
        yield return null;
        using var keyboard = new TestKeyboard();
        var tractor = Object.FindAnyObjectByType<TruckPicker>().Trucks[4].GetComponent<Truck>();
        var trailer = Object.FindObjectsByType<Trailer>().Single(t => t.name == "Trailer_Lowboy");
        keyboard.Hold(Key.Digit5);
        yield return new WaitForSeconds(0.5f);
        Truck = tractor;
        float Along() => PlaceOn(trailer).z;
        // Drive up to the ramps, stop, open them and drive on
        keyboard.Hold(Key.W);
        for (var time = 0f; time < 20 && Along() < -9.16f - 9; time += Time.deltaTime) yield return null;
        keyboard.Hold(Key.Space);
        yield return new WaitForSeconds(2);
        keyboard.Hold(Key.G);
        yield return new WaitForSeconds(3);
        Assert.IsTrue(trailer.RampsDown, $"G did not open the ramps from {Along()}, in reach {tractor.RampsInReach}, free {trailer.RampsFree}");
        keyboard.Hold(Key.W);
        for (var time = 0f; time < 30 && Along() < DeckMiddle - 0.6f; time += Time.deltaTime) yield return null;
        keyboard.Hold(Key.Space);
        yield return new WaitForSeconds(3);
        Assert.That(Along(), OnTheDeck, "metres behind the pin");
        Assert.AreEqual(0.72f, PlaceOn(trailer).y, 0.15f, "height of the low deck");
    }
}
#endif
