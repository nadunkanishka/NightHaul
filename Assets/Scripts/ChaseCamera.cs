using UnityEngine;

namespace NightHaul
{
    /// Follows a truck from behind and above, further away when it pulls a trailer. It can turn around the truck.
    public class ChaseCamera : MonoBehaviour
    {
        const float EyeLevel = 1.8f;    // the height of the point it looks at
        const float LeastHeight = 1;    // above the terrain

        public Transform Target;
        [HideInInspector] public Vector2 Turn; // how far you look to the right and up, in degrees
        [SerializeField] float distance = 11, height = 5, turnTime = 0.35f, trailerDistance = 19, trailerHeight = 8;

        float heading, turnSpeed, away; // away is 1 at the trailer distance

        void LateUpdate()
        {
            if (!Target) return;
            heading = Mathf.SmoothDampAngle(heading, Target.eulerAngles.y, ref turnSpeed, turnTime);
            var pulls = Target.TryGetComponent(out Truck truck) && truck.Trailer;
            away = Mathf.MoveTowards(away, pulls ? 1 : 0, Time.deltaTime);
            var turn = Quaternion.Euler(0, heading + Turn.x, 0) * Quaternion.Euler(-Turn.y, 0, 0);
            // The origin of a truck is under its front axle, so look at a point further back
            var middle = Target.position + Target.forward * -2.5f + Vector3.up * EyeLevel;
            var place = middle + turn * new Vector3(0, Mathf.SmoothStep(height, trailerHeight, away) - EyeLevel, -Mathf.SmoothStep(distance, trailerDistance, away));
            var land = Terrain.activeTerrain;
            if (land) place.y = Mathf.Max(place.y, land.transform.position.y + land.SampleHeight(place) + LeastHeight);
            transform.position = place;
            transform.LookAt(middle);
        }
    }
}
