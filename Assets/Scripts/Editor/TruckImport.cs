using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Sets up every model in Assets/Models/Trucks: the materials, the hit boxes and the wheel colliders.
    class TruckImport : AssetPostprocessor
    {
        const string Folder = "Assets/Models/Trucks/";
        const float Travel = 0.3f; // how far a wheel can move up and down, in metres

        // Raise this after changing this file. Otherwise Unity keeps the models it has already imported.
        public override uint GetVersion() => 1;

        bool IsTruck => assetPath.StartsWith(Folder);

        void OnPreprocessModel()
        {
            if (!IsTruck) return;
            var importer = (ModelImporter)assetImporter;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = importer.importCameras = importer.importLights = importer.importBlendShapes = false;
            importer.importTangents = ModelImporterTangents.None; // no normal map uses them
            foreach (var path in Directory.GetFiles(Folder, "M_*.mat"))
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), material.name), material);
            }
        }

        void OnPostprocessModel(GameObject model)
        {
            if (!IsTruck) return;
            HitBoxes.Add(model);
            foreach (var look in model.GetComponentsInChildren<MeshFilter>().Where(p => p.name.Contains("_Wheel_")))
            {
                var wheel = new GameObject(look.name.Substring(look.name.IndexOf("Wheel_"))).AddComponent<WheelCollider>();
                wheel.transform.SetParent(model.transform, false);
                wheel.transform.position = look.transform.position + Vector3.up * Travel / 2; // it hangs halfway down when the truck stands
                wheel.radius = look.sharedMesh.bounds.extents.y;
                wheel.suspensionDistance = Travel;
                wheel.mass = 80;
            }
        }
    }
}
