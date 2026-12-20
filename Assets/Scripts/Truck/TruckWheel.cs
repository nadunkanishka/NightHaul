using System;
using UnityEngine;

namespace NightHaul.Truck
{
    /// <summary>A WheelCollider and the mesh that follows it.</summary>
    [Serializable]
    public class TruckWheel
    {
        public WheelCollider collider;
        public Transform mesh;
        public bool steer;
        public bool drive;
        [Tooltip("Load this wheel carries at rest, N. Unity's own guess ignores the trailer hitch.")]
        public float load;
        [NonSerialized] Quaternion meshOffset;

        /// Call once at start, after the body's centre of mass is set: sets the
        /// wheel's real load and remembers how the mesh is turned relative to the collider.
        public void Init()
        {
            // the spring holds sprungMass at its target; the hitched rig's real share
            // keeps every wheel at the height it was modelled at
            if (load > 0f) collider.sprungMass = load / -Physics.gravity.y;
            collider.GetWorldPose(out _, out var rot);
            meshOffset = Quaternion.Inverse(rot) * mesh.rotation;
        }

        public void SyncMesh()
        {
            collider.GetWorldPose(out var pos, out var rot);
            mesh.SetPositionAndRotation(pos, rot * meshOffset);
        }
    }
}
