using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

namespace NightHaul
{
    /// Switches between the chase camera and the driver's seat. In both you look around with the mouse. In the seat the mirrors work.
    [RequireComponent(typeof(Camera), typeof(ChaseCamera))]
    public class DriverView : MonoBehaviour
    {
        const float FieldOfView = 70, NearClip = 0.05f;
        const float MouseSpeed = 0.12f;      // degrees for each pixel
        const float StickSpeed = 120;        // degrees per second
        const float MostTurn = 130, MostTilt = 60;
        const float LowestOutside = 12;      // degrees. Lower, and the camera is near the ground
        static readonly Vector3 Eyes = new(0, 0.64f, 0); // from the middle of the seat

        [SerializeField, Tooltip("Shows a picture without any light on it")] Material mirrorImage;

        public bool Inside { get; private set; }

        ChaseCamera chase;
        Camera view;
        InputAction change, look;
        Transform truck, seat;
        TruckMirror[] mirrors;
        Vector2 turn; // to the right and up
        float outsideView, outsideClip;

        void Awake()
        {
            (chase, view) = (GetComponent<ChaseCamera>(), GetComponent<Camera>());
            (outsideView, outsideClip) = (view.fieldOfView, view.nearClipPlane);
            var map = InputSystem.actions.FindActionMap("Truck", true);
            change = map.FindAction("View", true);
            look = map.FindAction("Look", true);
            Cursor.lockState = CursorLockMode.Locked;
        }

        void Update()
        {
            if (change.WasPressedThisFrame()) Switch();
            var speed = look.activeControl?.device is Gamepad ? StickSpeed * Time.deltaTime : MouseSpeed;
            turn += look.ReadValue<Vector2>() * speed;
            turn.y = Mathf.Clamp(turn.y, -MostTilt, Inside ? MostTilt : LowestOutside);
            if (Inside) turn.x = Mathf.Clamp(turn.x, -MostTurn, MostTurn);
            else chase.Turn = turn;
        }

        void Switch()
        {
            Inside = !Inside;
            chase.enabled = !Inside;
            turn = Vector2.zero;
            view.fieldOfView = Inside ? FieldOfView : outsideView;
            view.nearClipPlane = Inside ? NearClip : outsideClip;
            if (!Inside) LeaveSeat();
        }

        void LateUpdate()
        {
            if (!Inside || !chase.Target) return;
            if (truck != chase.Target) TakeSeat(chase.Target);
            transform.SetPositionAndRotation(seat.position + truck.rotation * Eyes, truck.rotation * Quaternion.Euler(-turn.y, turn.x, 0));
            for (var i = 0; i < mirrors.Length; i++) mirrors[i].Follow(Time.frameCount % mirrors.Length == i); // each is a whole extra picture, so they take turns
        }

        void TakeSeat(Transform next)
        {
            LeaveSeat();
            truck = next;
            seat = truck.GetComponentsInChildren<Transform>().First(p => p.name.EndsWith("_Seat_FL"));
            mirrors = new[] { "L", "R", "In" }.Select(side => TruckMirror.Find(truck, side, mirrorImage)).Where(m => m != null).ToArray();
        }

        void LeaveSeat()
        {
            if (mirrors != null) foreach (var mirror in mirrors) mirror.Remove();
            (truck, mirrors) = (null, null);
        }

        void OnDestroy()
        {
            LeaveSeat();
            Cursor.lockState = CursorLockMode.None;
        }
    }
}
