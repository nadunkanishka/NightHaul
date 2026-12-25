#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

/// The nature models and the roadside props.
public class NatureDriveTests
{
    static IEnumerable<string> Files() => new[] { "Nature", "Roadside" }.SelectMany(f => Directory.GetFiles($"Assets/Models/{f}/", "*.fbx"));
    static IEnumerable<string> Models() => Files().Select(Path.GetFileNameWithoutExtension);

    // High up, clear of a scene that an earlier test left open
    static readonly Vector3 Site = new(0, 500, 0);

    [SetUp]
    public void StepPhysicsByHand() => Physics.simulationMode = SimulationMode.Script;

    [TearDown]
    public void PhysicsBackToNormal() => Physics.simulationMode = SimulationMode.FixedUpdate;

    /// Drives a dump truck at 36 km/h into the model for 4 seconds.
    [TestCaseSource(nameof(Models))]
    public void DriveInto(string name)
    {
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.transform.localScale = new Vector3(200, 1, 200);
        ground.transform.position = Site + Vector3.down * 0.5f;
        var model = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Files().Single(f => Path.GetFileNameWithoutExtension(f) == name)));
        model.transform.SetPositionAndRotation(Site + Vector3.forward * 14, Quaternion.Euler(0, 180, 0)); // props face the truck
        var truck = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Trucks/Truck_Dump_2Seat.prefab"), Site, Quaternion.identity).GetComponent<Truck>();
        truck.GetComponent<TruckControls>().enabled = false;
        var hits = truck.gameObject.AddComponent<CrashTester>().Hits;
        try
        {
            (truck.Throttle, truck.Handbrake) = (1, false);
            for (var step = 0; step < 200; step++)
            {
                if (step == 25) truck.Body.linearVelocity = Vector3.forward * 10; // after it has settled on its wheels
                truck.Drive();
                Physics.Simulate(0.02f);
            }
            hits.Remove(ground.name);
            if (model.GetComponentInChildren<Collider>())
            {
                Assert.IsNotEmpty(hits, "the truck never touched it");
                Assert.Less(truck.transform.position.z, model.transform.position.z, "the truck went through it");
            }
            else
            {
                Assert.IsEmpty(hits, "a soft model stopped the truck");
                Assert.Greater(truck.Body.linearVelocity.z, 10, "a soft model slowed the truck");
            }
        }
        finally
        {
            foreach (var thing in new[] { ground, model, truck.gameObject }) Object.DestroyImmediate(thing);
        }
    }
}
#endif
