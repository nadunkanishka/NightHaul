using UnityEngine;
using UnityEngine.InputSystem;

namespace NightHaul
{
    /// Drives the truck with the keyboard or a gamepad. Switched off, it leaves the truck parked.
    [RequireComponent(typeof(Truck))]
    public class TruckControls : MonoBehaviour
    {
        Truck truck;
        InputAction drive, steer, handbrake, hitch, ramps, recover;

        void Awake()
        {
            truck = GetComponent<Truck>();
            var map = InputSystem.actions.FindActionMap("Truck", true);
            drive = map.FindAction("Drive", true);
            steer = map.FindAction("Steer", true);
            handbrake = map.FindAction("Handbrake", true);
            hitch = map.FindAction("Hitch", true);
            ramps = map.FindAction("Ramps", true);
            recover = map.FindAction("Recover", true);
        }

        void Update()
        {
            truck.Throttle = drive.ReadValue<float>();
            truck.Steer = steer.ReadValue<float>();
            truck.Handbrake = handbrake.IsPressed();
            if (hitch.WasPressedThisFrame()) truck.ToggleTrailer();
            if (ramps.WasPressedThisFrame()) truck.RampsInReach?.ToggleRamps();
            if (recover.WasPerformedThisFrame()) truck.Recover(); // the action waits until the key is held for 2 seconds
        }

        void OnDisable()
        {
            truck.Throttle = truck.Steer = 0;
            truck.Handbrake = true;
        }
    }
}
