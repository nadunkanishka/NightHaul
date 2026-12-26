#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

/// Drives a truck on flat ground, one physics step at a time and much faster than real time.
public abstract class DrivingTest
{
    // High up, clear of a scene that an earlier test left open
    protected static readonly Vector3 Site = new(0, 500, 0);

    protected readonly List<GameObject> Things = new();
    protected Truck Truck;
    protected float LeastUpright;
    protected float Kmh => Truck.Speed * 3.6f;

    [SetUp]
    public void StepPhysicsByHand() => Physics.simulationMode = SimulationMode.Script;

    [TearDown]
    public void CleanUp()
    {
        Physics.simulationMode = SimulationMode.FixedUpdate;
        foreach (var thing in Things) Object.DestroyImmediate(thing);
        Things.Clear();
    }

    protected void Place(string name, string folder = "Trucks")
    {
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.transform.localScale = new Vector3(4000, 1, 4000);
        ground.transform.position = Site + Vector3.down * 0.5f;
        Things.Add(ground);
        var made = Add($"{folder}/{name}", Site, 0);
        made.GetComponent<TruckControls>().enabled = false;
        Truck = made.GetComponent<Truck>();
        Run(2); // settle on the wheels
    }

    /// Gives the flat ground the grip of a road tile, such as "Dirt".
    protected void Surface(string tile)
    {
        var road = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Models/Roads/Road_{tile}_Straight.fbx").GetComponentInChildren<Ground>();
        var ground = Things[0].AddComponent<Ground>();
        (ground.GripAtStart, ground.GripAtEnd, ground.MudAtStart, ground.MudAtEnd) = (road.GripAtStart, road.GripAtEnd, road.MudAtStart, road.MudAtEnd);
    }

    protected GameObject Add(string prefab, Vector3 place, float heading)
    {
        var made = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/{prefab}.prefab"), place, Quaternion.Euler(0, heading, 0));
        Things.Add(made);
        return made;
    }

    /// Drives for some seconds, or until the condition is met. Returns the seconds it took.
    protected float Run(float seconds, float throttle = 0, float steer = 0, bool handbrake = false, Func<bool> until = null)
    {
        (Truck.Throttle, Truck.Steer, Truck.Handbrake) = (throttle, steer, handbrake);
        LeastUpright = 1;
        var trailers = Things.Select(t => t.GetComponent<Trailer>()).Where(t => t).ToArray();
        for (var time = 0f; time < seconds; time += Time.fixedDeltaTime)
        {
            if (until != null && until()) return time;
            Truck.Drive();
            foreach (var trailer in trailers) trailer.Step();
            Physics.Simulate(Time.fixedDeltaTime);
            LeastUpright = Mathf.Min(LeastUpright, Truck.transform.up.y);
            foreach (var trailer in trailers) LeastUpright = Mathf.Min(LeastUpright, trailer.transform.up.y);
        }
        return seconds;
    }
}
#endif
