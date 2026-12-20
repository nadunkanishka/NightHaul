using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace NightHaul.Truck
{
    /// <summary>
    /// Drives the cab: reads the Truck input map, runs the gearbox and feeds
    /// torque, brakes and steering to the WheelColliders.
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    public class TruckController : MonoBehaviour
    {
        [Serializable]
        public class Wheel
        {
            public WheelCollider collider;
            public Transform mesh;
            public bool steer;
            public bool drive;
            [NonSerialized] public Quaternion meshOffset;
        }

        public Wheel[] wheels;
        public Vector3 centerOfMass = new Vector3(0f, 0.9f, 0f);

        [Header("Engine")]
        public float maxTorque = 1800f;     // Nm at the crankshaft
        public float idleRpm = 600f;
        public float peakRpm = 1600f;       // full torque up to here
        public float redlineRpm = 2100f;    // torque falls to zero here
        public float engineBrake = 0.15f;   // share of max torque used to slow the truck off throttle

        [Header("Gearbox")]
        public float[] gearRatios = { 7.0f, 5.0f, 3.6f, 2.6f, 1.8f, 1.3f };
        public float reverseRatio = 7.0f;
        public float finalDrive = 5.3f;     // top gear hits redline at about 60 km/h

        [Header("Brakes and steering")]
        public float brakeTorque = 12000f;  // Nm per wheel
        public float holdTorque = 3000f;    // Nm per wheel when stopped with no pedal
        public float maxSteerAngle = 35f;
        public float highSpeedSteerAngle = 12f;
        public float steerSpeed = 60f;      // deg/s, heavy steering

        public Gearbox Gearbox { get; private set; }
        public float EngineRpm { get; private set; }
        public float ForwardSpeed { get; private set; }

        Rigidbody body;
        InputAction throttleAction, brakeAction, steerAction, resetAction;
        float steerAngle;

        void Awake()
        {
            body = GetComponent<Rigidbody>();
            body.centerOfMass = centerOfMass;
            Gearbox = new Gearbox(gearRatios, reverseRatio, finalDrive);

            throttleAction = InputSystem.actions.FindAction("Truck/Throttle", true);
            brakeAction = InputSystem.actions.FindAction("Truck/Brake", true);
            steerAction = InputSystem.actions.FindAction("Truck/Steer", true);
            resetAction = InputSystem.actions.FindAction("Truck/Reset", true);

            foreach (var w in wheels)
            {
                w.collider.GetWorldPose(out _, out var rot);
                w.meshOffset = Quaternion.Inverse(rot) * w.mesh.rotation;
            }
        }

        void OnEnable() => InputSystem.actions.FindActionMap("Truck", true).Enable();

        void Update()
        {
            if (resetAction.WasPressedThisFrame()) ResetUpright();

            foreach (var w in wheels)
            {
                w.collider.GetWorldPose(out var pos, out var rot);
                w.mesh.SetPositionAndRotation(pos, rot * w.meshOffset);
            }
        }

        void FixedUpdate()
        {
            float throttle = throttleAction.ReadValue<float>();
            float brake = brakeAction.ReadValue<float>();
            float steer = steerAction.ReadValue<float>();

            ForwardSpeed = Vector3.Dot(body.linearVelocity, transform.forward);

            // engine rpm follows the driven wheels
            float wheelRpm = 0f;
            int driven = 0;
            foreach (var w in wheels)
                if (w.drive) { wheelRpm += w.collider.rpm; driven++; }
            wheelRpm /= Mathf.Max(driven, 1);
            EngineRpm = Mathf.Max(idleRpm, Mathf.Abs(wheelRpm) * Gearbox.TotalRatio);

            Gearbox.Update(ForwardSpeed, throttle, brake, EngineRpm);
            var (drive, brakePedal) = Gearbox.Pedals(throttle, brake);

            float torqueCurve = Mathf.Clamp01((redlineRpm - EngineRpm) / (redlineRpm - peakRpm));
            float sign = Gearbox.InReverse ? -1f : 1f;
            float wheelTorque = drive > 0.01f
                ? sign * drive * maxTorque * torqueCurve * Gearbox.TotalRatio / Mathf.Max(driven, 1)
                : 0f;

            bool stopped = Mathf.Abs(ForwardSpeed) < Gearbox.StopSpeed;
            float brakeNm = brakePedal * brakeTorque;
            if (drive < 0.01f && brakePedal < 0.01f)
                brakeNm = stopped ? holdTorque : engineBrake * maxTorque * Gearbox.TotalRatio / wheels.Length;

            // less steering lock at speed, turned at a fixed rate
            float speed01 = Mathf.Clamp01(Mathf.Abs(ForwardSpeed) / 16.7f);
            float target = steer * Mathf.Lerp(maxSteerAngle, highSpeedSteerAngle, speed01);
            steerAngle = Mathf.MoveTowards(steerAngle, target, steerSpeed * Time.fixedDeltaTime);

            foreach (var w in wheels)
            {
                w.collider.motorTorque = w.drive ? wheelTorque : 0f;
                w.collider.brakeTorque = brakeNm;
                if (w.steer) w.collider.steerAngle = steerAngle;
            }
        }

        void ResetUpright()
        {
            body.linearVelocity = Vector3.zero;
            body.angularVelocity = Vector3.zero;
            var forward = Vector3.ProjectOnPlane(transform.forward, Vector3.up).normalized;
            body.position += Vector3.up * 1.5f;
            body.rotation = Quaternion.LookRotation(forward == Vector3.zero ? Vector3.forward : forward);
        }

        void OnGUI()
        {
            string gear = Gearbox == null ? "-" : Gearbox.InReverse ? "R" : Gearbox.Gear.ToString();
            GUI.Label(new Rect(10, 10, 300, 22),
                $"{Mathf.Abs(ForwardSpeed) * 3.6f:0} km/h   gear {gear}   {EngineRpm:0} rpm");
        }
    }
}
