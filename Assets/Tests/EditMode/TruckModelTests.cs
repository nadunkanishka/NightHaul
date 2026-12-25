using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class TruckModelTests
{
    const string Folder = "Assets/Models/Trucks/";
    static readonly string[] Trucks = { "Truck_Dump_2Seat", "Truck_Dump_4Seat", "Truck_Semi_2Seat", "Truck_Semi_4Seat" };
    static readonly string[] WithMirrors = Trucks.Append("Tractor").ToArray();

    [TestCaseSource(nameof(Trucks))]
    public void ModelIsSetUp(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}{name}.fbx");
        var size = new Bounds { center = new Vector3(0, 1.8f, -2.5f), extents = new Vector3(1.45f, 1.9f, 3.6f) };
        var wheels = VehicleModels.Check(model, size, 20, "Wheel_FL", "Wheel_FR", "Wheel_R1L", "Wheel_R1R", "Wheel_R2L", "Wheel_R2R");
        Assert.Less(wheels["Wheel_R2L"].transform.position.z, wheels["Wheel_FL"].transform.position.z - 3, "it does not face forward");

        Assert.AreEqual(name.Contains("Semi"), model.GetComponentsInChildren<Transform>().Any(p => p.name == "Semi_Hitch"), "hitch point");
        Assert.AreEqual(name.Contains("4Seat") ? 4 : 2, model.GetComponentsInChildren<Transform>().Count(p => p.name.Contains("_Seat_")), "seats");
    }

    [Test]
    public void TractorIsSetUp()
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}Tractor.fbx");
        var size = new Bounds { center = new Vector3(0, 1.1f, -1.15f), extents = new Vector3(1.15f, 1.15f, 1.7f) };
        var wheels = VehicleModels.Check(model, size, 20, "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR");
        Assert.AreEqual(-1.9f, wheels["Wheel_RL"].transform.position.z, 0.01f, "the rear axle, behind the front one");
        Assert.AreEqual(1, model.GetComponentsInChildren<Transform>().Count(p => p.name.EndsWith("_Seat_FL")), "seat");
        Assert.That(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Trucks/Tractor.prefab").GetComponent<Rigidbody>().mass, Is.InRange(2000, 3500), "kg");
    }

    /// The picture on the glass is turned around left to right: its right edge is on the left of the truck.
    [Test, Combinatorial]
    public void MirrorTurnsThePictureAround([ValueSource(nameof(WithMirrors))] string name, [Values("L", "R")] string side)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}{name}.fbx");
        var look = model.GetComponentsInChildren<MeshFilter>().Single(p => p.name.EndsWith("_Mirror_" + side));
        var part = System.Array.FindIndex(look.GetComponent<Renderer>().sharedMaterials, m => m.name == "M_Truck_Mirror");
        var mesh = look.sharedMesh;
        var corners = mesh.GetIndices(part).Select(i => (place: look.transform.TransformPoint(mesh.vertices[i]), uv: mesh.uv[i])).ToArray();
        Assert.AreEqual(1, corners.OrderBy(c => c.place.x).First().uv.x, 0.01f, "left edge");
        Assert.AreEqual(0, corners.OrderBy(c => c.place.x).Last().uv.x, 0.01f, "right edge");
        Assert.AreEqual(0, corners.OrderBy(c => c.place.y).First().uv.y, 0.01f, "bottom");
        Assert.AreEqual(1, corners.OrderBy(c => c.place.y).Last().uv.y, 0.01f, "top");
    }

    [TestCaseSource(nameof(Trucks))]
    public void PrefabIsReadyToDrive(string name)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Trucks/{name}.prefab");
        Assert.IsTrue(prefab.TryGetComponent<Truck>(out _) && prefab.TryGetComponent<TruckControls>(out _), "driving scripts");
        Assert.That(prefab.GetComponent<Rigidbody>().mass, Is.InRange(7000, 10000), "kg");
    }
}
