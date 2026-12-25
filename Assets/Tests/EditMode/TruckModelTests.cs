using System.IO;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class TruckModelTests
{
    const string Folder = "Assets/Models/Trucks/";
    static readonly string[] Trucks = { "Truck_Dump_2Seat", "Truck_Dump_4Seat", "Truck_Semi_2Seat", "Truck_Semi_4Seat" };

    [TestCaseSource(nameof(Trucks))]
    public void ModelIsSetUp(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}{name}.fbx");
        foreach (var part in model.GetComponentsInChildren<Transform>())
        {
            Assert.Less((part.localScale - Vector3.one).magnitude, 0.001f, $"{part.name} is scaled");
            var mesh = part.TryGetComponent(out MeshFilter look) ? look.sharedMesh : part.TryGetComponent(out MeshCollider box) ? box.sharedMesh : null;
            if (!mesh) continue;
            var (min, max) = (part.TransformPoint(mesh.bounds.min), part.TransformPoint(mesh.bounds.max));
            var size = new Bounds { center = new Vector3(0, 1.8f, -2.5f), extents = new Vector3(1.45f, 1.9f, 3.6f) };
            Assert.IsTrue(size.Contains(min) && size.Contains(max), $"{part.name} is outside the truck, from {min} to {max}");
        }

        foreach (var skin in model.GetComponentsInChildren<Renderer>())
            foreach (var material in skin.sharedMaterials)
                Assert.AreEqual(Folder.TrimEnd('/'), Path.GetDirectoryName(AssetDatabase.GetAssetPath(material)).Replace('\\', '/'), $"{skin.name} has a material of its own");

        var hitBoxes = model.GetComponentsInChildren<MeshCollider>();
        Assert.Greater(hitBoxes.Length, 20, "hit boxes");
        foreach (var hitBox in hitBoxes)
        {
            Assert.IsTrue(hitBox.convex, $"{hitBox.name} is not convex");
            Assert.LessOrEqual(hitBox.sharedMesh.GetIndexCount(0) / 3, 255, $"{hitBox.name} has too many triangles");
            Assert.IsFalse(hitBox.TryGetComponent<Renderer>(out _), $"{hitBox.name} is visible");
        }

        var wheels = model.GetComponentsInChildren<WheelCollider>().ToDictionary(w => w.name);
        CollectionAssert.AreEquivalent(new[] { "Wheel_FL", "Wheel_FR", "Wheel_R1L", "Wheel_R1R", "Wheel_R2L", "Wheel_R2R" }, wheels.Keys);
        foreach (var wheel in wheels.Values)
        {
            Assert.AreEqual(0.51f, wheel.radius, 0.01f, $"{wheel.name} radius");
            Assert.AreEqual(wheel.name.EndsWith("R"), wheel.transform.position.x > 0, $"{wheel.name} is on the wrong side");
        }
        Assert.Less(wheels["Wheel_R2L"].transform.position.z, wheels["Wheel_FL"].transform.position.z - 3, "it does not face forward");

        Assert.AreEqual(name.Contains("Semi"), model.GetComponentsInChildren<Transform>().Any(p => p.name == "Semi_Hitch"), "hitch point");
        Assert.AreEqual(name.Contains("4Seat") ? 4 : 2, model.GetComponentsInChildren<Transform>().Count(p => p.name.Contains("_Seat_")), "seats");
    }

    [TestCaseSource(nameof(Trucks))]
    public void PrefabIsReadyToDrive(string name)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Trucks/{name}.prefab");
        Assert.IsTrue(prefab.TryGetComponent<Truck>(out _) && prefab.TryGetComponent<TruckControls>(out _), "driving scripts");
        Assert.That(prefab.GetComponent<Rigidbody>().mass, Is.InRange(7000, 10000), "kg");
    }
}
