using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class RoadTextureTests
{
    /// The FBX files name their textures by a path from the computer that built them,
    /// so Unity only finds them with "search textures globally" on in the import settings.
    [Test]
    public void EveryRoadMaterialHasItsTextures()
    {
        int textured = 0;
        foreach (string path in Directory.GetFiles("Assets/Art/Models", "Road_*.fbx"))
            foreach (var material in AssetDatabase.LoadAllAssetsAtPath(path.Replace('\\', '/')).OfType<Material>())
            {
                if (!File.Exists($"Assets/Art/Textures/Roads/{material.name}_Albedo.png")) continue;
                textured++;
                Assert.IsNotNull(material.GetTexture("_BaseMap"), $"{path}: {material.name} has no albedo");
                Assert.IsNotNull(material.GetTexture("_BumpMap"), $"{path}: {material.name} has no normal map");
            }
        Assert.GreaterOrEqual(textured, 27, "every tile should have a textured surface");
    }
}
