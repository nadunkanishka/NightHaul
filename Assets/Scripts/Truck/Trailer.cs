using UnityEngine;
using UnityEngine.InputSystem;

namespace NightHaul.Truck
{
    /// <summary>
    /// Trailer wheels, landing legs and hitch. The wheels brake together with the
    /// tractor. The Hitch button parks the trailer on its legs and lets go of it,
    /// or couples it again once the cab has been backed under the kingpin.
    /// </summary>
    public class Trailer : MonoBehaviour
    {
        public TruckController tractor;
        public TruckWheel[] wheels;

        [Header("Hitch")]
        public float reach = 0.8f;          // m between kingpin and fifth wheel that still couples
        public float maxHitchAngle = 60f;   // deg between cab and trailer
        public float pullSpeed = 0.5f;      // m/s, how fast the hitch closes the last gap
        public float legSpeed = 0.3f;       // m/s
        public float parkingBrake = 12000f; // Nm per wheel while parked
        public bool startParked;            // stands on its legs, unhitched, when the scene starts

        const float LegTravel = 0.3f;       // from cranked up to standing on the ground
        const float PromptDistance = 15f;   // m
        const float PromptSide = 2.5f;      // m to either side; under half the yard's spacing

        /// The kingpin is locked to the fifth wheel.
        public bool IsHitched => joint.xMotion == ConfigurableJointMotion.Locked;

        // shortcut: the joint is set up for one cab and only freed, never removed; build it at runtime when there are several cabs
        ConfigurableJoint joint;
        Transform legs, kingpin, fifthWheel;
        BoxCollider[] legColliders;
        InputAction hitchAction;
        bool wantHitched = true;
        float legDrop;   // m the legs are lowered
        float gap;       // m the closing hitch still allows

        void Awake()
        {
            // keep the balance as it is when the leg colliders switch on
            var body = GetComponent<Rigidbody>();
            body.centerOfMass = body.centerOfMass;
            var (tensor, rotation) = (body.inertiaTensor, body.inertiaTensorRotation);
            body.inertiaTensor = tensor;
            body.inertiaTensorRotation = rotation;
            foreach (var w in wheels) w.Init();

            joint = GetComponent<ConfigurableJoint>();
            legs = transform.Find("LandingLegs");
            legColliders = legs.GetComponents<BoxCollider>();
            // the feet slide so the nose can swing onto the hitch; the parking brakes hold a parked trailer
            var slide = new PhysicsMaterial { staticFriction = 0f, dynamicFriction = 0f, frictionCombine = PhysicsMaterialCombine.Minimum };
            foreach (var c in legColliders) c.sharedMaterial = slide;
            kingpin = transform.Find("Kingpin");
            fifthWheel = tractor.transform.Find("FifthWheel");
            hitchAction = InputSystem.actions.FindAction("Truck/Hitch", true);
            if (!startParked) { tractor.Trailer = this; return; }

            wantHitched = false;
            SetJoint(ConfigurableJointMotion.Free, ConfigurableJointMotion.Free);
            legDrop = LegTravel;
            legs.localPosition = Vector3.down * legDrop;
            foreach (var c in legColliders) c.enabled = true;
        }

        void Update()
        {
            if (hitchAction.WasPressedThisFrame())
            {
                if (!wantHitched) { if (CanHitch()) StartHitch(); }
                else if (Stopped) wantHitched = false;
            }
            foreach (var w in wheels) w.SyncMesh();
        }

        void FixedUpdate()
        {
            if (wantHitched && !IsHitched)
            {
                gap = Mathf.MoveTowards(gap, 0f, pullSpeed * Time.fixedDeltaTime);
                if (gap > 0f) joint.linearLimit = new SoftJointLimit { limit = gap };
                else SetJoint(ConfigurableJointMotion.Locked, ConfigurableJointMotion.Limited);
            }
            // legs go down before the hitch lets go, and up only once it holds
            MoveLegs(wantHitched && IsHitched ? 0f : LegTravel);
            if (!wantHitched && IsHitched && legDrop == LegTravel)
            {
                SetJoint(ConfigurableJointMotion.Free, ConfigurableJointMotion.Free);
                tractor.Trailer = null;
            }

            // free wheels while the hitch closes: against two sets of locked brakes the pull tips the cab over backwards
            float brake = !wantHitched ? parkingBrake : IsHitched ? tractor.BrakeTorque : 0f;
            foreach (var w in wheels)
            {
                w.UpdateGrip();
                w.collider.brakeTorque = brake;
                // with zero torque on every wheel PhysX parks the trailer with sticky friction; a tiny torque keeps it rolling
                w.collider.motorTorque = 0.0001f;
            }
        }

        bool Stopped => Mathf.Abs(tractor.ForwardSpeed) < Gearbox.StopSpeed;

        bool CanHitch() => Stopped && tractor.Trailer == null
            && Vector3.Distance(kingpin.position, fifthWheel.position) < reach
            && Vector3.Angle(transform.forward, tractor.transform.forward) < maxHitchAngle
            && Vector3.Angle(transform.up, tractor.transform.up) < 10f;

        void StartHitch()
        {
            wantHitched = true;
            gap = Vector3.Distance(kingpin.position, fifthWheel.position);
            joint.linearLimit = new SoftJointLimit { limit = gap };
            SetJoint(ConfigurableJointMotion.Limited, ConfigurableJointMotion.Limited);
            tractor.Trailer = this;
        }

        /// Turning left and right (angular Y) always stays free.
        void SetJoint(ConfigurableJointMotion linear, ConfigurableJointMotion tilt)
        {
            joint.xMotion = joint.yMotion = joint.zMotion = linear;
            joint.angularXMotion = joint.angularZMotion = tilt;
        }

        void MoveLegs(float target)
        {
            if (legDrop == target) return;
            legDrop = Mathf.MoveTowards(legDrop, target, legSpeed * Time.fixedDeltaTime);
            legs.localPosition = Vector3.down * legDrop;
            foreach (var c in legColliders) c.enabled = legDrop > 0f;
        }

        void OnGUI()
        {
            string text = null;
            if (wantHitched) { if (IsHitched && Stopped) text = "H: unhitch trailer"; }
            else if (CanHitch()) text = "H: hitch trailer";
            else if (tractor.Trailer == null)
            {
                // where the kingpin is, seen from the fifth wheel: back up and steer until both are near zero
                var to = tractor.transform.InverseTransformVector(kingpin.position - fifthWheel.position);
                // only the trailer roughly behind the cab, so the yard's trailers do not all talk at once
                if (to.magnitude < PromptDistance && Mathf.Abs(to.x) < PromptSide)
                    text = $"kingpin {-to.z:0.0} m behind, {Mathf.Abs(to.x):0.0} m to the {(to.x < 0f ? "left" : "right")}";
            }
            if (text != null) GUI.Label(new Rect(10, 32, 400, 22), text);
        }
    }
}
