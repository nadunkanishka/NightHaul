using UnityEngine;

namespace NightHaul.Truck
{
    /// <summary>
    /// Trailer wheels: brake together with the tractor and keep the wheel
    /// meshes on their colliders. The hitch itself is a ConfigurableJoint.
    /// </summary>
    public class Trailer : MonoBehaviour
    {
        public TruckController tractor;
        public TruckWheel[] wheels;

        void Awake()
        {
            foreach (var w in wheels) w.Init();
            if (tractor != null) tractor.Trailer = this;
        }

        void Update()
        {
            foreach (var w in wheels) w.SyncMesh();
        }

        void FixedUpdate()
        {
            float brake = tractor != null ? tractor.BrakeTorque : 0f;
            foreach (var w in wheels)
            {
                w.UpdateGrip();
                w.collider.brakeTorque = brake;
                // with zero torque on every wheel PhysX parks the trailer with sticky friction; a tiny torque keeps it rolling
                w.collider.motorTorque = 0.0001f;
            }
        }
    }
}
