using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// Drives a truck with six wheel colliders: two that steer in front, four driven ones behind.
    /// Whoever drives sets Throttle, Steer and Handbrake.
    [RequireComponent(typeof(Rigidbody))]
    public class Truck : MonoBehaviour
    {
        [SerializeField, Tooltip("km/h")] float topSpeed = 80;
        [SerializeField, Tooltip("kW")] float power = 130;

        // The speed each gear runs out at, as a share of the top speed
        static readonly float[] Gears = { 0.2f, 0.32f, 0.47f, 0.64f, 0.82f, 1 };
        const float ShiftTime = 0.4f;        // seconds without power
        const float ReverseSpeed = 12;       // km/h
        const float MaxSteer = 35;           // degrees
        const float SteerRate = 45;          // degrees per second
        const float PedalRate = 1.5f;        // full pedal in 1 / 1.5 seconds
        const float CorneringLimit = 4.5f;   // m/s². At speed the wheels turn only as far as this needs. Much more tips a truck over
        const float BrakeStrength = 5;       // m/s²
        const float CoastStrength = 0.25f;   // m/s²

        /// 1 is full ahead, -1 is brake first and then reverse.
        public float Throttle { get; set; }
        /// -1 is left, 1 is right.
        public float Steer { get; set; }
        public bool Handbrake { get; set; }

        public Rigidbody Body { get; private set; }
        /// Forward speed in m/s, negative in reverse.
        public float Speed => Vector3.Dot(Body.linearVelocity, transform.forward);
        /// 1 is the lowest gear.
        public int Gear { get; private set; } = 1;

        (WheelCollider collider, Transform look, Quaternion turn, bool front)[] wheels;
        float wheelbase, pedal, steerAngle, shifting;

        void Awake()
        {
            Body = GetComponent<Rigidbody>();
            var looks = GetComponentsInChildren<MeshFilter>();
            wheels = GetComponentsInChildren<WheelCollider>().Select(w =>
            {
                var look = looks.First(l => l.name.EndsWith(w.name)).transform;
                return (w, look, look.localRotation, w.name.StartsWith("Wheel_F"));
            }).ToArray();
            wheelbase = wheels.Where(w => w.front).Average(w => w.collider.transform.localPosition.z)
                - wheels.Where(w => !w.front).Average(w => w.collider.transform.localPosition.z);

            // Springs follow the weight, so every truck stands level: 1.5 bounces a second, half damped
            var load = Body.mass / wheels.Length;
            const float rate = 1.5f * 2 * Mathf.PI;
            foreach (var wheel in wheels)
                wheel.collider.suspensionSpring = new JointSpring { spring = load * rate * rate, damper = load * rate, targetPosition = 0.5f };
            wheels[0].collider.ConfigureVehicleSubsteps(5, 12, 15); // for the whole truck. The default shakes at low speed
        }

        void FixedUpdate() => Drive();

        /// One physics step of driving. Tests that step the physics themselves call this.
        public void Drive()
        {
            var step = Time.fixedDeltaTime;
            var speed = Speed;
            pedal = Mathf.MoveTowards(pedal, Throttle, PedalRate * step);
            ChangeGear(speed, step);

            var braking = Throttle * speed < 0 && Mathf.Abs(speed) > 0.5f;
            var standing = Throttle == 0 && Mathf.Abs(speed) < 0.3f;
            if (braking) pedal = 0;
            // The engine limits the wheels, not the truck, so they cannot race when they slip
            var wheelSpeed = wheels.Where(w => !w.front).Average(w => w.collider.rpm * w.collider.radius) * 2 * Mathf.PI / 60;
            var atLimit = pedal > 0 ? wheelSpeed > topSpeed / 3.6f : wheelSpeed < -ReverseSpeed / 3.6f;
            var pull = braking || atLimit || shifting > 0 || Handbrake ? 0 : pedal * power * 1000 / GearSpeed(Gear);
            var slow = Body.mass * (braking ? BrakeStrength * Mathf.Abs(Throttle) : standing ? BrakeStrength : Throttle == 0 ? CoastStrength : 0);

            var limit = Mathf.Min(MaxSteer, Mathf.Atan(wheelbase * CorneringLimit / Mathf.Max(speed * speed, 0.01f)) * Mathf.Rad2Deg);
            steerAngle = Mathf.MoveTowards(steerAngle, Steer * limit, SteerRate * step);

            foreach (var (wheel, _, _, front) in wheels)
            {
                if (front) wheel.steerAngle = steerAngle;
                else wheel.motorTorque = pull * wheel.radius / 4;
                var hold = Handbrake && !front ? Body.mass * BrakeStrength / 4 : 0;
                wheel.brakeTorque = Mathf.Max(slow / wheels.Length, hold) * wheel.radius;
            }
        }

        float GearSpeed(int gear) => Gears[gear - 1] * topSpeed / 3.6f;

        void ChangeGear(float speed, float step)
        {
            shifting -= step;
            if (shifting > 0) return;
            var next = Gear;
            // The gap between the two keeps it from hunting between gears
            if (Gear < Gears.Length && speed > GearSpeed(Gear) * 0.95f) next++;
            else if (Gear > 1 && speed < GearSpeed(Gear - 1) * 0.7f) next--;
            if (next == Gear) return;
            Gear = next;
            shifting = ShiftTime;
        }

        void Update()
        {
            foreach (var (wheel, look, turn, _) in wheels)
            {
                wheel.GetWorldPose(out var place, out var spin);
                look.SetPositionAndRotation(place, spin * turn);
            }
        }
    }
}
