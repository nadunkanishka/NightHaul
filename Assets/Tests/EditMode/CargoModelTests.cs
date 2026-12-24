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
    public void LoadHasPartsAndStandsOnItsBase(string name)
    {
        var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{name}.fbx");
        Assert.IsNotNull(model, "run Tools/Blender/build_cargo.py");
        Assert.IsNotNull(model.transform.Find("Straps"), "no straps");
        Assert.IsTrue(model.transform.Cast<Transform>().Any(t => t.name.StartsWith("Collider")), "no collider");

        var bounds = model.transform.Find("Body").GetComponent<Renderer>().bounds;
        Assert.AreEqual(0f, bounds.min.y, 0.01f, "does not stand on its base");
        Assert.That(bounds.size.y, Is.InRange(2.5f, 3.4f), "wrong height");
        if (name.StartsWith("Cargo_Duck")) Assert.Greater(bounds.max.z, -bounds.min.z, "the bill should point forward");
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
