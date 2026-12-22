using System.Linq;
using NightHaul.Truck;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class TrailerPrefabTests
{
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
