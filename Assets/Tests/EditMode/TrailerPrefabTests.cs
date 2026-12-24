using System.Linq;
using NightHaul.Truck;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class TrailerPrefabTests
{
    /// The pen trailer hitches like the others, and an animal fits in each of its three stalls.
    [Test]
    public void PenTrailerHasHitchGatesAndStallsThatFitTheAnimals()
    {
        var pen = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Models/Trailer_Pen.fbx");
        Assert.IsNotNull(pen, "run Tools/Blender/build_truck.py");
        foreach (var part in new[] { "Kingpin", "LandingLegs", "Wheel_L1", "Wheel_R1", "Gate_L", "Gate_R", "Collider_Gate_L", "Collider_Gate_R" })
            Assert.IsNotNull(pen.transform.Find(part), $"no {part}");

        // front wall, the two dividers and the rear gates close off the three stalls
        float Z(string part) => pen.transform.Find(part).GetComponent<Renderer>().bounds.center.z;
        var walls = new[] { Z("Collider_Front"), Z("Divider_1"), Z("Divider_2"), Z("Gate_L") };
        foreach (var animal in new[] { "Cargo_Cow", "Cargo_Bull" })
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{animal}.fbx");
            var parts = model.GetComponentsInChildren<Renderer>().Where(r => !r.name.StartsWith("Collider")).ToList();
            for (int i = 0; i < 3; i++)
            {
                float mount = pen.transform.Find($"CargoMount_{i + 1}").localPosition.z;
                Assert.Less(mount + parts.Max(r => r.bounds.max.z), walls[i] - 0.05f, $"{animal} nose hits the wall of stall {i + 1}");
                Assert.Greater(mount + parts.Min(r => r.bounds.min.z), walls[i + 1] + 0.05f, $"{animal} tail hits the wall of stall {i + 1}");
            }
        }
    }

    /// The drivable pen trailer has an animal in each stall, with colliders on the Trailer layer.
    [Test]
    public void PenTrailerPrefabCarriesThreeAnimals()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Trailer_Pen.prefab");
        Assert.IsNotNull(prefab, "run Night Haul > Build Drive Test");
        Assert.AreEqual(2, prefab.GetComponent<Trailer>().wheels.Length, "single axle");
        for (int i = 1; i <= 3; i++)
        {
            var animal = prefab.transform.Find($"Animal_{i}");
            Assert.IsNotNull(animal, $"stall {i} is empty");
            Assert.AreEqual(prefab.transform.Find($"CargoMount_{i}").localPosition, animal.localPosition);
            var colliders = animal.GetComponentsInChildren<MeshCollider>();
            Assert.AreEqual(2, colliders.Length, "body and head");
            Assert.IsTrue(colliders.All(c => c.convex && c.gameObject.layer == LayerMask.NameToLayer("Trailer")));
        }
    }

    /// The egg trailer hitches like the others and every egg carries its own collider.
    [Test]
    public void EggTrailerHasHitchWheelsAndEggColliders()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Trailer_Eggs.prefab");
        Assert.IsNotNull(prefab, "run Night Haul > Build Drive Test");
        Assert.IsNotNull(prefab.transform.Find("Kingpin"), "no hitch point");
        Assert.AreEqual(2, prefab.GetComponent<Trailer>().wheels.Length, "single axle");

        var eggs = prefab.transform.Cast<Transform>().Where(t => t.name.StartsWith("Egg_")).ToList();
        Assert.AreEqual(21, eggs.Count);
        foreach (var p in eggs)
        {
            var col = p.Find("Collider_" + p.name);
            Assert.IsNotNull(col, $"{p.name} has no collider under it");
            Assert.IsTrue(col.GetComponent<MeshCollider>().convex);
        }
    }
}
