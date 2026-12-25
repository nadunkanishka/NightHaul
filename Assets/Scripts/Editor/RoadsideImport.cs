using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Sets up every prop in Assets/Models/Roadside: the materials, the distance versions and the hit boxes.
    class RoadsideImport : AssetPostprocessor
    {
        const string Folder = "Assets/Models/Roadside/";

        // The props are made of the paint, steel and wood of the trucks and trailers, and a few colours of their own
        static readonly string[] Materials = { Folder, "Assets/Models/Trucks/", "Assets/Models/Trailers/" };

        // Raise this after changing this file. Otherwise Unity keeps the models it has already imported.
        public override uint GetVersion() => 1;

        bool IsProp => assetPath.StartsWith(Folder);

        void OnPreprocessModel()
        {
            if (!IsProp) return;
            var importer = (ModelImporter)assetImporter;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = importer.importCameras = importer.importLights = importer.importBlendShapes = false;
            importer.importTangents = ModelImporterTangents.None; // no normal map uses them
            foreach (var path in Materials.SelectMany(f => Directory.GetFiles(f, "M_*.mat")))
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), material.name), material);
            }
        }

        void OnPostprocessModel(GameObject model)
        {
            if (!IsProp) return;
            HitBoxes.Add(model);
            var versions = model.GetComponentsInChildren<MeshRenderer>().OrderBy(r => r.name).ToArray();
            if (!model.TryGetComponent(out LODGroup group)) group = model.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(0.1f, new Renderer[] { versions[0] }), new LOD(0.005f, new Renderer[] { versions[1] }) });
            group.RecalculateBounds();
        }
    }
}
