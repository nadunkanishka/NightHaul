using UnityEngine;
using UnityEngine.InputSystem;

namespace NightHaul.Truck
{
    /// <summary>
    /// Chase camera behind the truck, toggled to a driver's-eye view.
    /// Look (right mouse drag or right stick) orbits the chase camera or
    /// turns the driver's head; the chase camera swings back behind the
    /// truck shortly after you let go.
    /// </summary>
    public class TruckCamera : MonoBehaviour
    {
        public Transform target;
        public Vector3 seat = new Vector3(-0.55f, 2.45f, 0.6f);  // driver's eye, truck space
        public float distance = 12f;
        public float pitch = 15f;
        public float lookHeight = 2f;
        public float followSharpness = 4f;
        public float recenterDelay = 1.5f;
        public float recenterSpeed = 90f;   // deg/s

        InputAction cameraAction, lookAction;
        bool inCab;
        float lookYaw, lookPitch, lastLookTime;

        void Awake()
        {
            cameraAction = InputSystem.actions.FindAction("Truck/Camera", true);
            lookAction = InputSystem.actions.FindAction("Truck/Look", true);
        }

        void LateUpdate()
        {
            if (cameraAction.WasPressedThisFrame())
            {
                inCab = !inCab;
                lookYaw = lookPitch = 0f;
            }

            var look = lookAction.ReadValue<Vector2>();
            if (lookAction.activeControl?.device is Gamepad) look *= Time.deltaTime;  // stick is deg/s, mouse is deg/pixel
            if (look != Vector2.zero) lastLookTime = Time.time;
            lookYaw += look.x;
            lookPitch -= look.y;

            if (inCab)
            {
                lookYaw = Mathf.Clamp(lookYaw, -120f, 120f);
                lookPitch = Mathf.Clamp(lookPitch, -60f, 60f);
                transform.SetPositionAndRotation(target.TransformPoint(seat),
                    target.rotation * Quaternion.Euler(lookPitch, lookYaw, 0f));
                return;
            }

            if (Time.time - lastLookTime > recenterDelay)
            {
                lookYaw = Mathf.MoveTowardsAngle(lookYaw, 0f, recenterSpeed * Time.deltaTime);
                lookPitch = Mathf.MoveTowards(lookPitch, 0f, recenterSpeed * Time.deltaTime);
            }
            lookPitch = Mathf.Clamp(lookPitch, -pitch - 5f, 75f - pitch);

            var flatForward = Vector3.ProjectOnPlane(target.forward, Vector3.up);
            float truckYaw = flatForward == Vector3.zero ? 0f : Quaternion.LookRotation(flatForward).eulerAngles.y;
            var orbit = Quaternion.Euler(pitch + lookPitch, truckYaw + lookYaw, 0f);
            var pivot = target.position + Vector3.up * lookHeight;
            var wanted = pivot - orbit * Vector3.forward * distance;
            transform.position = Vector3.Lerp(transform.position, wanted, 1f - Mathf.Exp(-followSharpness * Time.deltaTime));
            transform.LookAt(pivot);
        }
    }
}
