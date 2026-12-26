using System;
using UnityEngine;

namespace NightHaul
{
    /// Tells the wheels how well the ground grips and how muddy it is. Ground without this has normal grip and no mud.
    /// On a Terrain the mud is where its layer "Mud" is painted. On a road tile both go from one end to the other.
    public class Ground : MonoBehaviour
    {
        const float TileLength = 20; // metres of every tile that goes from one surface to another

        [Tooltip("Grip where a road tile starts. 1 is normal")] public float GripAtStart = 1;
        [Tooltip("Grip where a road tile ends. 1 is normal")] public float GripAtEnd = 1;
        [Range(0, 1), Tooltip("How muddy a road tile is where it starts")] public float MudAtStart;
        [Range(0, 1), Tooltip("How muddy a road tile is where it ends")] public float MudAtEnd;

        float[,,] paint;
        int layer = -1;
        Vector3 corner, size;

        void Awake()
        {
            if (!TryGetComponent(out Terrain terrain)) return;
            var data = terrain.terrainData;
            layer = Array.FindIndex(data.terrainLayers, l => l.name == "Mud");
            paint = data.GetAlphamaps(0, 0, data.alphamapWidth, data.alphamapHeight);
            (corner, size) = (transform.position, data.size);
        }

        /// The grip of a place before mud takes some away. 1 is normal.
        public float Grip(Vector3 place) => Mathf.SmoothStep(GripAtStart, GripAtEnd, Along(place));

        float Along(Vector3 place) => transform.InverseTransformPoint(place).z / TileLength;

        /// How muddy a place is, from 0 to 1.
        public float Mud(Vector3 place)
        {
            if (layer < 0) return Mathf.SmoothStep(MudAtStart, MudAtEnd, Along(place));
            var x = (int)((place.x - corner.x) / size.x * paint.GetLength(1));
            var z = (int)((place.z - corner.z) / size.z * paint.GetLength(0));
            return paint[Mathf.Clamp(z, 0, paint.GetLength(0) - 1), Mathf.Clamp(x, 0, paint.GetLength(1) - 1), layer];
        }
    }
}
