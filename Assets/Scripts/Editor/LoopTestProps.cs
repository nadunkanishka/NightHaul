using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Puts guardrails, signs, reflector posts and utility poles beside the road of the LoopTest scene, and a row of loads in the yard.
    /// A place is a point of the road, about 2 metres apart in driving order, and the metres to its right. Less than 0 is to its left.
    static class LoopTestProps
    {
        const float SignSide = 5.8f, PostSide = 5, RailSide = -5.5f, PoleSide = -7.5f;
        const int RailFrom = 205, RailTo = 236, BentPiece = 9; // around the outside of the bend on top of the hill
        const int PolesFrom = 399, Poles = 3;                  // along the straight dirt road, which is flat
        const float PoleStep = 30;                             // metres, the length of the wires

        static readonly (string name, int point, float side)[] Signs =
        {
            ("Sign_BendRight", 17, SignSide), ("Sign_Hill", 128, SignSide), ("Sign_BendRight", 195, SignSide),
            ("Sign_Slippery", 325, SignSide), ("Sign_Deer", 408, SignSide), ("Sign_BendLeft", 425, SignSide), ("Sign_Danger", 528, SignSide),
            // on the outside of the slippery bends
            ("Sign_ChevronRight", 352, -SignSide), ("Sign_ChevronRight", 357, -SignSide), ("Sign_ChevronRight", 362, -SignSide), ("Sign_ChevronRight", 367, -SignSide),
            ("Sign_ChevronLeft", 452, SignSide), ("Sign_ChevronLeft", 457, SignSide), ("Sign_ChevronLeft", 462, SignSide), ("Sign_ChevronLeft", 467, SignSide),
        };

        public static void Place(Road road)
        {
            var parent = new GameObject("Roadside").transform;
            foreach (var (name, point, side) in Signs)
            {
                var place = Beside(road, point, side);
                Add(parent, name, place, Quaternion.LookRotation(Flat(road.At(point - 12).position - place))); // it faces the driver who comes closer
            }
            for (var point = 20; point < 80; point += 10)
                foreach (var side in new[] { -PostSide, PostSide })
                    Add(parent, point == 50 && side > 0 ? "ReflectorPost_Leaning" : "ReflectorPost", Beside(road, point, side),
                        Quaternion.LookRotation(Flat(road.At(point).forward) * -Mathf.Sign(side))); // red to the drivers on its own side
            LayRail(road, parent);
            PutPoles(road, parent);
        }

        // The loads stand here from left to right. The cracked eggs have no prefab yet, so nothing moves them
        static readonly string[] Loads =
        {
            "Prefabs/Cargo/Cargo_Duck.prefab", "Prefabs/Cargo/Cargo_MilkCarton.prefab", "Prefabs/Cargo/Cargo_MilkBottle.prefab",
            "Prefabs/Cargo/Cargo_EggWhite.prefab", "Prefabs/Cargo/Cargo_EggBrown.prefab", "Models/Cargo/Cargo_EggWhiteCracked.fbx", "Models/Cargo/Cargo_EggBrownCracked.fbx",
            "Prefabs/Cargo/Cargo_LogPine.prefab", "Prefabs/Cargo/Cargo_LogBirch.prefab", "Prefabs/Cargo/Cargo_LogOak.prefab",
            "Prefabs/Cargo/Cargo_LogDead.prefab", "Prefabs/Cargo/Cargo_LogMossy.prefab", "Prefabs/Cargo/Cargo_LogPeeled.prefab",
        };

        public static void PlaceLoads(Rect yard)
        {
            var parent = new GameObject("Loads").transform;
            var x = yard.xMin + 10;
            foreach (var path in Loads)
            {
                var load = ((GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/" + path), parent)).transform;
                var size = new Bounds(Vector3.zero, Vector3.zero);
                foreach (var part in load.GetComponentsInChildren<Renderer>()) size.Encapsulate(part.bounds);
                load.position = OnGround(new Vector3(x - size.min.x, 0, yard.yMin + 8)) - Vector3.up * size.min.y;
                x += size.size.x + 1.5f;
            }
        }

        static void LayRail(Road road, Transform parent)
        {
            var (place, at) = (Beside(road, RailFrom, RailSide), (float)RailFrom);
            for (var piece = 0; ; piece++)
            {
                var last = at > RailTo;
                var name = piece == 0 ? "EndLeft" : last ? "EndRight" : piece == BentPiece ? "Bent" : "Straight";
                var length = piece == 0 || last ? 2 : 4;
                while (Vector3.Distance(Beside(road, at, RailSide), place) < length) at += 0.05f;
                var along = (Beside(road, at, RailSide) - place).normalized;
                var front = Vector3.Cross(Vector3.up, along);
                var rail = Add(parent, "Guardrail_" + name, place, Quaternion.LookRotation(front, Vector3.Cross(along, front)));
                if (last) return;
                place = rail.Find("End").position;
            }
        }

        static void PutPoles(Road road, Transform parent)
        {
            var ahead = Flat(road.At(PolesFrom).forward);
            var turn = Quaternion.LookRotation(-ahead);
            var places = Enumerable.Range(0, Poles + 1).Select(i => OnGround(Beside(road, PolesFrom, PoleSide) + ahead * PoleStep * i)).ToArray();
            var low = places.Take(Poles).Min(p => p.y); // the wires only fit between poles of the same height
            for (var i = 0; i < Poles; i++)
            {
                places[i].y = low;
                Add(parent, i == 1 ? "UtilityPole_Transformer" : "UtilityPole", places[i], turn);
                if (i > 0) Add(parent, "UtilityWires", places[i], turn); // back to the pole before
            }
            Add(parent, "UtilityPole_Leaning", places[Poles], turn); // the last one lost its wires
        }

        static Transform Add(Transform parent, string name, Vector3 place, Quaternion turn)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Models/Roadside/Prop_{name}.fbx");
            var prop = ((GameObject)PrefabUtility.InstantiatePrefab(model, parent)).transform;
            prop.SetPositionAndRotation(place, turn);
            return prop;
        }

        static Vector3 Beside(Road road, float point, float side)
        {
            var from = road.At((int)point);
            var to = road.At((int)point + 1);
            return OnGround(Vector3.Lerp(from.position + from.right * side, to.position + to.right * side, point % 1));
        }

        public static Vector3 OnGround(Vector3 place)
        {
            place.y = Physics.RaycastAll(place + Vector3.up * 50, Vector3.down, 100).Where(h => h.collider.GetComponent<Ground>()).Max(h => h.point.y);
            return place;
        }

        static Vector3 Flat(Vector3 direction) => Vector3.ProjectOnPlane(direction, Vector3.up).normalized;
    }
}
