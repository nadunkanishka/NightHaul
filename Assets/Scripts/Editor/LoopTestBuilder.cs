using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace NightHaul
{
    /// Builds the LoopTest scene: the trucks, the tractor and the trailers of DriveTest in a yard, beside a loop of road tiles that goes over a hill and through mud.
    /// A side road has the tiles that the loop does not need, and the loads and the nature models are there too, so every model for driving is in it.
    /// It makes the whole scene again, so changes made by hand in Unity are lost.
    static class LoopTestBuilder
    {
        // The tiles in driving order. "*2" is two of them, and "-" is a tile turned around: a bend to the left, a hill down, or gravel after mud.
        // The last tile must end where the first one starts
        const string Tiles =
            "Asphalt_Straight*3 Asphalt_Bend30*2 Asphalt_Straight Asphalt_Bend30 -Asphalt_Bend30 AsphaltToGravel " +
            "Gravel_Bend30*2 -Gravel_Bend15*2 Gravel_Bend30 " +
            "Gravel_HillStart Gravel_Hill*5 Gravel_HillTop Gravel_Bend30*2 -Gravel_HillTop -Gravel_Hill*5 -Gravel_HillStart " +
            "Gravel_Bend15 -Gravel_Bend15 Gravel_Straight GravelToDirt " +
            "Dirt_Straight Dirt_Bend30*2 Dirt_Straight Dirt_Bend30*2 Dirt_Straight*4 -Dirt_Bend15*2 -Dirt_Bend30 Dirt_Straight Dirt_Bend30*2 Dirt_Straight*3 Dirt_Bend30*2 " +
            "DirtToMud Mud_Straight*2 -GravelToMud Gravel_Bend15 -Gravel_Bend15 -AsphaltToGravel Asphalt_Straight*2";
        // Inside the loop, across from the yard. It ends in the grass
        const string SideTiles =
            "Asphalt_Bend15 Asphalt_HillStart Asphalt_Hill Asphalt_HillTop AsphaltToDirt -Dirt_HillTop -Dirt_Hill -Dirt_HillStart DirtToMud Mud_Bend15 Mud_Bend30 -GravelToMud";
        static readonly Matrix4x4 SideStart = Matrix4x4.TRS(new Vector3(10, 0, -30), Quaternion.Euler(0, 90, 0), Vector3.one);
        const int PointsPerTile = 10;                                 // of the middle line, about 2 metres apart
        const float TileTop = 0.15f;                                  // metres from the ground up to the middle of a tile
        const float EdgeFrom = 4.2f, EdgeTo = 5.2f;                   // metres from the middle, where the ground comes up to the edge of a tile
        const float YardTurn = 90, YardX = -40;                       // where the middle of DriveTest goes
        static readonly Rect Yard = new(-85, -45, 79, 75);
        static readonly Vector3 Corner = new(-130, -10, -358);        // of the terrain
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

            var road = new GameObject("Road").AddComponent<Road>();
            road.Points = LayTiles(road.transform, Tiles, Matrix4x4.identity, out var end);
            if (end.GetPosition().magnitude > 0.01f || Quaternion.Angle(end.rotation, Quaternion.identity) > 0.1f)
                Debug.LogError($"The loop does not close. The last tile ends at {end.GetPosition()}, turned {end.rotation.eulerAngles.y:0} degrees");
            var points = road.Points.Concat(LayTiles(new GameObject("SideRoad").transform, SideTiles, SideStart, out _)).ToArray();
            Directory.CreateDirectory(Folder);
            var data = MakeTerrain(points);
            var ground = Terrain.CreateTerrainGameObject(data);
            ground.name = "Terrain";
            ground.transform.position = Corner;
            ground.AddComponent<Ground>();
            ground.GetComponent<Terrain>().heightmapPixelError = 1; // more, and the rougher ground far away covers the road
            Physics.SyncTransforms();
            LoopTestProps.Place(road);
            LoopTestNature.Place(points, Yard, new Rect(Corner.x, Corner.z, Size, Size));
            LoopTestProps.PlaceLoads(Yard);
            EditorSceneManager.SaveScene(scene, "Assets/Scenes/LoopTest.unity");
            AssetDatabase.SaveAssets();
        }

        /// Lays the tiles end to end. Returns the middle line of the road, and where the next tile would go.
        static Vector3[] LayTiles(Transform road, string tiles, Matrix4x4 start, out Matrix4x4 next)
        {
            var points = new List<Vector3>();
            next = start;
            var around = Matrix4x4.Rotate(Quaternion.Euler(0, 180, 0));
            foreach (var word in tiles.Split(' '))
            {
                var parts = word.TrimStart('-').Split('*');
                var turned = word.StartsWith("-");
                var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Models/Roads/Road_{parts[0]}.fbx");
                for (var i = 0; i < (parts.Length > 1 ? int.Parse(parts[1]) : 1); i++)
                {
                    var tile = ((GameObject)PrefabUtility.InstantiatePrefab(model, road)).transform;
                    var end = tile.Find("End").localToWorldMatrix;
                    var place = turned ? next * around * end.inverse : next;
                    tile.SetPositionAndRotation(place.GetPosition(), place.rotation);
                    next = turned ? place * around : place * end;
                    Physics.SyncTransforms();
                    var line = Enumerable.Range(0, PointsPerTile).Select(p => (float)p / PointsPerTile).Select(t => OnTile(tile, end, turned ? 1 - t : t));
                    points.AddRange(line);
                }
            }
            return points.ToArray();
        }

        /// The middle of a tile, from 0 at its start to 1 at its end.
        static Vector3 OnTile(Transform tile, Matrix4x4 end, float t)
        {
            var bend = Mathf.DeltaAngle(0, end.rotation.eulerAngles.y) * Mathf.Deg2Rad;
            var to = end.GetPosition();
            var radius = bend == 0 ? 0 : new Vector2(to.x, to.z).magnitude / 2 / Mathf.Sin(bend / 2);
            var place = Mathf.Abs(bend) < 0.01f ? new Vector3(0, 0, to.z * t) : new Vector3(radius * (1 - Mathf.Cos(bend * t)), 0, radius * Mathf.Sin(bend * t));
            place.z = Mathf.Clamp(place.z, 0.001f, to.z - 0.001f); // a ray exactly at the edge can miss
            tile.GetComponentInChildren<MeshCollider>().Raycast(new Ray(tile.TransformPoint(place + Vector3.up * 10), Vector3.down), out var hit, 20);
            return hit.point;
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
            var known = road.Select(p => p + Vector3.down * TileTop).Concat(yard).ToArray();
            var tiles = road.Length;
            var heights = new float[Cells + 1, Cells + 1];
            for (var row = 0; row <= Cells; row++)
                for (var column = 0; column <= Cells; column++)
                {
                    var (x, z) = (Corner.x + column * Size / Cells, Corner.z + row * Size / Cells);
                    float sum = 0, total = 0, nearest = float.MaxValue, toRoad = float.MaxValue;
                    for (var i = 0; i < known.Length; i++)
                    {
                        var p = known[i];
                        var squared = (p.x - x) * (p.x - x) + (p.z - z) * (p.z - z);
                        var weight = 1 / ((squared + 1) * (squared + 1));
                        (sum, total, nearest) = (sum + p.y * weight, total + weight, Mathf.Min(nearest, squared));
                        if (i < tiles) toRoad = Mathf.Min(toRoad, squared);
                    }
                    var bumps = (Mathf.PerlinNoise(x / 45 + 100, z / 45 + 100) - 0.35f) * 7 * Fade(8, 45, Mathf.Sqrt(nearest));
                    var fromEdge = Mathf.Min(Mathf.Min(column, row), Mathf.Min(Cells - column, Cells - row)) * Size / Cells;
                    var under = 0.25f * (1 - Fade(EdgeFrom, EdgeTo, Mathf.Sqrt(toRoad))); // keeps the ground below the tiles
                    heights[row, column] = (sum / total + bumps - under + 14 * (1 - Fade(0, 45, fromEdge)) - Corner.y) / Height; // a rim, so nobody drives off the edge
                }
            data.SetHeights(0, 0, heights);

            var paint = new float[Cells, Cells, 3];
            for (var row = 0; row < Cells; row++)
                for (var column = 0; column < Cells; column++)
                {
                    var place = new Vector2(Corner.x + (column + 0.5f) * Size / Cells, Corner.z + (row + 0.5f) * Size / Cells);
                    var inYard = new Vector2(Mathf.Clamp(place.x, Yard.xMin, Yard.xMax), Mathf.Clamp(place.y, Yard.yMin, Yard.yMax));
                    var gravel = 1 - Fade(0, 1, Vector2.Distance(place, inYard));
                    (paint[row, column, 0], paint[row, column, 1]) = (1 - gravel, gravel); // the layer "Mud" is there to paint with by hand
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
