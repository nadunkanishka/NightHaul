using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// The middle line of a road that runs in a loop.
    public class Road : MonoBehaviour
    {
        [SerializeField, Tooltip("In driving order, evenly spaced")] Vector3[] points;

        public Vector3[] Points { get => points; set => points = value; }

        /// The number of the point closest to a place.
        public int Nearest(Vector3 place) =>
            Enumerable.Range(0, points.Length).OrderBy(i => (points[i] - place).sqrMagnitude).First();

        /// A point of the road, looking along it. The numbers go around and around.
        public Pose At(int number)
        {
            var place = Point(number);
            return new Pose(place, Quaternion.LookRotation(Point(number + 1) - Point(number - 1)));
        }

        Vector3 Point(int number) => points[(number % points.Length + points.Length) % points.Length];
    }
}
