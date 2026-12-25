using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace NightHaul
{
    /// Builds the LoopTest scene: the trucks and trailers of DriveTest in a yard, beside a road that loops over a hill and through mud.
    /// It makes the whole scene again, so changes made by hand in Unity are lost.
    static class LoopTestBuilder
    {
        // The road goes through these points, in metres
        static readonly Vector2[] Bends =
        {
            new(0, 0), new(0, 88), new(0, 175), new(35, 244), new(106, 269), new(175, 238), new(200, 175), new(256, 131), new(312, 75),
            new(319, 0), new(312, -75), new(269, -138), new(200, -144), new(144, -106), new(88, -125), new(31, -131), new(2, -81),
        };
        const float Spacing = 2;                                      // metres between the points of the road
        const float HalfWidth = 4.5f;
        const float HillMiddle = 630, HillReach = 170, HillTop = 12;  // metres along the road, and up
        const float MudStart = 1035, MudEnd = 1070;
        const float YardTurn = 90, YardX = -40;                       // where the middle of DriveTest goes
        static readonly Rect Yard = new(-74, -30, 74, 60);
        static readonly Vector3 Corner = new(-130, -10, -220);        // of the terrain
        const float Size = 560, Height = 60;
        const int Cells = 512;
        const string Folder = "Assets/Terrain";

        [MenuItem("Night Haul/Build LoopTest scene")]
        static void Build()
        {
            var scene = EditorSceneManager.OpenScene("Assets/Scenes/DriveTest.unity");
            var turn = Quaternion.Euler(0, YardTurn, 0);
            foreach (var thing in scene.GetRootGameObjects())
            {
                if (thing.name == "Ground") Object.DestroyImmediate(thing);
                else if (thing.GetComponent<Rigidbody>())
                    thing.transform.SetPositionAndRotation(turn * thing.transform.position + Vector3.right * YardX, turn * thing.transform.rotation);
            }

            var points = MakeRoad();
            new GameObject("Road").AddComponent<Road>().Points = points;
            Directory.CreateDirectory(Folder);
            var data = MakeTerrain(points);
            var ground = Terrain.CreateTerrainGameObject(data);
            ground.name = "Terrain";
            ground.transform.position = Corner;
            ground.AddComponent<Mud>();
            EditorSceneManager.SaveScene(scene, "Assets/Scenes/LoopTest.unity");
            AssetDatabase.SaveAssets();
        }

        static Vector3[] MakeRoad()
        {
            // A smooth curve through the bends, cut into even steps
            const int cuts = 200;
            var curve = Enumerable.Range(0, Bends.Length * cuts + 1).Select(i => Curve(i / cuts, i % cuts / (float)cuts)).ToArray();
            var along = new float[curve.Length];
            for (var i = 1; i < curve.Length; i++) along[i] = along[i - 1] + Vector2.Distance(curve[i - 1], curve[i]);
            var length = along[^1];
            var count = Mathf.RoundToInt(length / Spacing);
            return Enumerable.Range(0, count).Select(i =>
            {
                var place = curve[System.Array.FindIndex(along, a => a >= i * length / count)];
                var fromHill = Mathf.Min(1, Mathf.Abs(i * length / count - HillMiddle) / HillReach);
                return new Vector3(place.x, HillTop * (1 + Mathf.Cos(fromHill * Mathf.PI)) / 2, place.y);
            }).ToArray();
        }

        static Vector2 Curve(int bend, float t)
        {
            Vector2 P(int i) => Bends[(bend + i + Bends.Length) % Bends.Length];
            return 0.5f * (2 * P(0) + (P(1) - P(-1)) * t + (2 * P(-1) - 5 * P(0) + 4 * P(1) - P(2)) * (t * t) + (3 * P(0) - P(-1) - 3 * P(1) + P(2)) * (t * t * t));
        }

        static TerrainData MakeTerrain(Vector3[] road)
        {
            var data = LoadOrCreate($"{Folder}/LoopTest.asset", () => new TerrainData());
            data.heightmapResolution = Cells + 1;
            data.alphamapResolution = Cells;
            data.size = new Vector3(Size, Height, Size);
            data.terrainLayers = new[]
            {
                MakeLayer("Grass", new Color(0.23f, 0.29f, 0.13f), new Color(0.36f, 0.4f, 0.2f)),
                MakeLayer("Gravel", new Color(0.36f, 0.33f, 0.29f), new Color(0.56f, 0.52f, 0.46f)),
                MakeLayer("Mud", new Color(0.13f, 0.08f, 0.05f), new Color(0.24f, 0.16f, 0.1f)),
            };

            // Every place takes its height from the road and the yard: the closer they are, the more they count
            var yard = from x in Enumerable.Range(0, (int)Yard.width / 3) from z in Enumerable.Range(0, (int)Yard.height / 3) select new Vector3(Yard.xMin + x * 3, 0, Yard.yMin + z * 3);
            var known = road.Concat(yard).ToArray();
            var heights = new float[Cells + 1, Cells + 1];
            for (var row = 0; row <= Cells; row++)
                for (var column = 0; column <= Cells; column++)
                {
                    var (x, z) = (Corner.x + column * Size / Cells, Corner.z + row * Size / Cells);
                    float sum = 0, total = 0, nearest = float.MaxValue;
                    foreach (var p in known)
                    {
                        var squared = (p.x - x) * (p.x - x) + (p.z - z) * (p.z - z);
                        var weight = 1 / ((squared + 1) * (squared + 1));
                        (sum, total, nearest) = (sum + p.y * weight, total + weight, Mathf.Min(nearest, squared));
                    }
                    var bumps = (Mathf.PerlinNoise(x / 45 + 100, z / 45 + 100) - 0.35f) * 7 * Fade(8, 45, Mathf.Sqrt(nearest));
                    var fromEdge = Mathf.Min(Mathf.Min(column, row), Mathf.Min(Cells - column, Cells - row)) * Size / Cells;
                    heights[row, column] = (sum / total + bumps + 14 * (1 - Fade(0, 45, fromEdge)) - Corner.y) / Height; // a rim, so nobody drives off the edge
                }
            data.SetHeights(0, 0, heights);

            var paint = new float[Cells, Cells, 3];
            for (var row = 0; row < Cells; row++)
                for (var column = 0; column < Cells; column++)
                {
                    var place = new Vector2(Corner.x + (column + 0.5f) * Size / Cells, Corner.z + (row + 0.5f) * Size / Cells);
                    var (closest, squared) = (0, float.MaxValue);
                    for (var i = 0; i < road.Length; i++)
                    {
                        var s = (new Vector2(road[i].x, road[i].z) - place).sqrMagnitude;
                        if (s < squared) (closest, squared) = (i, s);
                    }
                    var fromRoad = Mathf.Sqrt(squared);
                    var inYard = new Vector2(Mathf.Clamp(place.x, Yard.xMin, Yard.xMax), Mathf.Clamp(place.y, Yard.yMin, Yard.yMax));
                    var gravel = 1 - Fade(HalfWidth - 0.5f, HalfWidth + 0.5f, Mathf.Min(fromRoad, Vector2.Distance(place, inYard) + HalfWidth - 0.5f));
                    var along = closest * Spacing;
                    var mud = Fade(MudStart, MudStart + 4, along) * (1 - Fade(MudEnd - 4, MudEnd, along)) * (1 - Fade(HalfWidth, HalfWidth + 2, fromRoad));
                    (paint[row, column, 0], paint[row, column, 1], paint[row, column, 2]) = ((1 - gravel) * (1 - mud), gravel * (1 - mud), mud);
                }
            data.SetAlphamaps(0, 0, paint);
            EditorUtility.SetDirty(data);
            return data;
        }

        static TerrainLayer MakeLayer(string name, Color dark, Color light)
        {
            var path = $"{Folder}/T_{name}.png";
            File.WriteAllBytes(path, MakeSpeckles(dark, light).EncodeToPNG());
            AssetDatabase.ImportAsset(path);
            var layer = LoadOrCreate($"{Folder}/{name}.terrainlayer", () => new TerrainLayer());
            layer.diffuseTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            layer.tileSize = Vector2.one * 12;
            EditorUtility.SetDirty(layer);
            return layer;
        }

        /// A picture of uneven ground that repeats without a seam.
        static Texture2D MakeSpeckles(Color dark, Color light)
        {
            const int size = 256;
            var random = new System.Random(1);
            var shade = new float[size * size];
            foreach (var (cells, strength) in new[] { (8, 0.3f), (32, 0.3f), (128, 0.4f) })
            {
                var spots = Enumerable.Range(0, cells * cells).Select(_ => (float)random.NextDouble()).ToArray();
                float Spot(int x, int y) => spots[y % cells * cells + x % cells];
                for (var i = 0; i < shade.Length; i++)
                {
                    var (x, y) = (i % size * cells / (float)size, i / size * cells / (float)size);
                    var (left, low) = ((int)x, (int)y);
                    shade[i] += strength * Mathf.Lerp(Mathf.Lerp(Spot(left, low), Spot(left + 1, low), x - left), Mathf.Lerp(Spot(left, low + 1), Spot(left + 1, low + 1), x - left), y - low);
                }
            }
            var picture = new Texture2D(size, size);
            picture.SetPixels(shade.Select(s => Color.Lerp(dark, light, s)).ToArray());
            return picture;
        }

        static T LoadOrCreate<T>(string path, System.Func<T> make) where T : Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset) return asset;
            asset = make();
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }

        static float Fade(float from, float to, float value) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(from, to, value));
    }
}
