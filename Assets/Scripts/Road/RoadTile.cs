using UnityEngine;

namespace NightHaul.Road
{
    /// <summary>
    /// Centre line of a Road_* tile, worked out from its root and its End marker.
    /// </summary>
    public static class RoadTile
    {
        /// Turn in degrees, right positive; 0 on a straight.
        public static float Turn(Transform tile) => Mathf.DeltaAngle(0f, tile.Find("End").localEulerAngles.y);

        /// Centre-line radius, m; infinite on a straight.
        public static float Radius(Transform tile)
        {
            float half = Mathf.Abs(Turn(tile)) * 0.5f * Mathf.Deg2Rad;
            return half < 0.001f ? float.PositiveInfinity : tile.Find("End").localPosition.magnitude / (2f * Mathf.Sin(half));
        }

        /// Centre-line length, m.
        public static float Length(Transform tile)
        {
            float radius = Radius(tile);
            return float.IsInfinity(radius) ? tile.Find("End").localPosition.magnitude
                : radius * Mathf.Abs(Turn(tile)) * Mathf.Deg2Rad;
        }

        /// World pose on the centre line, t from 0 (root) to 1 (End).
        public static Pose PoseAt(Transform tile, float t)
        {
            float turn = Turn(tile), radius = Radius(tile), angle = turn * t * Mathf.Deg2Rad;
            var local = float.IsInfinity(radius) ? tile.Find("End").localPosition * t
                : new Vector3(Mathf.Sign(turn) * radius * (1f - Mathf.Cos(angle)), 0f, radius * Mathf.Sin(Mathf.Abs(angle)));
            return new Pose(tile.TransformPoint(local), tile.rotation * Quaternion.Euler(0f, turn * t, 0f));
        }
    }
}
