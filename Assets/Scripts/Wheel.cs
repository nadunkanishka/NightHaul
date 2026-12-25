using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// A wheel collider and the wheel you see.
    class Wheel
    {
        public readonly WheelCollider Collider;
        readonly Transform look;
        readonly Quaternion turn;

        public bool Front => Collider.name.StartsWith("Wheel_F");

        Wheel(WheelCollider collider, Transform look)
        {
            (Collider, this.look) = (collider, look);
            turn = look.localRotation;
        }

        /// Finds the wheels of a vehicle and sets their springs for the weight that each one carries, so it stands level.
        public static Wheel[] FindAll(Component vehicle, float load)
        {
            var looks = vehicle.GetComponentsInChildren<MeshFilter>();
            var wheels = vehicle.GetComponentsInChildren<WheelCollider>()
                .Select(w => new Wheel(w, looks.First(l => l.name.EndsWith(w.name)).transform)).ToArray();
            const float rate = 1.5f * 2 * Mathf.PI; // 1.5 bounces a second, half damped
            foreach (var wheel in wheels)
                wheel.Collider.suspensionSpring = new JointSpring { spring = load * rate * rate, damper = load * rate, targetPosition = 0.5f };
            wheels[0].Collider.ConfigureVehicleSubsteps(5, 12, 15); // for the whole vehicle. The default shakes at low speed
            return wheels;
        }

        /// Moves the wheel you see to where the collider is.
        public void Show()
        {
            Collider.GetWorldPose(out var place, out var spin);
            look.SetPositionAndRotation(place, spin * turn);
        }
    }
}
