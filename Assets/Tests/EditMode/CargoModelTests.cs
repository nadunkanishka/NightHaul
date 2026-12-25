using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class CargoModelTests
{
    [Test]
    public void TractorIsSetUp()
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Models/Cargo/Cargo_Tractor.fbx");
        var size = new Bounds { center = new Vector3(0, 1.1f, -0.07f), extents = new Vector3(1.15f, 1.15f, 1.7f) };
        var wheels = VehicleModels.Check(model, size, 20, "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR");
        Assert.AreEqual(1.08f, wheels["Wheel_FL"].transform.position.z, 0.01f, "the front axle");
        Assert.AreEqual(-0.82f, wheels["Wheel_RL"].transform.position.z, 0.01f, "the rear axle");
        Assert.AreEqual(1, model.GetComponentsInChildren<Transform>().Count(p => p.name.EndsWith("_Seat_FL")), "seat");

        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Cargo/Cargo_Tractor.prefab");
        Assert.IsTrue(prefab.TryGetComponent<Truck>(out _) && prefab.TryGetComponent<TruckControls>(out _), "driving scripts");
        Assert.That(prefab.GetComponent<Rigidbody>().mass, Is.InRange(2000, 3500), "kg");
    }
}
