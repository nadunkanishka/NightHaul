using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Sets up every truck, trailer and load in Assets/Models: the materials, the hit boxes, the wheel colliders and the glass of the mirrors.
    class TruckImport : AssetPostprocessor
    {
        static readonly string[] Folders = { "Assets/Models/Trucks/", "Assets/Models/Trailers/", "Assets/Models/Cargo/" };
        const float Travel = 0.3f; // how far a wheel can move up and down, in metres

        // Raise this after changing this file. Otherwise Unity keeps the models it has already imported.
        public override uint GetVersion() => 10;

        bool IsOurs => Folders.Any(assetPath.StartsWith);

        void OnPreprocessModel()
        {
            if (!IsOurs) return;
            var importer = (ModelImporter)assetImporter;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = importer.importCameras = importer.importLights = false;
            importer.importBlendShapes = true; // the dents of the duck
            importer.importTangents = ModelImporterTangents.None; // no normal map uses them
            importer.generateMeshLods = true; // lighter versions of every part, for far away
            if (assetPath.EndsWith("Cargo_MilkBottle.fbx")) importer.maximumMeshLod = 3; // the next one loses the shoulders of the bottle, and its spots float
            foreach (var path in Folders.SelectMany(f => Directory.GetFiles(f, "M_*.mat"))) // trailers and loads use the paint of the trucks too
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), material.name), material);
            }
        }

        void OnPostprocessModel(GameObject model)
        {
            if (!IsOurs) return;
            HitBoxes.Add(model);
            foreach (var look in model.GetComponentsInChildren<MeshFilter>().Where(p => p.sharedMesh.blendShapeCount > 0)) LetBend(look);
            foreach (var look in model.GetComponentsInChildren<MeshFilter>().Where(p => p.name.Contains("_Wheel_")))
            {
                var wheel = new GameObject(look.name.Substring(look.name.IndexOf("Wheel_"))).AddComponent<WheelCollider>();
                wheel.transform.SetParent(model.transform, false);
                wheel.transform.position = look.transform.position + Vector3.up * Travel / 2; // it hangs halfway down when the truck stands
                wheel.radius = look.sharedMesh.bounds.extents.y;
                wheel.suspensionDistance = Travel;
                wheel.mass = 80;
            }
            AddFeet(model);
            foreach (var look in model.GetComponentsInChildren<MeshFilter>().Where(p => p.sharedMesh.lodCount == 1)) SimplifyWithoutUV(look.sharedMesh);
            foreach (var lamp in model.GetComponentsInChildren<MeshRenderer>().Where(p => p.name.Contains("_Lights_"))) lamp.forceMeshLod = 0; // a lighter version loses whole lamps, and at night they are what shows
            foreach (var mirror in model.GetComponentsInChildren<MeshFilter>().Where(p => p.name.Contains("_Mirror_"))) FitPicture(mirror);
        }

        /// Without a rig, Unity shows a model with a plain renderer, which cannot use its blend shapes.
        static void LetBend(MeshFilter look)
        {
            var (part, mesh) = (look.gameObject, look.sharedMesh);
            var materials = look.GetComponent<MeshRenderer>().sharedMaterials;
            Object.DestroyImmediate(look.GetComponent<MeshRenderer>());
            Object.DestroyImmediate(look);
            var skin = part.AddComponent<SkinnedMeshRenderer>();
            (skin.sharedMesh, skin.sharedMaterials, skin.localBounds) = (mesh, materials, mesh.bounds);
        }

        /// The seams of a UV map can stop Unity from making any lighter version of a part. Plain colours do not need the map.
        static void SimplifyWithoutUV(Mesh mesh)
        {
            mesh.uv = null;
            MeshLodUtility.GenerateMeshLods(mesh, -1);
        }

        /// Lays a picture over the glass of a mirror, turned around left to right, as a mirror shows it.
        static void FitPicture(MeshFilter mirror)
        {
            var mesh = mirror.sharedMesh;
            var glass = System.Array.FindIndex(mirror.GetComponent<Renderer>().sharedMaterials, m => m && m.name == "M_Truck_Mirror");
            var places = mesh.vertices.Select(mirror.transform.TransformPoint).ToArray();
            var box = new Bounds(places[mesh.GetIndices(glass)[0]], Vector3.zero);
            foreach (var i in mesh.GetIndices(glass)) box.Encapsulate(places[i]);
            mesh.uv = places.Select(p => new Vector2((box.max.x - p.x) / box.size.x, (p.y - box.min.y) / box.size.y)).ToArray();
        }

        /// The hit boxes of a trailer's support legs end 4 cm above the feet, so a parked trailer would sink into the ground.
        static void AddFeet(GameObject model)
        {
            foreach (var leg in model.GetComponentsInChildren<MeshCollider>().Where(c => c.name.Contains("_LegInner_")))
            {
                var box = leg.sharedMesh.bounds;
                var bottom = leg.transform.parent.GetComponent<MeshFilter>().sharedMesh.bounds.min.y;
                var foot = leg.transform.parent.gameObject.AddComponent<BoxCollider>();
                foot.center = leg.transform.localPosition + new Vector3(box.center.x, 0, box.center.z);
                foot.center = new Vector3(foot.center.x, bottom + 0.05f, foot.center.z);
                foot.size = new Vector3(box.size.x, 0.1f, box.size.z);
            }
        }
    }
}
