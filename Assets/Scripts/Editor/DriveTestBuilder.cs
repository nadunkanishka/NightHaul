using System.Linq;
using NightHaul.Truck;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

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
        internal const string PrefabPath = "Assets/Prefabs/Truck_Cab.prefab";
        internal const string TrailerPrefabPath = "Assets/Prefabs/Trailer_Log.prefab";
        // every trailer with its loaded mass in kg; the log trailer starts hitched, the rest wait in the yard
        static readonly (string name, float mass)[] Trailers =
        {
            ("Trailer_Log", 20000f), ("Trailer_Box", 18000f), ("Trailer_Tank", 24000f),
            ("Trailer_Lowboy", 9000f), ("Trailer_Eggs", 6000f), ("Trailer_Pen", 7500f),
        };
        // who stands in the pen trailer's stalls, front to back
        static readonly string[] Animals = { "Cargo_Cow", "Cargo_Bull", "Cargo_Cow" };
        const float WheelShare = 0.665f;   // of a hitched trailer's weight on its own wheels; the rest is on the cab
        const string ScenePath = "Assets/Scenes/DriveTest.unity";
        const string GlassPath = "Assets/Art/Materials/CabGlass.mat";
        const float Suspension = 0.3f;   // travel, m
        const float Sag = 0.1f;          // how far the usual load squeezes each spring, m

        [MenuItem("Night Haul/Build Drive Test")]
        public static void Build()
        {
            UseSeeThroughGlass();
            var cab = BuildCabPrefab();
            foreach (var (name, mass) in Trailers) BuildTrailerPrefab(name, mass);
            BuildScene(cab, AssetDatabase.LoadAssetAtPath<GameObject>(TrailerPrefabPath));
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

            AddBody(root, 8000f);
            // load per wheel in N with the loaded trailer hitched; the rear duals carry its nose
            var wheels = AddWheels(root, new[] { "FL", "FR", "RL1", "RR1", "RL2", "RR2" },
                n => n.StartsWith("F") ? 20000f : 26000f);
            foreach (var w in wheels)
            {
                w.steer = w.mesh.name.StartsWith("Wheel_F");
                w.drive = !w.steer;
            }

            var truck = root.AddComponent<TruckController>();
            truck.wheels = wheels;

            var prefab = PrefabUtility.SaveAsPrefabAsset(root, EnsureFolder(PrefabPath));
            Object.DestroyImmediate(root);
            return prefab;
        }

        static GameObject BuildTrailerPrefab(string name, float mass)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{name}.fbx");
            var root = (GameObject)PrefabUtility.InstantiatePrefab(model);
            root.name = name;
            // its nose sits over the cab's rear wheels: the Trailer layer keeps their ground rays from hitting it
            LoadAnimals(root);
            AddBody(root, mass, "Trailer");
            var trailer = root.AddComponent<Trailer>();
            var wheelNames = root.transform.Cast<Transform>().Where(t => t.name.StartsWith("Wheel_"))
                .Select(t => t.name.Substring("Wheel_".Length)).ToArray();
            float wheelLoad = mass * -Physics.gravity.y * WheelShare / wheelNames.Length;
            trailer.wheels = AddWheels(root, wheelNames, _ => wheelLoad);
            AddLegColliders(root.transform.Find("LandingLegs").gameObject);

            var prefab = PrefabUtility.SaveAsPrefabAsset(root, EnsureFolder($"Assets/Prefabs/{name}.prefab"));
            Object.DestroyImmediate(root);
            return prefab;
        }

        /// Puts an animal on every CargoMount_<n> of the model; only the pen trailer has them.
        static void LoadAnimals(GameObject trailer)
        {
            for (int i = 0; i < Animals.Length; i++)
            {
                var mount = trailer.transform.Find($"CargoMount_{i + 1}");
                if (mount == null) return;
                var animal = (GameObject)PrefabUtility.InstantiatePrefab(
                    AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/{Animals[i]}.fbx"), trailer.transform);
                animal.name = $"Animal_{i + 1}";
                animal.transform.SetPositionAndRotation(mount.position, trailer.transform.rotation);
                AddColliders(animal, "Trailer");
            }
        }

        /// A box per landing leg, foot to knee. Off until Trailer lowers the legs.
        static void AddLegColliders(GameObject legs)
        {
            legs.layer = LayerMask.NameToLayer("Trailer");
            var bounds = legs.GetComponent<MeshFilter>().sharedMesh.bounds;
            foreach (float side in new[] { -1f, 1f })
            {
                var box = legs.AddComponent<BoxCollider>();
                box.size = new Vector3(0.3f, 0.4f, bounds.size.z);
                box.center = new Vector3(side * (bounds.extents.x - 0.15f), bounds.min.y + 0.2f, bounds.center.z);
                box.enabled = false;
            }
        }

        /// Rigidbody plus the model's colliders.
        static void AddBody(GameObject root, float mass, string colliderLayer = "Default")
        {
            var body = root.AddComponent<Rigidbody>();
            body.mass = mass;
            body.interpolation = RigidbodyInterpolation.Interpolate;
            body.collisionDetectionMode = CollisionDetectionMode.Continuous;
            AddColliders(root, colliderLayer);
        }

        /// Turns every Collider* mesh in the model into a convex MeshCollider.
        /// Collider_<Part> goes under <Part> when the model has one (doors, eggs), so it moves with it.
        internal static void AddColliders(GameObject root, string colliderLayer = "Default")
        {
            // the cab is hollow: one convex piece per wall, seat, bunk...
            foreach (var child in root.transform.Cast<Transform>().Where(t => t.name.StartsWith("Collider")).ToList())
            {
                Object.DestroyImmediate(child.GetComponent<MeshRenderer>());
                var host = child.gameObject;
                var part = child.name.StartsWith("Collider_") ? root.transform.Find(child.name.Substring("Collider_".Length)) : null;
                if (part != null)
                {
                    // a prefab instance's children can't be re-parented, so add a copy under the part
                    host = new GameObject(child.name);
                    host.transform.SetParent(part, false);
                    host.transform.SetPositionAndRotation(child.position, child.rotation);
                }
                var meshCollider = host.AddComponent<MeshCollider>();
                meshCollider.sharedMesh = child.GetComponent<MeshFilter>().sharedMesh;
                meshCollider.convex = true;
                host.layer = LayerMask.NameToLayer(colliderLayer);
            }
        }

        /// A WheelCollider for each Wheel_<name> mesh. The spring is sized so the
        /// given load (N) squeezes it by Sag, which puts the wheel where the mesh sits.
        static TruckWheel[] AddWheels(GameObject root, string[] names, System.Func<string, float> load)
        {
            var colliders = new GameObject("WheelColliders").transform;
            colliders.SetParent(root.transform, false);
            return names.Select(n =>
            {
                var mesh = root.transform.Find("Wheel_" + n);
                var go = new GameObject("WC_" + n) { layer = LayerMask.NameToLayer("Wheels") };   // Wheels ignores Trailer
                go.transform.SetParent(colliders, false);
                // wheel centre = collider - (travel - compression); at rest compression = Sag
                go.transform.position = mesh.position + Vector3.up * (Suspension - Sag);
                var wc = go.AddComponent<WheelCollider>();
                // Unity's spring force = sprungMass * g + k * (compression - target);
                // TruckWheel.Init sets sprungMass from load so the wheel rests at the target
                float k = load(n) / Sag;
                wc.radius = 0.52f;
                wc.mass = 120f;
                wc.suspensionDistance = Suspension;
                wc.suspensionSpring = new JointSpring { spring = k, damper = k * 0.1f, targetPosition = Sag / Suspension };
                wc.forceAppPointDistance = 0.3f;
                return new TruckWheel { collider = wc, mesh = mesh, load = load(n) };
            }).ToArray();
        }

        /// Puts the trailer's Kingpin on the cab's FifthWheel and joins them:
        /// free to swing left and right, a little pitch, almost no roll.
        /// A parked trailer stays where it is, with the joint free until it is hitched.
        static void Hitch(GameObject cab, GameObject trailer, bool parked = false)
        {
            var fifthWheel = cab.transform.Find("FifthWheel");
            var kingpin = trailer.transform.Find("Kingpin");
            if (!parked)
            {
                trailer.transform.rotation = cab.transform.rotation;
                trailer.transform.position += fifthWheel.position - kingpin.position;
            }

            var joint = trailer.AddComponent<ConfigurableJoint>();
            joint.connectedBody = cab.GetComponent<Rigidbody>();
            joint.autoConfigureConnectedAnchor = false;
            joint.anchor = trailer.transform.InverseTransformPoint(kingpin.position);
            joint.connectedAnchor = cab.transform.InverseTransformPoint(fifthWheel.position);
            joint.xMotion = joint.yMotion = joint.zMotion = ConfigurableJointMotion.Locked;
            joint.angularYMotion = ConfigurableJointMotion.Free;
            joint.angularXMotion = ConfigurableJointMotion.Limited;
            joint.angularZMotion = ConfigurableJointMotion.Limited;
            joint.lowAngularXLimit = new SoftJointLimit { limit = -15f };
            joint.highAngularXLimit = new SoftJointLimit { limit = 15f };
            joint.angularZLimit = new SoftJointLimit { limit = 3f };
            joint.enableCollision = true;   // a jackknife hits the back of the cab

            var t = trailer.GetComponent<Trailer>();
            t.tractor = cab.GetComponent<TruckController>();
            t.startParked = parked;   // Trailer frees the joint and lowers the legs
        }

        /// Every trailer but the hitched one, parked side by side to the left of
        /// position, noses level with it, landing legs down.
        internal static void ParkYard(GameObject cab, Vector3 position, Quaternion rotation, float spacing = 5.5f)
        {
            var yard = new GameObject("TrailerYard").transform;
            int i = 0;
            foreach (var (name, _) in Trailers)
            {
                var path = $"Assets/Prefabs/{name}.prefab";
                if (path == TrailerPrefabPath) continue;
                var trailer = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path), yard);
                trailer.transform.SetPositionAndRotation(position + rotation * new Vector3(-spacing * i++, 0f, 0f), rotation);
                Hitch(cab, trailer, parked: true);
            }
        }

        static void BuildScene(GameObject cabPrefab, GameObject trailerPrefab)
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

            var cab = SpawnRig(cabPrefab, trailerPrefab, new Vector3(12.5f, 0.3f, 0f), Quaternion.identity);
            ParkYard(cab, new Vector3(0f, 0.1f, 0f), Quaternion.identity);
            SaveScene(scene, ScenePath);
        }

        /// Cab with the trailer hitched, and the main camera following it.
        internal static GameObject SpawnRig(GameObject cabPrefab, GameObject trailerPrefab, Vector3 position, Quaternion rotation)
        {
            var truck = (GameObject)PrefabUtility.InstantiatePrefab(cabPrefab);
            truck.transform.SetPositionAndRotation(position, rotation);
            Hitch(truck, (GameObject)PrefabUtility.InstantiatePrefab(trailerPrefab));

            var cam = Camera.main.gameObject.AddComponent<TruckCamera>();
            cam.target = truck.transform;
            // the model marks the driver's eye
            cam.seat = truck.transform.Find("DriverEye").localPosition;
            cam.transform.position = truck.transform.TransformPoint(new Vector3(0f, 4.5f, -12f));
            return truck;
        }

        /// Saves the scene and adds it to the build list.
        internal static void SaveScene(Scene scene, string path)
        {
            EditorSceneManager.SaveScene(scene, EnsureFolder(path));
            if (EditorBuildSettings.scenes.All(s => s.path != path))
                EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(path, true) }
                    .Concat(EditorBuildSettings.scenes).ToArray();
        }

        internal static string EnsureFolder(string assetPath)
        {
            var folder = System.IO.Path.GetDirectoryName(assetPath).Replace('\\', '/');
            if (!AssetDatabase.IsValidFolder(folder))
                AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\', '/'), System.IO.Path.GetFileName(folder));
            return assetPath;
        }
    }
}
