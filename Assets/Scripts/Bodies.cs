using UnityEngine;

namespace NightHaul
{
    public static class Bodies
    {
        /// Puts a body somewhere, standing still.
        public static void Place(this Rigidbody body, Pose pose)
        {
            body.linearVelocity = body.angularVelocity = Vector3.zero;
            (body.position, body.rotation) = (pose.position, pose.rotation);
        }
    }
}
