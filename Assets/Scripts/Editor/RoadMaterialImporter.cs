using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;

namespace NightHaul.EditorTools
{
    /// Whole-road pictures (GravelRoad, MudRoad...) keep smoothness in the albedo's alpha
    /// channel; FBX files can't say so. Runs after URP has set the material up.
    class RoadMaterialImporter : AssetPostprocessor
    {
        public override int GetPostprocessOrder() => 100;
        public override uint GetVersion() => 1;

        void OnPreprocessMaterialDescription(MaterialDescription description, Material material, AnimationClip[] clips)
        {
            if (!assetPath.Contains("/Road_") || !description.materialName.EndsWith("Road")) return;
            material.SetFloat("_Smoothness", 1f);
            material.SetFloat("_SmoothnessTextureChannel", 1f);
            material.EnableKeyword("_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A");
        }
    }
}
