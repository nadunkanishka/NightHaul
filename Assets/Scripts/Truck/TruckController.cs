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
        public TruckWheel[] wheels;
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
        public float maxLateralAccel = 2.5f;  // m/s2; steering lock shrinks with speed to keep the turn under this, a loaded rig tips at about 3.5
        public float steerSpeed = 60f;      // deg/s, heavy steering

        public Gearbox Gearbox { get; private set; }
        public float EngineRpm { get; private set; }
        public float ForwardSpeed { get; private set; }
        public float BrakeTorque { get; private set; }  // Nm per wheel this step, so a trailer can brake with the cab
        public Trailer Trailer { get; set; }            // set by the hitched trailer, so a reset can bring it along

        const float RestHeight = 0.05f;  // origin sits at ground level on its wheels; a little margin so nothing starts inside the ground

        Rigidbody body;
        InputAction throttleAction, brakeAction, steerAction, resetAction;
        float steerAngle;
        float wheelbase;    // front axle to the middle of the rear tandem, m

        void Awake()
        {
            body = GetComponent<Rigidbody>();
            body.centerOfMass = centerOfMass;
            Gearbox = new Gearbox(gearRatios, reverseRatio, finalDrive);

            throttleAction = InputSystem.actions.FindAction("Truck/Throttle", true);
            brakeAction = InputSystem.actions.FindAction("Truck/Brake", true);
            steerAction = InputSystem.actions.FindAction("Truck/Steer", true);
            resetAction = InputSystem.actions.FindAction("Truck/Reset", true);

            foreach (var w in wheels) w.Init();
            // a 28 t rig on default substeps lets the drive wheels slip far more than their load allows
            wheels[0].collider.ConfigureVehicleSubsteps(5f, 12, 15);

            Vector3 front = Vector3.zero, rear = Vector3.zero;
            int nf = 0, nr = 0;
            foreach (var w in wheels)
            {
                var p = transform.InverseTransformPoint(w.collider.transform.position);
                if (w.steer) { front += p; nf++; } else { rear += p; nr++; }
            }
            wheelbase = Mathf.Abs(front.z / Mathf.Max(nf, 1) - rear.z / Mathf.Max(nr, 1));
        }

        void OnEnable() => InputSystem.actions.FindActionMap("Truck", true).Enable();

        void Update()
        {
            if (resetAction.WasPressedThisFrame()) ResetUpright();

            foreach (var w in wheels) w.SyncMesh();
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

            // shift on road speed: wheel rpm jumps with every torque change and made the box hunt
            float roadRpm = Mathf.Abs(ForwardSpeed) / (2f * Mathf.PI * wheels[0].collider.radius) * 60f * Gearbox.TotalRatio;
            Gearbox.Update(ForwardSpeed, throttle, brake, Mathf.Max(idleRpm, roadRpm), Time.fixedDeltaTime);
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

            BrakeTorque = brakeNm;

            // less steering lock at speed: tan(angle) = wheelbase * a / v^2 keeps the turn under maxLateralAccel
            float v2 = ForwardSpeed * ForwardSpeed;
            float lockAngle = v2 < 0.01f ? maxSteerAngle
                : Mathf.Min(maxSteerAngle, Mathf.Atan(wheelbase * maxLateralAccel / v2) * Mathf.Rad2Deg);
            float target = steer * lockAngle;
            steerAngle = Mathf.MoveTowards(steerAngle, target, steerSpeed * Time.fixedDeltaTime);

            foreach (var w in wheels)
            {
                w.UpdateGrip();
                w.collider.motorTorque = w.drive ? wheelTorque : 0f;
                w.collider.brakeTorque = brakeNm;
                if (w.steer) w.collider.steerAngle = steerAngle;
            }
        }

        /// Sets the rig back on its wheels where it lies, facing the same way:
        /// the cab on the ground below it and the trailer straight behind on the hitch.
        public void ResetUpright()
        {
            var forward = Vector3.ProjectOnPlane(transform.forward, Vector3.up);
            if (forward.sqrMagnitude < 0.01f) forward = Vector3.ProjectOnPlane(transform.up, Vector3.up);   // nose straight up or down
            var rotation = Quaternion.LookRotation(forward.normalized);
            var position = body.position;
            position.y = GroundBelow(position) + RestHeight;
            Place(body, position, rotation);

            if (Trailer == null) return;
            var fifthWheel = position + rotation * transform.Find("FifthWheel").localPosition;
            var kingpin = Trailer.transform.Find("Kingpin").localPosition;
            Place(Trailer.GetComponent<Rigidbody>(), fifthWheel - rotation * kingpin, rotation);
        }

        static void Place(Rigidbody rb, Vector3 position, Quaternion rotation)
        {
            rb.linearVelocity = Vector3.zero;
            rb.angularVelocity = Vector3.zero;
            rb.position = position;
            rb.rotation = rotation;
        }

        /// Height of the first surface under the point that is not part of this rig.
        float GroundBelow(Vector3 point)
        {
            var trailerBody = Trailer != null ? Trailer.GetComponent<Rigidbody>() : null;
            var hits = Physics.RaycastAll(point + Vector3.up * 20f, Vector3.down, 100f, ~0, QueryTriggerInteraction.Ignore);
            System.Array.Sort(hits, (a, b) => a.distance.CompareTo(b.distance));
            foreach (var hit in hits)
                if (hit.rigidbody != body && (trailerBody == null || hit.rigidbody != trailerBody))
                    return hit.point.y;
            return point.y;
        }

        void OnGUI()
        {
            string gear = Gearbox == null ? "-" : Gearbox.InReverse ? "R" : Gearbox.Gear.ToString();
            GUI.Label(new Rect(10, 10, 300, 22),
                $"{Mathf.Abs(ForwardSpeed) * 3.6f:0} km/h   gear {gear}   {EngineRpm:0} rpm");
        }
    }
}
