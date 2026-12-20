using System.Linq;
using NightHaul.Truck;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace NightHaul.EditorTools
{
    /// <summary>
    /// Builds the drivable cab prefab and the flat DriveTest scene from the
    /// imported Truck_Cab model. Safe to run again: it overwrites both.
    /// Batch: Unity -batchmode -quit -projectPath . -executeMethod NightHaul.EditorTools.DriveTestBuilder.Build
    /// </summary>
    public static class DriveTestBuilder
    {
        const string ModelPath = "Assets/Art/Models/Truck_Cab.fbx";
        const string PrefabPath = "Assets/Prefabs/Truck_Cab.prefab";
        const string ScenePath = "Assets/Scenes/DriveTest.unity";
        const string GlassPath = "Assets/Art/Materials/CabGlass.mat";
        const float Suspension = 0.3f;

        [MenuItem("Night Haul/Build Drive Test")]
        public static void Build()
        {
            UseSeeThroughGlass();
            var prefab = BuildCabPrefab();
            BuildScene(prefab);
            Debug.Log("DriveTestBuilder: done");
        }

        /// The model's Glass is opaque near-black; swap it for a tinted
        /// transparent glass so the driver can see out of the cab.
        static void UseSeeThroughGlass()
        {
            var glass = AssetDatabase.LoadAssetAtPath<Material>(GlassPath);
            if (glass == null)
            {
                glass = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                glass.SetColor("_BaseColor", new Color(0.02f, 0.03f, 0.04f, 0.35f));
                glass.SetFloat("_Smoothness", 0.95f);
                glass.SetFloat("_Surface", 1f);   // transparent
                glass.SetFloat("_Blend", 0f);     // alpha
                glass.SetFloat("_Cull", 0f);      // both faces, visible from inside too
                BaseShaderGUI.SetupMaterialBlendMode(glass);
                BaseShaderGUI.SetMaterialKeywords(glass);
                AssetDatabase.CreateAsset(glass, EnsureFolder(GlassPath));
            }
            var importer = (ModelImporter)AssetImporter.GetAtPath(ModelPath);
            importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "Glass"), glass);
            importer.SaveAndReimport();
        }

        static GameObject BuildCabPrefab()
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            var root = (GameObject)PrefabUtility.InstantiatePrefab(model);
            root.name = "Truck_Cab";

            var body = root.AddComponent<Rigidbody>();
            body.mass = 8000f;
            body.interpolation = RigidbodyInterpolation.Interpolate;
            body.collisionDetectionMode = CollisionDetectionMode.Continuous;

            // the cab is hollow: one convex piece per wall, seat, bunk...
            var hulls = root.transform.Cast<Transform>().Where(t => t.name.StartsWith("Collider")).ToList();
            foreach (var hull in hulls)
            {
                Object.DestroyImmediate(hull.GetComponent<MeshRenderer>());
                var host = hull.gameObject;
                if (hull.name.StartsWith("Collider_Door_"))
                {
                    // door colliders swing with their door: a prefab instance's
                    // children can't be re-parented, so add a copy under the door
                    host = new GameObject(hull.name);
                    host.transform.SetParent(root.transform.Find("Door_" + hull.name.Substring("Collider_Door_".Length)), false);
                    host.transform.SetPositionAndRotation(hull.position, hull.rotation);
                }
                var meshCollider = host.AddComponent<MeshCollider>();
                meshCollider.sharedMesh = hull.GetComponent<MeshFilter>().sharedMesh;
                meshCollider.convex = true;
            }

            var colliders = new GameObject("WheelColliders").transform;
            colliders.SetParent(root.transform, false);
            string[] names = { "FL", "FR", "RL1", "RR1", "RL2", "RR2" };
            var wheels = names.Select(n =>
            {
                var mesh = root.transform.Find("Wheel_" + n);
                var go = new GameObject("WC_" + n);
                go.transform.SetParent(colliders, false);
                // at rest the wheel hangs half the travel below the collider
                go.transform.position = mesh.position + Vector3.up * Suspension * 0.5f;
                var wc = go.AddComponent<WheelCollider>();
                bool front = n.StartsWith("F");
                wc.radius = 0.52f;
                wc.mass = front ? 80f : 160f;   // rear wheels are duals
                wc.suspensionDistance = Suspension;
                wc.suspensionSpring = new JointSpring { spring = 90000f, damper = 9000f, targetPosition = 0.5f };
                wc.forceAppPointDistance = 0.3f;
                return new TruckController.Wheel { collider = wc, mesh = mesh, steer = front, drive = !front };
            }).ToArray();

            var truck = root.AddComponent<TruckController>();
            truck.wheels = wheels;

            var prefab = PrefabUtility.SaveAsPrefabAsset(root, EnsureFolder(PrefabPath));
            Object.DestroyImmediate(root);
            return prefab;
        }

        static void BuildScene(GameObject cabPrefab)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "Ground";
            ground.transform.localScale = new Vector3(100f, 1f, 100f);   // 1 km square

            // reflector posts every 25 m so speed and turning are easy to judge
            var post = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Models/Prop_ReflectorPost.fbx");
            var posts = new GameObject("Posts").transform;
            for (int x = -200; x <= 200; x += 25)
                for (int z = -200; z <= 200; z += 25)
                    if (x != 0 || z != 0)
                        ((GameObject)PrefabUtility.InstantiatePrefab(post, posts)).transform.position = new Vector3(x, 0f, z);

            var truck = (GameObject)PrefabUtility.InstantiatePrefab(cabPrefab);
            truck.transform.position = new Vector3(12.5f, 0.3f, 0f);

            var cam = Camera.main.gameObject.AddComponent<TruckCamera>();
            cam.target = truck.transform;
            // the model marks the driver's eye
            cam.seat = truck.transform.Find("DriverEye").localPosition;
            cam.transform.position = truck.transform.position + new Vector3(0f, 4.5f, -12f);

            EditorSceneManager.SaveScene(scene, EnsureFolder(ScenePath));
            if (EditorBuildSettings.scenes.All(s => s.path != ScenePath))
                EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) }
                    .Concat(EditorBuildSettings.scenes).ToArray();
        }

        static string EnsureFolder(string assetPath)
        {
            var folder = System.IO.Path.GetDirectoryName(assetPath).Replace('\\', '/');
            if (!AssetDatabase.IsValidFolder(folder))
                AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\', '/'), System.IO.Path.GetFileName(folder));
            return assetPath;
        }
    }
}
