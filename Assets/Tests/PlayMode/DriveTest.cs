using System.Collections;
using System.Linq;
using NightHaul.Road;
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
        Time.captureDeltaTime = 0.02f;   // same game time every frame, run as fast as the computer can
    }

    [TearDown]
    public void TearDown()
    {
        Time.captureDeltaTime = 0f;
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
        var trailer = truck.Trailer;   // the hitched one, not one parked in the yard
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

    /// Rolls the rig onto its side, then R must put it back on its wheels where it is:
    /// no drop from the sky, no trailer pulling it over again.
    [UnityTest]
    public IEnumerator ResetPutsRolledRigBackOnItsWheels()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        var trailer = truck.Trailer;   // the hitched one, not one parked in the yard
        var truckBody = truck.GetComponent<Rigidbody>();
        yield return new WaitForSeconds(1f);
        Debug.Log($"parked origin height {truck.transform.position.y:0.000} m");

        // tip the whole rig 90 degrees onto its right side and let it land
        var pivot = truck.transform.position;
        var roll = Quaternion.AngleAxis(-90f, truck.transform.forward);
        foreach (var body in new[] { truckBody, trailer.GetComponent<Rigidbody>() })
        {
            body.position = pivot + roll * (body.position - pivot) + Vector3.up * 1.5f;
            body.rotation = roll * body.rotation;
        }
        yield return new WaitForSeconds(3f);
        Assert.Greater(Vector3.Angle(truck.transform.up, Vector3.up), 60f, "test setup: truck should be on its side");

        Hold(Key.R);
        yield return null;
        Hold();
        float fallSpeed = 0f;
        for (float t = 0f; t < 3f; t += Time.fixedDeltaTime)
        {
            yield return new WaitForFixedUpdate();
            fallSpeed = Mathf.Max(fallSpeed, -truckBody.linearVelocity.y);
        }
        Debug.Log($"after reset: fastest fall {fallSpeed:0.0} m/s, tilt {Vector3.Angle(truck.transform.up, Vector3.up):0} deg");
        Assert.Less(fallSpeed, 1f, "reset should set the truck down, not drop it");
        Assert.Less(Vector3.Angle(truck.transform.up, Vector3.up), 10f, "truck should stay on its wheels after reset");
        AssertHitched(truck, trailer, "after reset");
        AssertRideHeight(truck.wheels);
    }

    /// Full throttle on a straight: the gearbox climbs the gears without hunting
    /// and the engine stays under its redline.
    [UnityTest]
    public IEnumerator GearboxShiftsCleanly()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        yield return new WaitForSeconds(1f);
        Hold(Key.W);
        int shifts = 0, gear = truck.Gearbox.Gear;
        float maxRpm = 0f;
        for (float t = 0f; t < 15f; t += Time.fixedDeltaTime)
        {
            yield return new WaitForFixedUpdate();
            if (truck.Gearbox.Gear != gear) { shifts++; gear = truck.Gearbox.Gear; }
            if (t > 2f) maxRpm = Mathf.Max(maxRpm, truck.EngineRpm);   // after the launch
        }
        Hold();
        Debug.Log($"15 s throttle: {shifts} shifts, top gear {gear}, max {maxRpm:0} rpm, {truck.ForwardSpeed * 3.6f:0} km/h");
        Assert.LessOrEqual(shifts, 8, "gearbox hunts between gears");
        Assert.AreEqual(truck.gearRatios.Length, gear, "should reach top gear");
        Assert.Less(maxRpm, truck.redlineRpm + 100f, "engine runs past the redline");
    }

    /// Full lock at speed with the loaded log trailer must not roll the rig.
    [UnityTest]
    public IEnumerator FullLockAtSpeedDoesNotRollOver()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        var trailer = truck.Trailer;   // the hitched one, not one parked in the yard
        yield return new WaitForSeconds(1f);
        Hold(Key.W);
        for (float t = 0f; t < 25f && truck.ForwardSpeed < 12.5f; t += Time.deltaTime) yield return null;
        Debug.Log($"turning in at {truck.ForwardSpeed * 3.6f:0} km/h");
        Assert.Greater(truck.ForwardSpeed, 11f, "test setup: reach 40 km/h");

        Hold(Key.W, Key.D);
        float worstTilt = 0f;
        for (float t = 0f; t < 6f; t += Time.fixedDeltaTime)
        {
            yield return new WaitForFixedUpdate();
            worstTilt = Mathf.Max(worstTilt, Vector3.Angle(truck.transform.up, Vector3.up), Vector3.Angle(trailer.transform.up, Vector3.up));
        }
        Hold();
        Debug.Log($"full lock at speed: worst tilt {worstTilt:0} deg");
        Assert.Less(worstTilt, 15f, "rig rolled over in the turn");
        AssertHitched(truck, trailer, "after the turn");
    }

    /// Drives one lap of the DriveLoop scene like a careful driver: over the hill,
    /// through the mud, staying on the road, in about 2 minutes.
    [UnityTest]
    public IEnumerator LoopLapTakesAboutTwoMinutes()
    {
        yield return SceneManager.LoadSceneAsync("DriveLoop");
        var truck = Object.FindAnyObjectByType<TruckController>();
        var trailer = truck.Trailer;   // the hitched one, not one parked in the yard
        var tiles = GameObject.Find("Road").transform.Cast<Transform>().ToArray();
        var gap = tiles[0].position - tiles[^1].Find("End").position;
        Assert.Less(gap.magnitude, 0.05f, "road does not close into a loop");

        // centre line every metre or so, with the speed a careful driver takes there
        var line = tiles.SelectMany(tile =>
        {
            int n = Mathf.RoundToInt(RoadTile.Length(tile));
            float speed = Mathf.Min(14f, Mathf.Sqrt(2f * RoadTile.Radius(tile)));
            if (tile.name.Contains("Mud")) speed = Mathf.Min(speed, 7f);
            return Enumerable.Range(0, n).Select(i => (pos: RoadTile.PoseAt(tile, i / (float)n).position, speed));
        }).ToArray();
        int count = line.Length;
        int at = Enumerable.Range(0, count).OrderBy(i => (line[i].pos - truck.transform.position).sqrMagnitude).First();

        var pad = InputSystem.AddDevice<Gamepad>();
        float seconds = 0f, worstOffset = 0f, worstTilt = 0f, lowestGrip = 1f, lowest = float.MaxValue, highest = float.MinValue;
        int driven = 0;
        yield return new WaitForSeconds(1f);
        while (driven < count && seconds < 240f)
        {
            // nearest point on the line, only ever moving forward
            while (Flat(line[(at + 1) % count].pos - truck.transform.position) <= Flat(line[at].pos - truck.transform.position))
            {
                at = (at + 1) % count;
                driven++;
            }
            float v = Mathf.Max(truck.ForwardSpeed, 0f);
            // slow enough to brake at 1.2 m/s2 for everything ahead
            float speed = Enumerable.Range(0, 80).Min(i => Mathf.Sqrt(line[(at + i) % count].speed * line[(at + i) % count].speed + 2f * 1.2f * i));
            // steer at a point ahead: pure pursuit, 4.8 m wheelbase
            float ahead = 7f + 0.6f * v;
            var target = truck.transform.InverseTransformPoint(line[(at + (int)ahead) % count].pos);
            float wanted = Mathf.Atan(2f * 4.8f * target.x / (target.x * target.x + target.z * target.z)) * Mathf.Rad2Deg;
            float lockAngle = Mathf.Min(truck.maxSteerAngle, Mathf.Atan(4.8f * truck.maxLateralAccel / Mathf.Max(v * v, 0.01f)) * Mathf.Rad2Deg);
            InputSystem.QueueStateEvent(pad, new GamepadState
            {
                leftStick = new Vector2(Mathf.Clamp(wanted / lockAngle, -1f, 1f), 0f),
                rightTrigger = Mathf.Clamp01((speed - v) * 1.5f),
                leftTrigger = Mathf.Clamp01((v - speed - 0.5f) * 0.3f),
            });
            yield return null;
            seconds += Time.deltaTime;

            worstOffset = Mathf.Max(worstOffset, Mathf.Sqrt(Flat(line[at].pos - truck.transform.position)));
            worstTilt = Mathf.Max(worstTilt, Vector3.Angle(truck.transform.up, Vector3.up), Vector3.Angle(trailer.transform.up, Vector3.up));
            lowestGrip = Mathf.Min(lowestGrip, truck.wheels[^1].collider.forwardFriction.stiffness);
            lowest = Mathf.Min(lowest, truck.transform.position.y);
            highest = Mathf.Max(highest, truck.transform.position.y);
        }
        float endGrip = truck.wheels[^1].collider.forwardFriction.stiffness;
        InputSystem.RemoveDevice(pad);
        Debug.Log($"lap of {count} m: {seconds:0} s, off line {worstOffset:0.0} m, tilt {worstTilt:0} deg, climb {highest - lowest:0.0} m, mud grip {lowestGrip:0.00}");
        Assert.GreaterOrEqual(driven, count, $"stuck after {driven} of {count} m");
        Assert.That(seconds, Is.InRange(100f, 140f), "a lap should take about 2 minutes");
        Assert.Less(worstOffset, 2.5f, "truck left the road");
        Assert.Less(worstTilt, 20f, "rig nearly rolled over");
        Assert.Greater(highest - lowest, 10f, "no hill on the loop");
        Assert.Less(lowestGrip, 0.7f, "mud should lower the wheel friction");
        Assert.AreEqual(1f, endGrip, "grip should come back after the mud");
        AssertHitched(truck, trailer, "during the lap");
    }

    static float Flat(Vector3 v) => v.x * v.x + v.z * v.z;

    void Press(Key key) => InputSystem.QueueStateEvent(keyboard, new KeyboardState(key));

    /// H while stopped drops the trailer on its landing legs, level, where it stood.
    [UnityTest]
    public IEnumerator DroppedTrailerStandsOnItsLegs()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        var trailer = truck.Trailer;
        yield return new WaitForSeconds(1.5f);
        float kingpinHeight = trailer.Kingpin.position.y;

        Press(Key.H);
        yield return null;
        Hold();
        yield return new WaitForSeconds(3f);
        Assert.IsFalse(trailer.Coupled, "H should drop the trailer");
        Assert.IsNull(truck.Trailer);
        Debug.Log($"dropped: kingpin moved {trailer.Kingpin.position.y - kingpinHeight:0.00} m, tilt {Vector3.Angle(trailer.transform.up, Vector3.up):0.0} deg");
        Assert.AreEqual(kingpinHeight, trailer.Kingpin.position.y, 0.1f, "nose should stay up on the legs");
        Assert.Less(Vector3.Angle(trailer.transform.up, Vector3.up), 3f, "parked trailer should stand level");
    }

    /// Drop the log trailer, back the cab under a parked trailer's kingpin, hitch it and drive off.
    [UnityTest]
    public IEnumerator HitchesAParkedTrailerAndPullsIt()
    {
        yield return SceneManager.LoadSceneAsync("DriveTest");
        var truck = Object.FindAnyObjectByType<TruckController>();
        var hitch = truck.GetComponent<FifthWheel>();
        var box = GameObject.Find("Trailer_Box").GetComponent<Trailer>();
        yield return new WaitForSeconds(1.5f);
        Press(Key.H);
        yield return null;
        Hold();
        yield return new WaitForSeconds(1f);
        Assert.IsNull(truck.Trailer, "test setup: log trailer dropped");

        // put the fifth wheel just under the parked trailer's kingpin, as if backed in
        var body = truck.GetComponent<Rigidbody>();
        var plate = truck.transform.Find("FifthWheel").localPosition;
        var at = box.Kingpin.position - box.transform.rotation * plate;
        body.position = new Vector3(at.x, body.position.y, at.z);
        body.rotation = box.transform.rotation;
        body.linearVelocity = body.angularVelocity = Vector3.zero;
        yield return new WaitForSeconds(1.5f);
        Assert.AreEqual(box, hitch.InReach, "parked box trailer should be in reach");

        Press(Key.H);
        yield return null;
        Hold(Key.W);
        yield return new WaitForSeconds(6f);
        Hold();
        Assert.AreEqual(box, truck.Trailer, "H should hitch the box trailer");
        Debug.Log($"pulling the box trailer at {truck.ForwardSpeed * 3.6f:0} km/h");
        Assert.Greater(truck.ForwardSpeed, 3f, "should pull away with the trailer");
        AssertHitched(truck, box, "after pulling away");
    }
}
