using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// Turns the steering wheel and the needles of a truck. The needle for the fuel stays still until there is fuel.
    class Dashboard
    {
        const float SteeringRatio = 8;  // turns of the steering wheel for one of the front wheels
        const float Sweep = 260;        // degrees from the first mark of a dial to the last
        const float TopSpeedAt = 0.8f;  // of the dial. A truck that does 80 km/h has a dial up to 100
        const float ShiftAt = 0.9f;     // of the dial, where a gear runs out

        readonly Transform steering, speed, engine;
        readonly Quaternion steeringRest, speedRest, engineRest;

        public Dashboard(Transform truck)
        {
            Transform Find(string part) => truck.GetComponentsInChildren<Transform>().First(p => p.name.EndsWith(part));
            (steering, speed, engine) = (Find("_SteeringWheel"), Find("_Needle_Speed"), Find("_Needle_Engine"));
            (steeringRest, speedRest, engineRest) = (steering.localRotation, speed.localRotation, engine.localRotation);
        }

        /// The angle of the front wheels in degrees, and the other two as shares of the most they can be.
        public void Show(float steerAngle, float speedShare, float engineShare)
        {
            Turn(steering, steeringRest, steerAngle * SteeringRatio);
            Turn(speed, speedRest, Mathf.Min(speedShare * TopSpeedAt, 1) * Sweep);
            Turn(engine, engineRest, engineShare * ShiftAt * Sweep);
        }

        /// In all three models, up points at the driver.
        static void Turn(Transform part, Quaternion rest, float angle) => part.localRotation = rest * Quaternion.AngleAxis(angle, Vector3.up);
    }
}
