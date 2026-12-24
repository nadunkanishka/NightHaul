using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Sets up every model in Assets/Models/Nature: the shared material, the distance versions and the hit boxes.
    class NatureImport : AssetPostprocessor
    {
        const string Folder = "Assets/Models/Nature/";

        // A version shows until the model covers less than this share of the screen height
        static readonly float[] ScreenHeights = { 0.5f, 0.2f, 0.08f };
        const float HiddenBelow = 0.015f;

        // Raise this after changing this file. Otherwise Unity keeps the models it has already imported.
        public override uint GetVersion() => 1;

        bool IsNature => assetPath.StartsWith(Folder);

        void OnPreprocessModel()
        {
            if (!IsNature) return;
            var importer = (ModelImporter)assetImporter;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = importer.importCameras = importer.importLights = importer.importBlendShapes = false;
            importer.importTangents = ModelImporterTangents.None; // no normal map uses them
            var material = AssetDatabase.LoadAssetAtPath<Material>(Folder + "M_Nature.mat");
            if (material) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "M_Nature"), material);
        }

        void OnPostprocessModel(GameObject model)
        {
            if (!IsNature) return;
            foreach (var part in model.GetComponentsInChildren<MeshFilter>().Where(p => p.name.StartsWith("COL_")))
            {
                var hitBox = part.gameObject.AddComponent<MeshCollider>();
                hitBox.convex = true;
                hitBox.sharedMesh = part.sharedMesh;
                Object.DestroyImmediate(part.GetComponent<MeshRenderer>());
                Object.DestroyImmediate(part);
            }

            var versions = model.GetComponentsInChildren<MeshRenderer>().OrderBy(r => r.name).ToArray();
            if (!model.TryGetComponent(out LODGroup group)) group = model.AddComponent<LODGroup>();
            group.fadeMode = LODFadeMode.CrossFade;
            group.animateCrossFading = true;
            group.SetLODs(versions.Select((r, i) =>
                new LOD(i == versions.Length - 1 ? HiddenBelow : ScreenHeights[i], new Renderer[] { r })).ToArray());
            group.RecalculateBounds();
        }
    }
}
