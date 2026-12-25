using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class CargoModelTests
{
    static GameObject Load(string path) => AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/{path}");

    [Test]
    public void TractorIsSetUp()
    {
        var model = Load("Models/Cargo/Cargo_Tractor.fbx");
        var size = new Bounds { center = new Vector3(0, 1.1f, -0.07f), extents = new Vector3(1.15f, 1.15f, 1.7f) };
        var wheels = VehicleModels.Check(model, size, 20, "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR");
        Assert.AreEqual(1.08f, wheels["Wheel_FL"].transform.position.z, 0.01f, "the front axle");
        Assert.AreEqual(-0.82f, wheels["Wheel_RL"].transform.position.z, 0.01f, "the rear axle");
        Assert.AreEqual(1, model.GetComponentsInChildren<Transform>().Count(p => p.name.EndsWith("_Seat_FL")), "seat");

        var prefab = Load("Prefabs/Cargo/Cargo_Tractor.prefab");
        Assert.IsTrue(prefab.TryGetComponent<Truck>(out _) && prefab.TryGetComponent<TruckControls>(out _), "driving scripts");
        Assert.That(prefab.GetComponent<Rigidbody>().mass, Is.InRange(2000, 3500), "kg");
    }

    /// Width, height and length in metres.
    [TestCase("Duck", 2.47f, 3.18f, 3.57f)]
    [TestCase("EggWhite", 1.05f, 1.05f, 1.45f)]
    [TestCase("EggBrown", 1.05f, 1.05f, 1.45f)]
    [TestCase("MilkCarton", 1.74f, 3.40f, 1.73f)]
    [TestCase("MilkBottle", 1.21f, 2.47f, 1.21f)]
    [TestCase("LogPine", 0.66f, 0.61f, 8)]
    [TestCase("LogBirch", 0.66f, 0.61f, 8)]
    [TestCase("LogOak", 0.66f, 0.61f, 8)]
    [TestCase("LogDead", 0.66f, 0.61f, 8)]
    [TestCase("LogMossy", 0.66f, 0.61f, 8)]
    [TestCase("LogPeeled", 0.66f, 0.61f, 8)]
    public void LoadIsSetUp(string name, float width, float height, float length)
    {
        var model = Load($"Models/Cargo/Cargo_{name}.fbx");
        var most = new Bounds(Vector3.up * height / 2, new Vector3(width, height, length) + Vector3.one * 0.4f);
        VehicleModels.Check(model, most, 0);

        var look = model.GetComponentInChildren<Renderer>();
        var mesh = look is SkinnedMeshRenderer skin ? skin.sharedMesh : look.GetComponent<MeshFilter>().sharedMesh;
        Assert.AreEqual(0, look.transform.TransformPoint(mesh.bounds.min).y, 0.02f, "the bottom of the load");
        if (name.StartsWith("Log")) // no two kinds of log have the same size
        {
            Assert.That(mesh.bounds.size.x, Is.InRange(0.35f, width + 0.01f), "width");
            Assert.AreEqual(length, mesh.bounds.size.z, 0.25f, "length");
        }
        else Assert.Less((mesh.bounds.size - new Vector3(width, height, length)).magnitude, 0.02f, $"size {mesh.bounds.size}");

        Assert.That(Load($"Prefabs/Cargo/Cargo_{name}.prefab").GetComponent<Rigidbody>().mass, Is.InRange(100, 10000), "kg");
    }

    [Test]
    public void CrackedEggHasThreeLooseParts([Values("EggWhiteCracked", "EggBrownCracked")] string name)
    {
        var model = Load($"Models/Cargo/Cargo_{name}.fbx");
        VehicleModels.Check(model, new Bounds(Vector3.up * 0.5f, new Vector3(3, 1.5f, 6)), 2);
        foreach (var part in new[] { "ShellThick", "ShellThin", "Yolk" })
            Assert.AreEqual(1, model.transform.Find($"SM_Cargo_{name}_{part}").GetComponentsInChildren<MeshCollider>().Length, $"hit boxes of {part}");
    }

    [Test]
    public void DuckCanBeDented()
    {
        var duck = Object.Instantiate(Load("Prefabs/Cargo/Cargo_Duck.prefab"));
        var skin = duck.GetComponentInChildren<SkinnedMeshRenderer>();
        var dented = new Mesh();
        skin.SetBlendShapeWeight(skin.sharedMesh.GetBlendShapeIndex("Dented"), 100);
        skin.BakeMesh(dented);
        var deepest = skin.sharedMesh.vertices.Zip(dented.vertices, Vector3.Distance).Max();
        Object.DestroyImmediate(duck);
        Object.DestroyImmediate(dented);
        Assert.That(deepest, Is.InRange(0.1f, 0.45f), "metres of the deepest dent");
    }
}
