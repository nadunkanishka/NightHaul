using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class CargoModelTests
{
    /// Every load has the parts the game needs and stands on its base, facing forward.
    [TestCase("Cargo_Duck")]
    [TestCase("Cargo_Duck_Dented")]
    [TestCase("Cargo_Milk")]
    [TestCase("Cargo_MilkBottle")]
    [TestCase("Cargo_Gnome")]
    [TestCase("Cargo_JackBox")]
    [TestCase("Cargo_JackBox_Open")]
    [TestCase("Cargo_Tractor")]
    public void LoadHasPartsAndStandsOnItsBase(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{name}.fbx");
        Assert.IsNotNull(model, "run Tools/Blender/build_cargo.py");
        Assert.IsNotNull(model.transform.Find("Straps"), "no straps");
        Assert.IsTrue(model.transform.Cast<Transform>().Any(t => t.name.StartsWith("Collider")), "no collider");

        // every visible part but the straps, which reach down over the trailer's side
        var parts = model.GetComponentsInChildren<Renderer>().Where(r => r.name != "Straps" && !r.name.StartsWith("Collider"));
        var bounds = parts.First().bounds;
        foreach (var part in parts) bounds.Encapsulate(part.bounds);
        Assert.AreEqual(0f, bounds.min.y, 0.01f, "does not stand on its base");
        Assert.That(bounds.size.y, Is.InRange(2.1f, name == "Cargo_JackBox_Open" ? 4.6f : 3.4f), "wrong height");
        if (name.StartsWith("Cargo_Duck")) Assert.Greater(bounds.max.z, -bounds.min.z, "the bill should point forward");
    }

    /// Livestock stands loose in a pen: no straps, but parts that can move when it panics.
    [TestCase("Cargo_Cow")]
    [TestCase("Cargo_Bull")]
    public void AnimalHasMovingPartsAndStandsOnItsHooves(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{name}.fbx");
        Assert.IsNotNull(model, "run Tools/Blender/build_cargo.py");
        foreach (var part in new[] { "Body", "Head", "Tail", "Leg_FL", "Leg_FR", "Leg_RL", "Leg_RR", "Collider_Body", "Collider_Head" })
            Assert.IsNotNull(model.transform.Find(part), $"no {part}");

        Assert.AreEqual(0f, model.transform.Find("Leg_FL").GetComponent<Renderer>().bounds.min.y, 0.01f, "does not stand on its hooves");
        Assert.Greater(model.transform.Find("Head").localPosition.z, 0f, "the head should point forward");
    }

    [Test]
    public void LowboyHasCargoMountOnItsLowDeck()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Trailer_Lowboy.prefab");
        var mount = prefab.transform.Find("CargoMount");
        Assert.IsNotNull(mount, "run Tools/Blender/build_truck.py");
        Assert.AreEqual(0.85f, mount.localPosition.y, 0.01f);
    }
}
