using UnityEngine;

namespace NightHaul
{
    /// Follows a truck from behind and above, further away when it pulls a trailer.
    public class ChaseCamera : MonoBehaviour
    {
        public Transform Target;
        [SerializeField] float distance = 11, height = 5, turnTime = 0.35f, trailerDistance = 19, trailerHeight = 8;

        float heading, turnSpeed, away; // away is 1 at the trailer distance

        void LateUpdate()
        {
            if (!Target) return;
            heading = Mathf.SmoothDampAngle(heading, Target.eulerAngles.y, ref turnSpeed, turnTime);
            var pulls = Target.TryGetComponent(out Truck truck) && truck.Trailer;
            away = Mathf.MoveTowards(away, pulls ? 1 : 0, Time.deltaTime);
            var turn = Quaternion.Euler(0, heading, 0);
            // The origin of a truck is under its front axle, so look at a point further back
            var middle = Target.position + Target.forward * -2.5f;
            transform.position = middle + turn * new Vector3(0, Mathf.SmoothStep(height, trailerHeight, away), -Mathf.SmoothStep(distance, trailerDistance, away));
            transform.LookAt(middle + Vector3.up * 1.8f);
        }
    }
}
