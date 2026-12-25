using System.Collections.Generic;
using System.IO;
using System.Linq;
using NightHaul;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class RoadModelTests
{
    const string Folder = "Assets/Models/Roads/";

    static readonly Dictionary<string, (float grip, float mud)> Feel = new() { ["Asphalt"] = (1.4f, 0), ["Gravel"] = (1, 0), ["Dirt"] = (0.6f, 0), ["Mud"] = (1, 1) };

    static IEnumerable<string> Models() => Directory.GetFiles(Folder, "*.fbx").Select(Path.GetFileNameWithoutExtension);

    [Test]
    public void All26TilesAreHere() => Assert.AreEqual(26, Models().Count());

    [TestCaseSource(nameof(Models))]
    public void TileIsSetUp(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}{name}.fbx");
        foreach (var part in model.GetComponentsInChildren<Transform>().Where(p => p.name != "End"))
        {
            Assert.Less(Quaternion.Angle(Quaternion.identity, part.localRotation), 0.01f, $"{part.name} is turned");
            Assert.Less((part.localScale - Vector3.one).magnitude, 0.001f, $"{part.name} is scaled");
            Assert.Less(part.localPosition.magnitude, 0.001f, $"{part.name} is moved");
        }

        var end = model.transform.Find("End");
        var turn = name.EndsWith("Bend15") ? 15 : name.EndsWith("Bend30") ? 30 : 0;
        Assert.AreEqual(turn, end.localEulerAngles.y, 0.01f, "degrees to the right");
        Assert.Less(Vector3.Angle(Vector3.up, end.up), 0.01f, "the end leans");
        Assert.AreEqual(name.EndsWith("_Hill") ? 2 : name.Contains("_Hill") ? 1 : 0, end.localPosition.y, 0.001f, "metres up");
        Assert.That(end.localPosition.z, Is.InRange(19, 21), "metres ahead");

        var versions = model.GetComponent<LODGroup>().GetLODs();
        Assert.AreEqual(2, versions.Length, "distance versions");
        foreach (var version in versions)
            Assert.AreEqual($"{Folder}M_Road_{name.Split('_')[1]}.mat", AssetDatabase.GetAssetPath(version.renderers.Single().sharedMaterial), "material");

        var ground = model.GetComponentsInChildren<MeshCollider>().Single();
        Assert.IsFalse(ground.convex, "a convex shape fills the ruts");
        Assert.IsFalse(ground.TryGetComponent<Renderer>(out _), "the ground to drive on is visible");
        var feel = ground.GetComponent<Ground>();
        var surfaces = name.Split('_')[1].Split("To");
        Assert.AreEqual(Feel[surfaces[0]], (feel.GripAtStart, feel.MudAtStart), "grip and mud at the start");
        Assert.AreEqual(Feel[surfaces[^1]], (feel.GripAtEnd, feel.MudAtEnd), "grip and mud at the end");
    }
}
