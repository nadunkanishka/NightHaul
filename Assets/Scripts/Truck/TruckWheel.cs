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
        [NonSerialized] float grip = 1f;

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

        /// WheelColliders ignore physics materials, so copy the friction of the
        /// surface under the wheel (mud) onto the tyre. No material means full grip.
        public void UpdateGrip()
        {
            if (!collider.GetGroundHit(out var hit)) return;
            var surface = hit.collider.sharedMaterial;
            float wanted = surface != null ? surface.staticFriction : 1f;
            if (wanted == grip) return;
            grip = wanted;
            var forward = collider.forwardFriction;
            var sideways = collider.sidewaysFriction;
            forward.stiffness = sideways.stiffness = grip;
            collider.forwardFriction = forward;
            collider.sidewaysFriction = sideways;
        }

        public void SyncMesh()
        {
            collider.GetWorldPose(out var pos, out var rot);
            mesh.SetPositionAndRotation(pos, rot * meshOffset);
        }
    }
}
