using System.Linq;
using UnityEngine;

namespace NightHaul
{
    static class HitBoxes
    {
        /// Turns every COL_ part of an imported model into an invisible convex hit box.
        public static void Add(GameObject model)
        {
            foreach (var part in model.GetComponentsInChildren<MeshFilter>().Where(p => p.name.StartsWith("COL_")))
            {
                var hitBox = part.gameObject.AddComponent<MeshCollider>();
                hitBox.convex = true;
                hitBox.sharedMesh = part.sharedMesh;
                Object.DestroyImmediate(part.GetComponent<MeshRenderer>());
                Object.DestroyImmediate(part);
            }
        }
    }
}
