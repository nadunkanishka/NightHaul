using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class NatureModelTests
{
    const string Folder = "Assets/Models/Nature/";
    static readonly string[] NoWind = { "Rock", "TreeStump", "WoodLog" };
    static readonly string[] DriveThrough = { "Bush", "CactusFlower_1", "Corn", "Flowers", "Grass", "Lilypad", "Plant", "Wheat" };

    static IEnumerable<string> Models() => Directory.GetFiles(Folder, "*.fbx").Select(Path.GetFileNameWithoutExtension);
    static bool IsOne(string model, string[] kinds) => kinds.Any(model.StartsWith);

    [Test]
    public void All150ModelsAreHere() => Assert.AreEqual(150, Models().Count());

    [TestCaseSource(nameof(Models))]
    public void ModelIsSetUp(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}{name}.fbx");
        foreach (var part in model.GetComponentsInChildren<Transform>())
        {
            Assert.Less(Quaternion.Angle(Quaternion.identity, part.localRotation), 0.01f, $"{part.name} is turned");
            Assert.Less((part.localScale - Vector3.one).magnitude, 0.001f, $"{part.name} is scaled");
            Assert.Less(part.localPosition.magnitude, 0.001f, $"{part.name} is moved");
        }

        var versions = model.GetComponent<LODGroup>().GetLODs();
        Assert.GreaterOrEqual(versions.Length, 3, "distance versions");
        var meshes = versions.Select(v => v.renderers.Single().GetComponent<MeshFilter>().sharedMesh).ToArray();
        for (var i = 0; i < meshes.Length; i++)
        {
            StringAssert.EndsWith($"_LOD{i}", meshes[i].name);
            Assert.AreEqual(Folder + "M_Nature.mat", AssetDatabase.GetAssetPath(versions[i].renderers[0].sharedMaterial), "material");
            if (i > 0) Assert.Less(meshes[i].GetIndexCount(0), meshes[i - 1].GetIndexCount(0), $"LOD{i} is not lighter");
        }
        Assert.That(meshes[0].bounds.min.y, Is.InRange(-0.35f, 0.15f), "lowest point");

        var colours = meshes[0].colors;
        if (IsOne(name, NoWind)) Assert.IsEmpty(colours, "wind on something solid");
        else
        {
            Assert.AreEqual(1f, colours.Max(c => c.r), 0.02f, "the top bends most");
            Assert.AreEqual(0f, colours.Min(c => c.r), 0.02f, "the base stays still");
        }

        var hitBoxes = model.GetComponentsInChildren<MeshCollider>();
        Assert.AreEqual(IsOne(name, DriveThrough), hitBoxes.Length == 0, $"{hitBoxes.Length} hit boxes");
        foreach (var box in hitBoxes)
        {
            Assert.IsTrue(box.convex, $"{box.name} is not convex");
            Assert.LessOrEqual(box.sharedMesh.GetIndexCount(0) / 3, 255, $"{box.name} has too many triangles");
            Assert.IsFalse(box.TryGetComponent<Renderer>(out _), $"{box.name} is visible");
        }
    }
}
