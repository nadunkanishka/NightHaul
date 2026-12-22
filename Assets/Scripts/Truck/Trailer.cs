using UnityEngine;

namespace NightHaul.Truck
{
    /// <summary>
    /// Trailer wheels: brake together with the tractor and keep the wheel
    /// meshes on their colliders. CoupleTo and Uncouple make and break the
    /// hitch (a ConfigurableJoint); a parked trailer stands on its landing legs.
    /// </summary>
    public class Trailer : MonoBehaviour
    {
        public TruckController tractor;
        public TruckWheel[] wheels;
        public float parkBrake = 8000f;   // Nm per wheel while unhitched

        public const float LegTravel = 0.30f;   // m the feet wind down to reach the ground (LEG_UP in build_truck.py)

        public bool Coupled => tractor != null;
        public Transform Kingpin { get; private set; }

        Transform[] feet;
        Vector3[] feetUp;

        void Awake()
        {
            Kingpin = transform.Find("Kingpin");
            feet = new[] { transform.Find("LandingFoot_L"), transform.Find("LandingFoot_R") };
            feetUp = new[] { feet[0].localPosition, feet[1].localPosition };
            foreach (var w in wheels) w.Init();
            if (tractor != null) tractor.Trailer = this;
            SetLegs(down: tractor == null);
        }

        void Update()
        {
            foreach (var w in wheels) w.SyncMesh();
        }

        void FixedUpdate()
        {
            float brake = tractor != null ? tractor.BrakeTorque : parkBrake;
            foreach (var w in wheels)
            {
                w.UpdateGrip();
                w.collider.brakeTorque = brake;
                // with zero torque on every wheel PhysX parks the trailer with sticky friction; a tiny torque keeps it rolling
                w.collider.motorTorque = 0.0001f;
            }
        }

        /// Puts the Kingpin on the cab's FifthWheel and joins them:
        /// free to swing left and right, a little pitch, almost no roll.
        public void CoupleTo(TruckController cab)
        {
            var fifthWheel = cab.transform.Find("FifthWheel");
            if (Kingpin == null) Kingpin = transform.Find("Kingpin");   // called from the editor, before Awake
            var body = GetComponent<Rigidbody>();
            var move = fifthWheel.position - Kingpin.position;
            transform.position += move;
            body.position += move;
            Physics.SyncTransforms();

            var joint = gameObject.AddComponent<ConfigurableJoint>();
            joint.connectedBody = cab.GetComponent<Rigidbody>();
            joint.autoConfigureConnectedAnchor = false;
            joint.anchor = transform.InverseTransformPoint(Kingpin.position);
            joint.connectedAnchor = cab.transform.InverseTransformPoint(fifthWheel.position);
            joint.xMotion = joint.yMotion = joint.zMotion = ConfigurableJointMotion.Locked;
            joint.angularYMotion = ConfigurableJointMotion.Free;
            joint.angularXMotion = ConfigurableJointMotion.Limited;
            joint.angularZMotion = ConfigurableJointMotion.Limited;
            joint.lowAngularXLimit = new SoftJointLimit { limit = -15f };
            joint.highAngularXLimit = new SoftJointLimit { limit = 15f };
            joint.angularZLimit = new SoftJointLimit { limit = 3f };
            joint.enableCollision = true;   // a jackknife hits the back of the cab

            tractor = cab;
            cab.Trailer = this;
            if (feet != null) SetLegs(down: false);
        }

        /// Winds the legs down and lets go of the cab.
        public void Uncouple()
        {
            if (tractor == null) return;
            SetLegs(down: true);
            Destroy(GetComponent<ConfigurableJoint>());
            tractor.Trailer = null;
            tractor = null;
        }

        void SetLegs(bool down)
        {
            for (int i = 0; i < feet.Length; i++)
                feet[i].localPosition = feetUp[i] + (down ? Vector3.down * LegTravel : Vector3.zero);
        }
    }
}
