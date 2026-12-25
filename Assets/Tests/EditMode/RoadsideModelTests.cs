using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class RoadsideModelTests
{
    const string Folder = "Assets/Models/Roadside/";

    static readonly string[] Soft = { "Prop_ReflectorPost", "Prop_ReflectorPost_Leaning", "Prop_UtilityWires" }; // a truck drives through these

    // Where the next piece starts. A guardrail runs to the left of its own front, and the wires go ahead
    static readonly Dictionary<string, Vector3> Ends = new()
    {
        ["Prop_Guardrail_EndLeft"] = new(-2, 0, 0), ["Prop_Guardrail_Straight"] = new(-4, 0, 0), ["Prop_Guardrail_Bent"] = new(-4, 0, 0), ["Prop_UtilityWires"] = new(0, 0, 30),
    };

    static IEnumerable<string> Models() => Directory.GetFiles(Folder, "*.fbx").Select(Path.GetFileNameWithoutExtension);

    [Test]
    public void All18PropsAreHere() => Assert.AreEqual(18, Models().Count());

    [TestCaseSource(nameof(Models))]
    public void PropIsSetUp(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}{name}.fbx");
        foreach (var part in model.GetComponentsInChildren<Transform>())
        {
            Assert.Less(Quaternion.Angle(Quaternion.identity, part.localRotation), 0.01f, $"{part.name} is turned");
            Assert.Less((part.localScale - Vector3.one).magnitude, 0.001f, $"{part.name} is scaled");
        }

        var versions = model.GetComponent<LODGroup>().GetLODs().Select(v => v.renderers.Single()).ToArray();
        Assert.AreEqual(2, versions.Length, "distance versions");
        CollectionAssert.AreEqual(new[] { $"SM_{name}_LOD0", $"SM_{name}_LOD1" }, versions.Select(v => v.name));
        foreach (var material in versions.SelectMany(v => v.sharedMaterials))
            StringAssert.EndsWith($"/{material.name}.mat", AssetDatabase.GetAssetPath(material), "a material that Unity made itself");
        var box = versions[0].bounds;
        Assert.IsTrue(name == "Prop_UtilityWires" || box.min.y < -0.3f, "its post does not go into the ground");

        var hitBoxes = model.GetComponentsInChildren<MeshCollider>();
        Assert.AreEqual(Soft.Contains(name), hitBoxes.Length == 0, $"{hitBoxes.Length} hit boxes");
        foreach (var hitBox in hitBoxes)
        {
            Assert.IsTrue(hitBox.convex, $"{hitBox.name} is not convex");
            Assert.IsFalse(hitBox.TryGetComponent<Renderer>(out _), $"{hitBox.name} is visible");
        }

        var end = model.transform.Find("End");
        Assert.AreEqual(Ends.ContainsKey(name), (bool)end, "the marker End");
        if (end) Assert.Less(Vector3.Distance(Ends[name], end.localPosition), 0.001f, "the marker End is in the wrong place");
        if (name.StartsWith("Prop_Sign")) Assert.Greater(box.max.z, -box.min.z, "the front is not ahead");
    }
}
