using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// Drives a truck or the tractor: two wheel colliders that steer in front, and driven ones behind, four on a truck and two on the tractor.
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
        const float Idle = 0.2f;             // engine speed with the pedal up, as a share of where the gear runs out
        const float EngineRate = 1.5f;       // that share per second
        const float SteepClimb = 0.25f;      // metres up for each metre driven, 14 degrees. No shift up: without power it would roll back down a ramp

        /// 1 is full ahead, -1 is brake first and then reverse.
        public float Throttle { get; set; }
        /// -1 is left, 1 is right.
        public float Steer { get; set; }
        public bool Handbrake { get; set; }

        public Rigidbody Body { get; private set; }
        /// Forward speed in m/s, negative in reverse.
        public float Speed => Vector3.Dot(Body.linearVelocity, transform.forward);
        public bool IsStanding => Body.linearVelocity.magnitude < 0.5f;
        /// Where a trailer goes. A dump truck has none.
        public Transform Hitch { get; private set; }
        /// The trailer it pulls, or null.
        public Trailer Trailer { get; internal set; }
        /// The trailer that can be hitched right now, or null.
        public Trailer TrailerInReach => FindObjectsByType<Trailer>().FirstOrDefault(t => t.CanHitch(this));
        /// The trailer whose ramps can be opened or closed from here, or null.
        public Trailer RampsInReach => FindObjectsByType<Trailer>().FirstOrDefault(t => t.RampsReachable(this));
        /// 1 is the lowest gear.
        public int Gear { get; private set; } = 1;

        /// 1 is where the gear runs out.
        public float EngineSpeed { get; private set; } = Idle;

        Wheel[] wheels;
        Dashboard dashboard;
        int driven;
        float wheelbase, pedal, steerAngle, shifting;

        void Awake()
        {
            Body = GetComponent<Rigidbody>();
            Hitch = GetComponentsInChildren<Transform>().FirstOrDefault(p => p.name == "Semi_Hitch");
            wheels = Wheel.FindAll(this, Body.mass / GetComponentsInChildren<WheelCollider>().Length);
            dashboard = new Dashboard(transform);
            driven = wheels.Count(w => !w.Front);
            wheelbase = wheels.Where(w => w.Front).Average(w => w.Collider.transform.localPosition.z)
                - wheels.Where(w => !w.Front).Average(w => w.Collider.transform.localPosition.z);
        }

        /// Hitches the trailer in reach, or unhitches the one it pulls.
        public void ToggleTrailer()
        {
            if (Trailer) Trailer.Unhitch();
            else TrailerInReach?.Hitch(this);
        }

        /// Puts the truck and its trailer upright on the nearest free piece of road. Without a road it does nothing.
        public void Recover()
        {
            var road = FindAnyObjectByType<Road>();
            if (!road) return;
            var nearest = road.Nearest(Body.position);
            for (var i = 0; i < road.Points.Length; i++)
            {
                var pose = road.At(nearest + (i % 2 == 0 ? i / 2 : -(i + 1) / 2)); // here, one back, one on, two back...
                if (Vector3.Dot(pose.forward, transform.forward) < 0) pose.rotation = Quaternion.LookRotation(-pose.forward);
                pose.position += Vector3.up * 0.1f;
                if (!IsFree(pose)) continue;
                (pedal, steerAngle, Gear) = (0, 0, 1);
                Body.Place(pose);
                if (Trailer) Trailer.PlaceBehind(pose);
                return;
            }
        }

        bool IsFree(Pose pose)
        {
            var (front, back) = (2, Trailer ? 15 : 7); // metres from the front axle, with a little room
            var middle = pose.position + pose.rotation * new Vector3(0, 2.2f, (front - back) / 2f);
            return Physics.OverlapBox(middle, new Vector3(1.5f, 1.5f, (front + back) / 2f), pose.rotation, ~0, QueryTriggerInteraction.Ignore)
                .All(c => c is TerrainCollider || c.attachedRigidbody && (c.attachedRigidbody == Body || Trailer && c.attachedRigidbody == Trailer.Body));
        }

        void FixedUpdate() => Drive();

        /// One physics step of driving. Tests that step the physics themselves call this.
        public void Drive()
        {
            var step = Time.fixedDeltaTime;
            var speed = Speed;
            pedal = Mathf.MoveTowards(pedal, Throttle, PedalRate * step);
            ChangeGear(speed, step);

            var handbrake = Handbrake || Trailer && Trailer.Busy;
            var braking = Throttle * speed < 0 && Mathf.Abs(speed) > 0.5f;
            var standing = Throttle == 0 && Mathf.Abs(speed) < 0.3f;
            if (braking) pedal = 0;
            // The engine limits the wheels, not the truck, so they cannot race when they slip
            var wheelSpeed = wheels.Where(w => !w.Front).Average(w => w.Collider.rpm * w.Collider.radius) * 2 * Mathf.PI / 60;
            EngineSpeed = Mathf.MoveTowards(EngineSpeed, Mathf.Clamp(Mathf.Abs(wheelSpeed) / GearSpeed(Gear), Idle, 1), EngineRate * step);
            var atLimit = pedal > 0 ? wheelSpeed > topSpeed / 3.6f : wheelSpeed < -ReverseSpeed / 3.6f;
            var pull = braking || atLimit || shifting > 0 || handbrake ? 0 : pedal * power * 1000 / GearSpeed(Gear);
            var slow = braking ? BrakeStrength * Mathf.Abs(Throttle) : standing ? BrakeStrength : Throttle == 0 ? CoastStrength : 0;
            if (Trailer) Trailer.Braking = handbrake ? BrakeStrength : slow;

            var limit = Mathf.Min(MaxSteer, Mathf.Atan(wheelbase * CorneringLimit / Mathf.Max(speed * speed, 0.01f)) * Mathf.Rad2Deg);
            steerAngle = Mathf.MoveTowards(steerAngle, Steer * limit, SteerRate * step);

            foreach (var w in wheels)
            {
                var wheel = w.Collider;
                if (w.Front) wheel.steerAngle = steerAngle;
                else wheel.motorTorque = pull * wheel.radius / driven;
                var hold = handbrake && !w.Front ? Body.mass * BrakeStrength / driven : 0;
                w.Brake(Mathf.Max(Body.mass * slow / wheels.Length, hold));
            }
        }

        float GearSpeed(int gear) => Gears[gear - 1] * topSpeed / 3.6f;

        void ChangeGear(float speed, float step)
        {
            shifting -= step;
            if (shifting > 0) return;
            var next = Gear;
            // The gap between the two keeps it from hunting between gears
            if (Gear < Gears.Length && speed > GearSpeed(Gear) * 0.95f && transform.forward.y < SteepClimb) next++;
            else if (Gear > 1 && speed < GearSpeed(Gear - 1) * 0.7f) next--;
            if (next == Gear) return;
            Gear = next;
            shifting = ShiftTime;
        }

        void Update()
        {
            foreach (var wheel in wheels) wheel.Show();
            dashboard.Show(steerAngle, Mathf.Abs(Speed) * 3.6f / topSpeed, EngineSpeed);
        }
    }
}
