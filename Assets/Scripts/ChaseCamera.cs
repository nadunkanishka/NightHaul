using UnityEngine;

namespace NightHaul
{
    /// Follows a truck from behind and above.
    public class ChaseCamera : MonoBehaviour
    {
        public Transform Target;
        [SerializeField] float distance = 11, height = 5, turnTime = 0.35f;

        float heading, turnSpeed;

        void LateUpdate()
        {
            if (!Target) return;
            heading = Mathf.SmoothDampAngle(heading, Target.eulerAngles.y, ref turnSpeed, turnTime);
            var turn = Quaternion.Euler(0, heading, 0);
            // The origin of a truck is under its front axle, so look at a point further back
            var middle = Target.position + Target.forward * -2.5f;
            transform.position = middle + turn * new Vector3(0, height, -distance);
            transform.LookAt(middle + Vector3.up * 1.8f);
        }
    }
}
