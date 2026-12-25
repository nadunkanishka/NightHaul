#if UNITY_EDITOR
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEngine;

public class CargoTests : DrivingTest
{
    Trailer trailer;

    void Step(float seconds)
    {
        for (var time = 0f; time < seconds; time += Time.fixedDeltaTime)
        {
            trailer.Step();
            Physics.Simulate(Time.fixedDeltaTime);
        }
    }

    void ParkTrailer(string name)
    {
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.transform.localScale = new Vector3(100, 1, 100);
        ground.transform.position = Site + Vector3.down * 0.5f;
        Things.Add(ground);
        trailer = Add($"Trailers/Trailer_{name}", Site, 0).GetComponent<Trailer>();
        Step(2);
    }

    /// Puts a load on one of the trailer's Mount_ points, some metres to the front of it.
    Transform Put(string load, string mount, float forward = 0)
    {
        var point = trailer.GetComponentsInChildren<Transform>().Single(p => p.name.EndsWith(mount));
        return Add($"Cargo/Cargo_{load}", point.position + new Vector3(0, 0.02f, forward), 0).transform;
    }

    void StandsStill(float upright, params Transform[] loads)
    {
        Step(2);
        var before = loads.Select(l => l.position).ToArray();
        Step(5);
        for (var i = 0; i < loads.Length; i++)
        {
            Debug.Log($"DATA {loads[i].name} {i} moved {(loads[i].position - before[i]).magnitude:0.000} up {loads[i].up.y:0.0000}");
            Assert.Less((loads[i].position - before[i]).magnitude, 0.03f, $"{loads[i].name} moves");
            Assert.Greater(loads[i].up.y, upright, $"{loads[i].name} leans");
        }
    }

    [Test]
    public void DuckStandsOnTheLowboy()
    {
        ParkTrailer("Lowboy");
        StandsStill(0.99f, Put("Duck", "Mount_Load"));
    }

    [Test]
    public void MilkStandsOnTheLowboy()
    {
        ParkTrailer("Lowboy");
        StandsStill(0.99f, Put("MilkCarton", "Mount_Load", 0.8f), Put("MilkBottle", "Mount_Load", -0.98f));
    }

    /// The straw is round, so an egg may lie a little tilted.
    [Test]
    public void EggsLieInTheirNests()
    {
        ParkTrailer("Egg");
        StandsStill(0.9f, Enumerable.Range(1, 8).Select(i => Put(i % 2 == 0 ? "EggBrown" : "EggWhite", $"Mount_Egg_{i}")).ToArray());
    }

    /// A single log may roll to the posts, but not off the trailer.
    [Test]
    public void LogStaysBetweenThePosts([Values("Pine", "Birch", "Oak", "Dead", "Mossy", "Peeled")] string kind)
    {
        ParkTrailer("Log");
        var log = Put($"Log{kind}", "Mount_Load");
        var start = log.position;
        Step(7);
        Debug.Log($"DATA log {kind} moved {log.position - start}");
        Assert.Less(Mathf.Abs(log.position.y - start.y), 0.4f, "metres up or down");
        Assert.Less(Mathf.Abs(log.position.x - start.x), 1.25f, "metres to the side");
    }
}
#endif
