using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class TrailerModelTests
{
    static readonly string[] Trailers = { "Box", "Egg", "Flatbed", "HighSide", "Livestock", "Log", "Lowboy", "Tank" };

    static GameObject Load(string name) => AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Models/Trailers/Trailer_{name}.fbx");
    static Transform Part(GameObject model, string end) => model.GetComponentsInChildren<Transform>().Single(p => p.name.EndsWith(end) && !p.name.StartsWith("COL_"));

    [TestCaseSource(nameof(Trailers))]
    public void ModelIsSetUp(string name)
    {
        var model = Load(name);
        var size = new Bounds { center = new Vector3(0, 1.9f, -4.2f), extents = new Vector3(1.35f, 1.95f, 5.4f) };
        var wheels = VehicleModels.Check(model, size, 15, "Wheel_1L", "Wheel_1R", "Wheel_2L", "Wheel_2R");
        Assert.Less(wheels["Wheel_2L"].transform.position.z, wheels["Wheel_1L"].transform.position.z, "it does not face forward");

        // As high as the hitch of a semi
        var hitch = Part(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Models/Trucks/Truck_Semi_2Seat.fbx"), "Semi_Hitch");
        Assert.AreEqual(hitch.position.y, Part(model, "Trailer_Hitch").position.y, 0.001f, "height of the pin");

        // Parked, both feet are on the ground, 0.38 lower than when it drives
        var feet = Part(model, "_Legs").GetComponents<BoxCollider>();
        Assert.AreEqual(2, feet.Length, "feet");
        foreach (var foot in feet) Assert.AreEqual(0.38f, foot.transform.TransformPoint(foot.center - foot.size / 2).y, 0.005f, "height of a foot");
    }

    [TestCaseSource(nameof(Trailers))]
    public void PrefabIsReadyToPull(string name)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Trailers/Trailer_{name}.prefab");
        Assert.IsTrue(prefab.TryGetComponent<Trailer>(out _), "trailer script");
        Assert.That(prefab.GetComponent<Rigidbody>().mass, Is.InRange(3000, 6000), "kg");
    }

    /// The hinges are in the right place: an open ramp ends on the ground.
    [TestCase("Lowboy", "Ramp_L")]
    [TestCase("Lowboy", "Ramp_R")]
    [TestCase("Livestock", "Gate_1")]
    [TestCase("Livestock", "Gate_2")]
    [TestCase("Livestock", "Gate_3")]
    public void RampReachesTheGround(string trailer, string part)
    {
        var made = Object.Instantiate(Load(trailer));
        var ramp = Part(made, part);
        if (trailer == "Lowboy") ramp.localRotation = Quaternion.Euler(-112, 0, 0);
        else
        {
            ramp.localRotation = Quaternion.Euler(0, 0, -117);
            ramp = Part(made, part.Replace("Gate", "GateRamp"));
            ramp.localRotation = Quaternion.Euler(0, 0, 180);
        }
        var lowest = ramp.GetComponent<MeshFilter>().sharedMesh.vertices.Min(v => ramp.TransformPoint(v).y);
        Object.DestroyImmediate(made);
        Assert.AreEqual(0, lowest, 0.05f, "height of the end of the ramp");
    }

    [TestCase("Door_L", 1)]
    [TestCase("Door_R", -1)]
    public void BoxDoorOpensBackwards(string part, int way)
    {
        var made = Object.Instantiate(Load("Box"));
        var door = Part(made, part);
        door.localRotation = Quaternion.Euler(0, 90 * way, 0);
        var middle = door.TransformPoint(door.GetComponent<MeshFilter>().sharedMesh.bounds.center);
        var hinge = door.position;
        Object.DestroyImmediate(made);
        Assert.Less(middle.z, hinge.z - 0.4f, "the open door is not behind its hinge");
    }
}
