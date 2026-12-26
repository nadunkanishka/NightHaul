using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// A wheel collider and the wheel you see.
    class Wheel
    {
        const float MudGrip = 0.45f;         // share of the normal grip
        const float MudDrag = 0.6f;          // m/s²

        public readonly WheelCollider Collider;
        readonly Transform look;
        readonly Quaternion turn;
        readonly float load, grip;
        float share = 1; // of the normal grip

        public bool Front => Collider.name.StartsWith("Wheel_F");

        Wheel(WheelCollider collider, Transform look, float load)
        {
            (Collider, this.look, this.load) = (collider, look, load);
            turn = look.localRotation;
            grip = collider.sidewaysFriction.stiffness;
        }

        /// Finds the wheels of a vehicle and sets their springs for the weight that each one carries, so it stands level.
        public static Wheel[] FindAll(Component vehicle, float load)
        {
            var looks = vehicle.GetComponentsInChildren<MeshFilter>();
            var wheels = vehicle.GetComponentsInChildren<WheelCollider>()
                .Select(w => new Wheel(w, looks.First(l => l.name.EndsWith(w.name)).transform, load)).ToArray();
            const float rate = 1.5f * 2 * Mathf.PI; // 1.5 bounces a second, half damped
            foreach (var wheel in wheels)
                wheel.Collider.suspensionSpring = new JointSpring { spring = load * rate * rate, damper = load * rate, targetPosition = 0.5f };
            wheels[0].Collider.ConfigureVehicleSubsteps(5, 12, 15); // for the whole vehicle. The default shakes at low speed
            return wheels;
        }

        /// Brakes with a force in newtons. The ground under the wheel sets its grip, and mud slows it too.
        public void Brake(float force)
        {
            var (dry, mud) = (1f, 0f);
            if (Collider.GetGroundHit(out var hit) && hit.collider.TryGetComponent(out Ground ground)) (dry, mud) = (ground.Grip(hit.point), ground.Mud(hit.point));
            var now = dry * Mathf.Lerp(1, MudGrip, mud);
            if (now != share)
            {
                share = now;
                var (forward, sideways) = (Collider.forwardFriction, Collider.sidewaysFriction);
                forward.stiffness = sideways.stiffness = grip * share;
                (Collider.forwardFriction, Collider.sidewaysFriction) = (forward, sideways);
            }
            Collider.brakeTorque = force * Collider.radius;
            if (mud == 0) return;
            // Not with the brakes: Unity holds the braked wheels of a standing truck, and it could never drive out
            var body = Collider.attachedRigidbody;
            body.AddForceAtPosition(-Vector3.ClampMagnitude(body.GetPointVelocity(hit.point), 1) * (mud * MudDrag * load), hit.point);
        }

        /// Moves the wheel you see to where the collider is.
        public void Show()
        {
            Collider.GetWorldPose(out var place, out var spin);
            look.SetPositionAndRotation(place, spin * turn);
        }
    }
}
