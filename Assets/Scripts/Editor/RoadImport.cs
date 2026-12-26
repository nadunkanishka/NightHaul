using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NightHaul
{
    /// Sets up every road tile in Assets/Models/Roads: the pictures, the material, the distance versions, the ground to drive on and its grip.
    class RoadImport : AssetPostprocessor
    {
        const string Folder = "Assets/Models/Roads/";

        // Raise this after changing this file. Otherwise Unity keeps the models it has already imported.
        public override uint GetVersion() => 3;

        // Carpet, gravel, dirt and mud. The wheels take the rest of mud's grip away themselves, see Wheel.cs
        static float Grip(string surface) => surface switch { "Asphalt" => 1.4f, "Dirt" => 0.6f, _ => 1 };

        bool IsRoad => assetPath.StartsWith(Folder);

        void OnPreprocessTexture()
        {
            if (!IsRoad) return;
            var importer = (TextureImporter)assetImporter;
            importer.anisoLevel = 8; // a road is seen at a flat angle
            importer.wrapMode = TextureWrapMode.Repeat;
        }

        void OnPreprocessModel()
        {
            if (!IsRoad) return;
            var importer = (ModelImporter)assetImporter;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = importer.importCameras = importer.importLights = importer.importBlendShapes = false;
            importer.importTangents = ModelImporterTangents.None; // no normal map uses them
            var parts = System.IO.Path.GetFileNameWithoutExtension(assetPath).Split('_'); // Road_Gravel_Straight, or Road_GravelToMud
            var material = AssetDatabase.LoadAssetAtPath<Material>($"{Folder}M_Road_{parts[1]}.mat");
            if (material) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), material.name), material);
        }

        void OnPostprocessModel(GameObject model)
        {
            if (!IsRoad) return;
            var ground = model.GetComponentsInChildren<MeshFilter>().Single(p => p.name.StartsWith("COL_"));
            ground.gameObject.AddComponent<MeshCollider>().sharedMesh = ground.sharedMesh; // not convex, so that the ruts stay open
            var surfaces = System.IO.Path.GetFileNameWithoutExtension(assetPath).Split('_')[1].Split("To"); // Gravel, or Gravel and Mud
            var (from, to) = (surfaces[0], surfaces[^1]);
            var feel = ground.gameObject.AddComponent<Ground>();
            (feel.GripAtStart, feel.GripAtEnd) = (Grip(from), Grip(to));
            (feel.MudAtStart, feel.MudAtEnd) = (from == "Mud" ? 1 : 0, to == "Mud" ? 1 : 0);
            Object.DestroyImmediate(ground.GetComponent<MeshRenderer>());
            Object.DestroyImmediate(ground);

            var versions = model.GetComponentsInChildren<MeshRenderer>().OrderBy(r => r.name).ToArray();
            if (!model.TryGetComponent(out LODGroup group)) group = model.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(0.2f, new Renderer[] { versions[0] }), new LOD(0.005f, new Renderer[] { versions[1] }) });
            group.RecalculateBounds();
        }
    }
}
