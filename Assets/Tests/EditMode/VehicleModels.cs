using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

/// Checks that trucks and trailers share.
static class VehicleModels
{
    /// Every part is in its place and has its own materials and light versions for far away, and the hit boxes and wheels are right.
    public static Dictionary<string, WheelCollider> Check(GameObject model, Bounds size, int leastHitBoxes, params string[] wheelNames)
    {
        foreach (var part in model.GetComponentsInChildren<Transform>())
        {
            Assert.Less((part.localScale - Vector3.one).magnitude, 0.001f, $"{part.name} is scaled");
            var mesh = part.TryGetComponent(out MeshFilter look) ? look.sharedMesh : part.TryGetComponent(out MeshCollider box) ? box.sharedMesh : null;
            if (!mesh) continue;
            var (min, max) = (part.TransformPoint(mesh.bounds.min), part.TransformPoint(mesh.bounds.max));
            Assert.IsTrue(size.Contains(min) && size.Contains(max), $"{part.name} is outside the model, from {min} to {max}");
        }

        foreach (var look in model.GetComponentsInChildren<Renderer>())
        {
            var mesh = look is SkinnedMeshRenderer bends ? bends.sharedMesh : look.GetComponent<MeshFilter>().sharedMesh;
            var (near, far) = (Triangles(mesh, 0), Triangles(mesh, mesh.lodCount - 1));
            if (look.name.Contains("_Lights_")) Assert.AreEqual(0, look.forceMeshLod, $"{look.name} loses lamps far away");
            Assert.LessOrEqual(far, Mathf.Max(200, near * 0.15f), $"{look.name} has no light version for far away. It has {near} triangles");
        }

        foreach (var skin in model.GetComponentsInChildren<Renderer>())
            foreach (var material in skin.sharedMaterials)
                StringAssert.EndsWith(".mat", Path.GetFileName(AssetDatabase.GetAssetPath(material)), $"{skin.name} has a material of its own");

        var hitBoxes = model.GetComponentsInChildren<MeshCollider>();
        Assert.Greater(hitBoxes.Length, leastHitBoxes, "hit boxes");
        foreach (var hitBox in hitBoxes)
        {
            Assert.IsTrue(hitBox.convex, $"{hitBox.name} is not convex");
            Assert.LessOrEqual(hitBox.sharedMesh.GetIndexCount(0) / 3, 255, $"{hitBox.name} has too many triangles");
            Assert.IsFalse(hitBox.TryGetComponent<Renderer>(out _), $"{hitBox.name} is visible");
        }

        var wheels = model.GetComponentsInChildren<WheelCollider>().ToDictionary(w => w.name);
        CollectionAssert.AreEquivalent(wheelNames, wheels.Keys);
        foreach (var wheel in wheels.Values)
        {
            Assert.AreEqual(wheel.transform.position.y - wheel.suspensionDistance / 2, wheel.radius, 0.01f, $"{wheel.name} does not stand on the ground");
            Assert.AreEqual(wheel.name.EndsWith("R"), wheel.transform.position.x > 0, $"{wheel.name} is on the wrong side");
        }
        return wheels;
    }

    static long Triangles(Mesh mesh, int version) =>
        Enumerable.Range(0, mesh.subMeshCount).Sum(colour => mesh.GetLod(colour, version).indexCount / 3);
}
