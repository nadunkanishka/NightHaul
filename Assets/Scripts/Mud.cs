using System;
using UnityEngine;

namespace NightHaul
{
    /// Put this on a Terrain. Where its layer "Mud" is painted, wheels grip less and roll harder.
    [RequireComponent(typeof(Terrain))]
    public class Mud : MonoBehaviour
    {
        float[,,] paint;
        int layer;
        Vector3 corner, size;

        void Awake()
        {
            var data = GetComponent<Terrain>().terrainData;
            layer = Array.FindIndex(data.terrainLayers, l => l.name == "Mud");
            paint = data.GetAlphamaps(0, 0, data.alphamapWidth, data.alphamapHeight);
            (corner, size) = (transform.position, data.size);
        }

        /// How muddy a place is, from 0 to 1.
        public float At(Vector3 place)
        {
            if (layer < 0) return 0;
            var x = (int)((place.x - corner.x) / size.x * paint.GetLength(1));
            var z = (int)((place.z - corner.z) / size.z * paint.GetLength(0));
            return paint[Mathf.Clamp(z, 0, paint.GetLength(0) - 1), Mathf.Clamp(x, 0, paint.GetLength(1) - 1), layer];
        }
    }
}
