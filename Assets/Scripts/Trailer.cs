using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// A trailer with its brakes, support legs and ramps, and the joint that holds it to a semi.
    [RequireComponent(typeof(Rigidbody))]
    public class Trailer : MonoBehaviour
    {
        const float Reach = 0.5f;            // metres between the pin and the hitch
        const float MaxAngle = 15;           // degrees between the truck and the trailer
        const float LegDrop = 0.38f;         // metres
        const float LegSpeed = 0.25f;        // m/s
        const float PullSpeed = 0.5f;        // m/s
        const float ParkedBrake = 5;         // m/s²
        const float RampAngle = 112;         // degrees from upright to the ground
        const float RampSpeed = 60;          // degrees per second
        const float RampReach = 9;           // metres from the hinges, enough to close them from the deck
        const float RampLength = 2.7f;       // metres behind the hinges that must be free

        /// The semi that pulls it, or null.
        public Truck Truck { get; private set; }
        public Rigidbody Body { get; private set; }
        /// The point that goes into the hitch of a semi.
        public Transform Pin { get; private set; }
        /// How hard the driver brakes, in m/s².
        public float Braking { get; set; }
        /// The ramps are down, or on their way down.
        public bool RampsDown { get; private set; }
        /// It is still being locked, its legs are moving or its ramps are not up. The truck waits for this.
        public bool Busy => Truck && (rampAngle > 0 || parking || joint.xMotion != ConfigurableJointMotion.Locked || !LegsAt(0));

        Wheel[] wheels;
        Transform legs;
        Transform[] ramps; // most trailers have none
        float rampAngle;
        Vector3 legsUp;
        ConfigurableJoint joint;
        float hitchedLoad, parkedLoad; // kg on each wheel. The hitch or the legs carry the rest
        bool parking;

        void Awake()
        {
            Body = GetComponent<Rigidbody>();
            var parts = GetComponentsInChildren<Transform>();
            Pin = parts.First(p => p.name == "Trailer_Hitch");
            legs = parts.First(p => p.name.EndsWith("_Legs"));
            legsUp = legs.localPosition;
            ramps = parts.Where(p => p.name.StartsWith("SM_") && p.name.Contains("_Ramp_")).ToArray();

            var colliders = GetComponentsInChildren<WheelCollider>();
            var axles = colliders.Average(w => w.transform.localPosition.z);
            float WheelLoad(float support) => Body.mass * (Body.centerOfMass.z - support) / (axles - support) / colliders.Length;
            hitchedLoad = WheelLoad(Pin.localPosition.z);
            parkedLoad = WheelLoad(legs.localPosition.z);
            wheels = Wheel.FindAll(this, hitchedLoad);
            DropLegs();
        }

        void FixedUpdate() => Step();

        /// One physics step. Tests that step the physics themselves call this.
        public void Step()
        {
            var brake = Body.mass * (Truck ? Braking : ParkedBrake) / wheels.Length;
            foreach (var wheel in wheels)
            {
                wheel.Brake(brake);
                wheel.Collider.motorTorque = 0.001f; // at 0 Unity holds the wheels of a standing trailer, and no truck can pull it away
                wheel.Collider.sprungMass = Truck ? hitchedLoad : parkedLoad; // Unity shares the weight out evenly again when a part moves
            }
            MoveRamps();
            if (!Truck) return;

            legs.localPosition = Vector3.MoveTowards(legs.localPosition, legsUp + Vector3.down * (parking ? LegDrop : 0), LegSpeed * Time.fixedDeltaTime);
            if (parking && LegsAt(LegDrop)) Release();
            else if (joint.xMotion == ConfigurableJointMotion.Limited)
            {
                // Pull the pin in gently, then lock it
                var gap = joint.linearLimit.limit - PullSpeed * Time.fixedDeltaTime;
                if (gap > 0.005f) joint.linearLimit = new SoftJointLimit { limit = gap };
                else SetMotion(ConfigurableJointMotion.Locked);
            }
        }

        void MoveRamps()
        {
            var angle = Mathf.MoveTowards(rampAngle, RampsDown ? RampAngle : 0, RampSpeed * Time.fixedDeltaTime);
            if (angle == rampAngle) return;
            rampAngle = angle;
            foreach (var ramp in ramps) ramp.localRotation = Quaternion.Euler(-angle, 0, 0);
        }

        /// It has ramps and stands still. A truck that pulls it can always reach them, any other vehicle only from close by.
        public bool RampsReachable(Truck truck) => ramps.Length > 0 && Body.linearVelocity.magnitude < 0.5f
            && (Truck == truck || !truck.Trailer && Vector3.Distance(truck.transform.position, Hinges) < RampReach);

        Vector3 Hinges => ramps.Aggregate(Vector3.zero, (sum, ramp) => sum + ramp.position) / ramps.Length;

        /// Opens or closes the ramps, unless something stands on them or where they come down.
        public void ToggleRamps()
        {
            if (RampsFree) RampsDown = !RampsDown;
        }

        public bool RampsFree => Physics.OverlapBox(Hinges - transform.forward * (RampLength / 2), new Vector3(1.25f, 1.5f, RampLength / 2), transform.rotation)
            .All(c => !c.attachedRigidbody || c.attachedRigidbody == Body);

        /// The truck stands still, close enough and straight enough in front of it.
        public bool CanHitch(Truck truck) => !Truck && truck.Hitch && !truck.Trailer && truck.IsStanding
            && Vector3.Distance(truck.Hitch.position, Pin.position) < Reach
            && Vector3.Angle(truck.transform.forward, transform.forward) < MaxAngle;

        public void Hitch(Truck truck)
        {
            if (!CanHitch(truck)) return;
            var gap = Vector3.Distance(truck.Hitch.position, Pin.position);
            var (place, turn) = (Body.position, Body.rotation);
            Body.rotation = truck.Body.rotation; // the joint takes the pose it starts in as straight
            joint = gameObject.AddComponent<ConfigurableJoint>();
            joint.axis = Vector3.up;             // X of the joint is the turn, Y the tilt over a hill, Z the lean
            joint.secondaryAxis = Vector3.right;
            joint.autoConfigureConnectedAnchor = false;
            joint.anchor = transform.InverseTransformPoint(Pin.position);
            joint.connectedBody = truck.Body;
            joint.connectedAnchor = truck.transform.InverseTransformPoint(truck.Hitch.position);
            joint.linearLimit = new SoftJointLimit { limit = gap };
            SetMotion(ConfigurableJointMotion.Limited);
            joint.angularXMotion = joint.angularYMotion = joint.angularZMotion = ConfigurableJointMotion.Limited;
            joint.lowAngularXLimit = new SoftJointLimit { limit = -85 }; // the model checks turn it this far without touching the cab
            joint.highAngularXLimit = new SoftJointLimit { limit = 85 };
            joint.angularYLimit = new SoftJointLimit { limit = 15 };
            joint.angularZLimit = new SoftJointLimit { limit = 3 };
            (Body.position, Body.rotation) = (place, turn);

            Truck = truck;
            truck.Trailer = this;
            Body.WakeUp();
        }

        /// Puts it straight behind its truck, which goes to this place. The pin stays in the hitch.
        public void PlaceBehind(Pose truck)
        {
            var hitch = Truck.transform.InverseTransformPoint(Truck.Hitch.position);
            var pin = transform.InverseTransformPoint(Pin.position);
            Body.Place(new Pose(truck.position + truck.rotation * (hitch - pin), truck.rotation));
        }

        /// Lowers the legs, and then lets go of the truck. Only when it stands still.
        public void Unhitch()
        {
            if (Truck && Truck.IsStanding && !Busy) parking = true;
        }

        /// Lets go at once and drops the legs. For putting a trailer back at its start.
        public void DropLegs()
        {
            legs.localPosition = legsUp + Vector3.down * LegDrop;
            if (Truck) Release();
        }

        void Release()
        {
            SetMotion(ConfigurableJointMotion.Free); // Destroy waits until the end of the frame
            joint.angularXMotion = joint.angularYMotion = joint.angularZMotion = ConfigurableJointMotion.Free;
            Destroy(joint);
            Truck.Trailer = null;
            Truck = null;
            parking = false;
        }

        void SetMotion(ConfigurableJointMotion motion) => joint.xMotion = joint.yMotion = joint.zMotion = motion;

        bool LegsAt(float drop) => Mathf.Abs(legsUp.y - legs.localPosition.y - drop) < 0.001f;

        void Update()
        {
            foreach (var wheel in wheels) wheel.Show();
        }
    }
}
