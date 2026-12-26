# 2. Project structure

[All guides](README.md)

## Folders

| Folder | What is in it |
|--------|---------------|
| `Assets/Models/Nature` | The 150 [nature models](13-nature-models.md) and their material |
| `Assets/Models/Trucks` | The four [truck models](03-truck-models.md) and their materials |
| `Assets/Models/Trailers` | The eight [trailer models](14-trailer-models.md), and the materials that only they use |
| `Assets/Models/Cargo` | The [cargo](15-cargo-models.md#in-unity) that is in Unity so far, and the materials that only it uses |
| `Assets/Models/Roads` | The 26 [road tiles](18-road-tiles.md), their materials and pictures |
| `Assets/Models/Roadside` | The 18 [roadside props](19-roadside-props.md), and the materials that only they use |
| `Assets/Prefabs/Trucks`, `Assets/Prefabs/Trailers`, `Assets/Prefabs/Cargo` | The four trucks, the eight trailers and the tractor, ready to [drive](16-driving.md), and the other [loads](15-cargo-models.md#in-unity) with their weights |
| `Assets/Scenes` | `SampleScene`, Unity's default scene, `DriveTest`, a flat ground with the trucks, the tractor and the trailers, `LoopTest`, the [test road](16-driving.md#the-test-road) with every model for driving, and `NatureTest`, where you can drive a dump truck past every nature model |
| `Assets/Scripts` | Game code: the [driving](16-driving.md), and in `Editor` the import setup for the models and the script that builds the test road |
| `Assets/Tests` | EditMode and PlayMode tests |
| `Assets/Settings` | URP render settings |
| `Assets/Terrain` | The ground of `LoopTest`: its shape, and the grass and gravel painted on it |
| `Assets/TutorialInfo`, `Assets/Readme.asset` | Files from Unity's project template. The game does not use them |
| `Packages` | The list of Unity packages |
| `ProjectSettings` | Unity's settings for the project, and its Unity version |
| `Tools` | `check_project.py`, the project checks that need no Unity, and `pr.cmd`, which opens a pull request |
| `Tools/Blender/Trucks` | The four [truck models](03-truck-models.md), as Blender files |
| `Tools/Blender/export_vehicles.py` | [Exports](03-truck-models.md#export-the-trucks) the trucks, the trailers and part of the cargo to Unity |
| `Tools/Blender/Trailers` | The eight [trailer models](14-trailer-models.md), as Blender files, and the script that checks them |
| `Tools/Blender/Cargo` | The nine [cargo models](15-cargo-models.md), as Blender files, and the script that checks them |
| `Tools/Blender/model_checks.py` | What the checks of the trailers, the cargo and the roadside props share |
| `Tools/Blender/Nature` | The scripts that build the nature models |
| `Tools/Blender/Roads` | The script that builds the [road tiles](18-road-tiles.md) |
| `Tools/Blender/Roadside` | The script that builds the [roadside props](19-roadside-props.md) |
| `Tools/AssetSheets` | The scripts that make the [asset sheets](17-asset-sheets.md) |
| `.github/workflows` | The pipeline |
| `docs` | These guides, the README pictures and the [asset sheets](17-asset-sheets.md) |

## Code

| Assembly | Folder | Goes into the game? |
|----------|--------|---------------------|
| `NightHaul` | `Assets/Scripts` | Yes |
| `NightHaul.Editor` | `Assets/Scripts/Editor` | No, editor only |
| `NightHaul.Tests.EditMode` | `Assets/Tests/EditMode` | No |
| `NightHaul.Tests.PlayMode` | `Assets/Tests/PlayMode` | No |

The test assemblies can use the code in `NightHaul`. Put game code there, in the namespace `NightHaul`.

## Main packages

| Package | For |
|---------|-----|
| Universal Render Pipeline (URP) | Graphics |
| Input System | Keyboard and gamepad controls |
| Test Framework | EditMode and PlayMode tests |

The versions are in `Packages/manifest.json`.

## Conventions

- 1 unit is 1 metre. Masses are in kg, forces in N, torque in Nm, speed in m/s.
- In Unity, models face forward along +Z, with the origin at ground level.

## Input

All controls are in `Assets/InputSystem_Actions.inputactions`. The `Truck` map [drives the trucks and the tractor](16-driving.md#try-it). `Player` and `UI` are Unity's default maps, and no game script uses them yet.

## Git LFS

Images, models, audio, fonts and PDFs are stored with Git LFS. The list is in `.gitattributes`. If you add a new kind of large binary file, add it there first.

Next: [Truck models](03-truck-models.md)
