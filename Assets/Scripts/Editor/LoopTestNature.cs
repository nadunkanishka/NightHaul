using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Puts a forest along the roads of the LoopTest scene, with every nature model in it a few times. It is the same forest each time.
    static class LoopTestNature
    {
        const int OfEach = 4;
        const float Nearest = 10, Furthest = 32; // metres from the middle of the road
        const float Apart = 2.5f, FromProps = 4, FromYard = 6, FromEdge = 45; // metres. The ground rises at the edge

        public static void Place(Vector3[] roads, Rect yard, Rect ground)
        {
            var random = new System.Random(3);
            float Between(float from, float to) => Mathf.Lerp(from, to, (float)random.NextDouble());
            var parent = new GameObject("Nature").transform;
            var props = GameObject.Find("Roadside").GetComponentsInChildren<Renderer>().Select(p => p.bounds).ToArray();
            var taken = new List<Vector2>();

            bool IsFree(Vector2 spot) =>
                spot.x > ground.xMin + FromEdge && spot.x < ground.xMax - FromEdge && spot.y > ground.yMin + FromEdge && spot.y < ground.yMax - FromEdge
                && !(spot.x > yard.xMin - FromYard && spot.x < yard.xMax + FromYard && spot.y > yard.yMin - FromYard && spot.y < yard.yMax + FromYard)
                && roads.All(p => Vector2.Distance(spot, new Vector2(p.x, p.z)) > Nearest)
                && taken.All(t => Vector2.Distance(spot, t) > Apart)
                && props.All(p => Vector2.Distance(spot, new Vector2(Mathf.Clamp(spot.x, p.min.x, p.max.x), Mathf.Clamp(spot.y, p.min.z, p.max.z))) > FromProps);

            foreach (var path in Directory.GetFiles("Assets/Models/Nature", "*.fbx").OrderBy(p => p, System.StringComparer.Ordinal))
            {
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                for (var i = 0; i < OfEach; i++)
                {
                    Vector2 spot;
                    do
                    {
                        var from = roads[random.Next(roads.Length)];
                        var way = Between(0, 2 * Mathf.PI);
                        spot = new Vector2(from.x, from.z) + new Vector2(Mathf.Cos(way), Mathf.Sin(way)) * Between(Nearest, Furthest);
                    } while (!IsFree(spot));
                    taken.Add(spot);
                    var plant = ((GameObject)PrefabUtility.InstantiatePrefab(model, parent)).transform;
                    plant.SetPositionAndRotation(LoopTestProps.OnGround(new Vector3(spot.x, 0, spot.y)), Quaternion.Euler(0, Between(0, 360), 0));
                }
            }
        }
    }
}
