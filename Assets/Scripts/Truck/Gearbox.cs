using UnityEngine;

namespace NightHaul.Truck
{
    /// <summary>
    /// Automatic gearbox. Gear -1 is reverse, 1..n are forward gears.
    /// Holding brake while stopped selects reverse; holding throttle while
    /// stopped selects first gear again.
    /// </summary>
    public class Gearbox
    {
        public const float StopSpeed = 0.5f;   // m/s, below this the truck counts as stopped
        const float Pressed = 0.1f;

        public readonly float[] ratios;
        public readonly float reverseRatio;
        public readonly float finalDrive;
        public float upshiftRpm = 1800f;
        public float downshiftRpm = 1100f;
        public float shiftDelay = 1f;   // s between shifts, like a real truck box, so it can't hunt

        float sinceShift = float.MaxValue;

        public int Gear { get; private set; } = 1;
        public bool InReverse => Gear < 0;
        public float TotalRatio => (InReverse ? reverseRatio : ratios[Gear - 1]) * finalDrive;

        public Gearbox(float[] ratios, float reverseRatio, float finalDrive)
        {
            this.ratios = ratios;
            this.reverseRatio = reverseRatio;
            this.finalDrive = finalDrive;
        }

        /// <param name="forwardSpeed">Signed speed along the truck's forward axis, m/s.</param>
        /// <param name="engineRpm">Engine rpm in the current gear, from road speed so wheelspin can't trigger shifts.</param>
        /// <param name="deltaTime">Time since the last call, s.</param>
        public void Update(float forwardSpeed, float throttle, float brake, float engineRpm, float deltaTime = 1f)
        {
            sinceShift += deltaTime;
            if (Mathf.Abs(forwardSpeed) < StopSpeed)
            {
                if (!InReverse && brake > Pressed && throttle < Pressed) Gear = -1;
                else if (InReverse && throttle > Pressed && brake < Pressed) Gear = 1;
            }
            if (InReverse) return;

            if (sinceShift < shiftDelay) return;
            int before = Gear;
            if (engineRpm > upshiftRpm && Gear < ratios.Length) Gear++;
            else if (engineRpm < downshiftRpm && Gear > 1) Gear--;
            if (Gear != before) sinceShift = 0f;
        }

        /// <summary>
        /// Maps the pedals to (drive, brake). In reverse the brake pedal
        /// drives backwards and the throttle pedal brakes.
        /// </summary>
        public (float drive, float brake) Pedals(float throttle, float brake)
        {
            return InReverse ? (brake, throttle) : (throttle, brake);
        }
    }
}
