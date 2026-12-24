using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using NightHaul.Road;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace NightHaul.EditorTools
{
    /// <summary>
    /// Builds the DriveLoop scene: road tiles snapped into a 1.4 km loop with one
    /// hill and a mud patch, on a Terrain lined with guardrails, rocks and trees.
    /// Safe to run again: it overwrites the scene, its prefabs and its terrain.
    /// Needs the rig prefabs from DriveTestBuilder.
    /// Batch: Unity -batchmode -quit -projectPath . -executeMethod NightHaul.EditorTools.DriveLoopBuilder.Build
    /// </summary>
    public static class DriveLoopBuilder
    {
        const string ScenePath = "Assets/Scenes/DriveLoop.unity";
        const string TerrainPath = "Assets/Terrain/DriveLoop.asset";
        const string GrassPath = "Assets/Terrain/Grass.terrainlayer";
        const string MudPath = "Assets/Art/Materials/Mud.physicMaterial";
        const string TerrainMaterialPath = "Packages/com.unity.render-pipelines.universal/Runtime/Materials/TerrainLit.mat";
        const float MudGrip = 0.4f;   // share of normal tyre grip

        // Half the loop: S straight, a number is a straight climbing at that many degrees,
        // l/r 15 degree curves, L/R 45 degree curves. It turns 180 degrees in total, so
        // driving it twice always closes; the second time the climb runs downhill.
        const string Half = "S S S 2 4 6 8 8 6 4 2 S r r S l l l S R S L L S S l l l L l l S S";
        // second half, just after the hill: mud, with a blend tile each side.
        // Other shapes there need their blend tile added to BLENDS in build_roads.py
        const int BlendIn = 11, BlendOut = 16;

        const float RailOffset = 4.6f;    // m from the centre line, on the verge
        const float Cell = 4f;            // m between centre-line points used for the terrain
        const float Low = -10f, High = 50f;   // terrain height range, m

        static Vector3[] line;   // centre line of the whole loop, every Cell m

        // flat trailer yard on the inside of the start straight, in start-pose space
        const float YardNear = 4.6f, YardFar = 35.5f, YardBack = -30f, YardAhead = 40f, YardBlend = 8f;
        static Pose yardPose;

        [MenuItem("Night Haul/Build Drive Loop")]
        public static void Build()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
            var tiles = LayRoad();
            // on the second tile, so the trailer stands on road too
            var start = RoadTile.PoseAt(tiles[1], 0.5f);
            yardPose = new Pose(start.position, Quaternion.Euler(0f, start.rotation.eulerAngles.y, 0f));
            line = tiles.SelectMany(t =>
            {
                int n = Mathf.RoundToInt(RoadTile.Length(t) / Cell);
                return Enumerable.Range(0, n).Select(i => RoadTile.PoseAt(t, i / (float)n).position);
            }).ToArray();

            var terrain = BuildTerrain();
            AddGuardrails(tiles);
            var random = new System.Random(7);
            Scatter("Rocks", terrain, random, 220, 6.5f, 16f, 2f, false,
                "Prop_Rock_A", "Prop_Rock_A", "Prop_Rock_Small", "Prop_Rock_Small", "Prop_Rock_Slab", "Prop_Boulder_Large", "Prop_Boulder_Mossy");
            Scatter("Trees", terrain, random, 1400, 8f, 50f, 3f, true,
                "Prop_Spruce_A", "Prop_Spruce_A", "Prop_Spruce_A", "Prop_Spruce_B", "Prop_Spruce_B", "Prop_Pine_Tall", "Prop_Pine_Tall", "Prop_Pine_Tall", "Prop_DeadTree", "Prop_Oak_Medium");
            Scatter("Wood", terrain, random, 90, 7.5f, 25f, 6f, true,
                "Prop_Stump", "Prop_Stump", "Prop_Log_Broken", "Prop_Log_Hollow");
            // no colliders on these, so they may grow right up to the verge
            Scatter("Bushes", terrain, random, 450, 6f, 22f, 1.5f, true,
                "Prop_Bush_A", "Prop_Bush_B", "Prop_Bush_B", "Prop_Fern", "Prop_Fern", "Prop_Fern");
            Scatter("Grass", terrain, random, 1500, 4.4f, 10f, 0.7f, false,
                "Prop_GrassTuft", "Prop_GrassTuft", "Prop_GrassTuft", "Prop_GrassTuft", "Prop_GrassTuft", "Prop_Fern");

            var cab = DriveTestBuilder.SpawnRig(
                AssetDatabase.LoadAssetAtPath<GameObject>(DriveTestBuilder.PrefabPath),
                AssetDatabase.LoadAssetAtPath<GameObject>(DriveTestBuilder.TrailerPrefabPath),
                start.position + Vector3.up * 0.3f, start.rotation);
            // the yard is at verge height, 0.2 m under the road
            DriveTestBuilder.ParkYard(cab, yardPose.position + yardPose.rotation * new Vector3(-(YardNear + 6f), -0.1f, 0f), yardPose.rotation);

            AssetDatabase.SaveAssets();   // the terrain heights
            DriveTestBuilder.SaveScene(scene, ScenePath);
            Debug.Log($"DriveLoopBuilder: done, {tiles.Sum(RoadTile.Length):0} m");
        }

        static Transform[] LayRoad()
        {
            var mud = new PhysicsMaterial { staticFriction = MudGrip, dynamicFriction = MudGrip };
            AssetDatabase.CreateAsset(mud, DriveTestBuilder.EnsureFolder(MudPath));

            var road = new GameObject("Road").transform;
            var prefabs = new Dictionary<string, GameObject>();
            var half = Half.Split(' ');
            var position = Vector3.zero;
            float yaw = 0f;
            for (int i = 0; i < half.Length * 2; i++)
            {
                string token = half[i % half.Length];
                int second = i - half.Length;   // index in the second half
                string type = second == BlendIn ? "GravelMud" : second == BlendOut ? "MudGravel" : second > BlendIn && second < BlendOut ? "Mud" : "Gravel";
                string shape = token switch
                {
                    "l" => "Curve15_L", "r" => "Curve15_R", "L" => "Curve45_L", "R" => "Curve45_R", _ => "Straight20",
                };
                float climb = float.TryParse(token, out float degrees) ? (second < 0 ? degrees : -degrees) : 0f;

                string name = $"Road_{type}_{shape}";
                if (!prefabs.TryGetValue(name, out var prefab))
                    prefabs[name] = prefab = MakePrefab(name, "Assets/Prefabs/Road", root =>
                    {
                        var surface = root.transform.Find("Road").gameObject;
                        var collider = surface.AddComponent<MeshCollider>();
                        collider.sharedMesh = surface.GetComponent<MeshFilter>().sharedMesh;
                        if (type == "Mud") collider.sharedMaterial = mud;
                    });
                var tile = Place(prefab, road, position, Quaternion.Euler(-climb, yaw, 0f)).transform;
                position = tile.Find("End").position;
                yaw += RoadTile.Turn(tile);
            }
            if (position.magnitude > 0.05f) throw new System.InvalidOperationException($"road does not close: ends at {position}");
            return road.Cast<Transform>().ToArray();
        }

        /// Ground that meets the road's grass verges and rolls into hills away from it.
        static Terrain BuildTerrain()
        {
            const int resolution = 1025;
            const float margin = 100f;
            var min = new Vector3(line.Min(p => p.x) - margin, Low, line.Min(p => p.z) - margin);
            var size = new Vector3(line.Max(p => p.x) + margin - min.x, High - Low, line.Max(p => p.z) + margin - min.z);

            var heights = new float[resolution, resolution];
            Parallel.For(0, resolution, row =>
            {
                for (int col = 0; col < resolution; col++)
                {
                    float x = min.x + size.x * col / (resolution - 1), z = min.z + size.z * row / (resolution - 1);
                    heights[row, col] = Mathf.Clamp01((GroundHeight(x, z) - Low) / size.y);
                }
            });

            var layer = new TerrainLayer
            {
                diffuseTexture = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/Roads/Grass_Albedo.png"),
                normalMapTexture = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/Roads/Grass_Normal.png"),
                tileSize = new Vector2(4f, 4f),   // same as the road tiles
            };
            AssetDatabase.CreateAsset(layer, DriveTestBuilder.EnsureFolder(GrassPath));

            var data = new TerrainData { heightmapResolution = resolution, size = size };
            AssetDatabase.CreateAsset(data, DriveTestBuilder.EnsureFolder(TerrainPath));
            data.terrainLayers = new[] { layer };
            data.SetHeights(0, 0, heights);

            var terrain = Terrain.CreateTerrainGameObject(data).GetComponent<Terrain>();
            terrain.transform.position = min;
            terrain.materialTemplate = AssetDatabase.LoadAssetAtPath<Material>(TerrainMaterialPath);
            terrain.heightmapPixelError = 1f;   // coarser distant ground pokes up through the road
            return terrain;
        }

        static float GroundHeight(float x, float z)
        {
            float distance = Nearest(x, z, out float road, out float around);
            // hidden under the road, up through the verge at about 4.5 m, then hills
            float verge = road + Mathf.Lerp(-0.6f, -0.2f, Mathf.InverseLerp(3.4f, 4.6f, distance));
            float hills = around + 14f * (Mathf.PerlinNoise(x / 70f + 100f, z / 70f + 100f) - 0.3f);
            float ground = Mathf.Lerp(verge, hills, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(7f, 50f, distance)));
            return Mathf.Lerp(ground, yardPose.position.y - 0.2f, InYard(x, z, YardBlend));
        }

        /// 1 inside the yard, fading to 0 over blend metres outside it; never on the road side.
        static float InYard(float x, float z, float blend)
        {
            var local = Quaternion.Inverse(yardPose.rotation) * (new Vector3(x, 0f, z) - new Vector3(yardPose.position.x, 0f, yardPose.position.z));
            float left = -local.x;   // the yard is on the left of the start
            if (left < YardNear) return 0f;
            float outside = Mathf.Max(left - YardFar, YardBack - local.z, local.z - YardAhead, 0f);
            return 1f - Mathf.SmoothStep(0f, 1f, outside / blend);
        }

        /// Flat distance to the centre line, the road height there, and the height
        /// of the road all around, nearer parts counting more.
        static float Nearest(float x, float z, out float height, out float around)
        {
            float best = float.MaxValue, sum = 0f, weights = 0f;
            height = 0f;
            for (int i = 0; i < line.Length; i++)
            {
                Vector3 a = line[i], b = line[(i + 1) % line.Length];
                float dx = b.x - a.x, dz = b.z - a.z;
                float t = Mathf.Clamp01(((x - a.x) * dx + (z - a.z) * dz) / (dx * dx + dz * dz));
                float ex = a.x + dx * t - x, ez = a.z + dz * t - z;
                float d2 = ex * ex + ez * ez, y = a.y + (b.y - a.y) * t;
                if (d2 < best) { best = d2; height = y; }
                float w = 1f / (d2 * d2 + 1f);
                sum += w * y;
                weights += w;
            }
            around = sum / weights;
            return Mathf.Sqrt(best);
        }

        /// Rails on the outside of the hill and of every sharp curve.
        static void AddGuardrails(Transform[] tiles)
        {
            var parent = new GameObject("Guardrails").transform;
            var prefab = MakeProp("Prop_Guardrail4");
            foreach (var tile in tiles)
            {
                float turn = RoadTile.Turn(tile);
                bool sloped = Mathf.Abs(tile.forward.y) > 0.01f;
                if (!sloped && Mathf.Abs(turn) < 40f) continue;
                float side = turn > 0f ? -1f : 1f;   // the loop runs anticlockwise: its outside is on the right

                Vector3 Edge(float t)
                {
                    var pose = RoadTile.PoseAt(tile, t);
                    return pose.position + pose.rotation * new Vector3(side * RailOffset, -0.2f, 0f);
                }
                float length = RoadTile.Length(tile) + Mathf.Abs(turn) * Mathf.Deg2Rad * RailOffset;
                int n = Mathf.CeilToInt(length / 4f - 0.01f);
                for (int i = 0; i < n; i++)
                {
                    Vector3 from = Edge(i / (float)n), to = Edge((i + 1) / (float)n);
                    if (side < 0f) (from, to) = (to, from);   // the beam faces the model's left
                    Place(prefab, parent, from, Quaternion.LookRotation(to - from));
                }
            }
        }

        /// Random props between two distances from the road, none closer together than spacing.
        /// Clumped props share the same thickets and leave clearings between them.
        static void Scatter(string group, Terrain terrain, System.Random random, int count, float near, float far, float spacing, bool clumped, params string[] names)
        {
            var parent = new GameObject(group).transform;
            var prefabs = names.Distinct().ToDictionary(n => n, MakeProp);
            var placed = new List<Vector2>();
            float Range(float a, float b) => a + (b - a) * (float)random.NextDouble();
            for (int tries = 0; placed.Count < count && tries < count * 30; tries++)
            {
                var from = line[random.Next(line.Length)];
                var at = new Vector2(from.x + Range(-far, far), from.z + Range(-far, far));
                float distance = Nearest(at.x, at.y, out _, out _);
                if (distance < near || distance > far || InYard(at.x, at.y, 4f) > 0f || placed.Any(p => (p - at).sqrMagnitude < spacing * spacing)) continue;
                if (clumped && Mathf.PerlinNoise(at.x / 16f + 300f, at.y / 16f + 300f) < Range(0.3f, 0.6f)) continue;
                placed.Add(at);
                var position = new Vector3(at.x, 0f, at.y);
                position.y = terrain.SampleHeight(position) + terrain.transform.position.y;
                var prop = Place(prefabs[names[random.Next(names.Length)]], parent, position, Quaternion.Euler(0f, Range(0f, 360f), 0f));
                prop.transform.localScale = Vector3.one * Range(0.85f, 1.2f);
            }
        }

        static GameObject MakeProp(string name) =>
            MakePrefab(name, "Assets/Prefabs/Props", root => DriveTestBuilder.AddColliders(root));

        static GameObject MakePrefab(string name, string folder, System.Action<GameObject> setUp)
        {
            var root = Place(AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{name}.fbx"), null, Vector3.zero, Quaternion.identity);
            setUp(root);
            var prefab = PrefabUtility.SaveAsPrefabAsset(root, DriveTestBuilder.EnsureFolder($"{folder}/{name}.prefab"));
            Object.DestroyImmediate(root);
            return prefab;
        }

        static GameObject Place(GameObject prefab, Transform parent, Vector3 position, Quaternion rotation)
        {
            var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            instance.transform.SetPositionAndRotation(position, rotation);
            return instance;
        }
    }
}
