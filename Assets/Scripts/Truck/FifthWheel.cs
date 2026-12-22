using UnityEngine;
using UnityEngine.InputSystem;

namespace NightHaul.Truck
{
    /// <summary>
    /// Hitching: back the cab's fifth wheel under a parked trailer's kingpin
    /// and press Hitch. Press it again while stopped to drop the trailer.
    /// </summary>
    [RequireComponent(typeof(TruckController))]
    public class FifthWheel : MonoBehaviour
    {
        public float reach = 0.8f;          // m, kingpin to fifth wheel, measured flat
        public float heightGap = 0.35f;     // m, kingpin to fifth wheel, up or down
        public float maxAngle = 45f;        // deg between cab and trailer
        public float dropSpeed = 1f;        // m/s, slower than this to drop a trailer

        TruckController truck;
        Transform plate;
        InputAction hitchAction;

        /// The parked trailer close enough to hitch, if any.
        public Trailer InReach { get; private set; }

        void Awake()
        {
            truck = GetComponent<TruckController>();
            plate = transform.Find("FifthWheel");
            hitchAction = InputSystem.actions.FindAction("Truck/Hitch", true);
        }

        void Update()
        {
            InReach = truck.Trailer == null ? FindInReach() : null;
            if (!hitchAction.WasPressedThisFrame()) return;
            if (truck.Trailer != null)
            {
                if (Mathf.Abs(truck.ForwardSpeed) < dropSpeed) truck.Trailer.Uncouple();
            }
            else if (InReach != null) InReach.CoupleTo(truck);
        }

        Trailer FindInReach()
        {
            Trailer best = null;
            float bestDistance = reach;
            foreach (var t in FindObjectsByType<Trailer>(FindObjectsSortMode.None))
            {
                if (t.Coupled || t.Kingpin == null) continue;
                var gap = t.Kingpin.position - plate.position;
                float flat = new Vector2(gap.x, gap.z).magnitude;
                if (flat > bestDistance || Mathf.Abs(gap.y) > heightGap) continue;
                if (Vector3.Angle(Flat(t.transform.forward), Flat(transform.forward)) > maxAngle) continue;
                best = t;
                bestDistance = flat;
            }
            return best;
        }

        static Vector3 Flat(Vector3 v) => Vector3.ProjectOnPlane(v, Vector3.up);

        void OnGUI()
        {
            string hint = truck.Trailer != null ? "H: drop trailer (stopped)"
                : InReach != null ? $"H: hitch {InReach.name}"
                : "Back the fifth wheel under a trailer's nose to hitch";
            GUI.Label(new Rect(10, 30, 400, 22), hint);
        }
    }
}
