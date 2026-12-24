# 2. Project structure

[All guides](README.md)

## Folders

| Folder | What is in it | Made by |
|--------|---------------|---------|
| `Assets/Art/Models` | FBX models: truck, trailers, cargo, road tiles, props | Blender scripts |
| `Assets/Art/Textures/Roads` | Road and grass textures | Blender scripts |
| `Assets/Art/Materials` | Cab glass, mud friction | Scene builders |
| `Assets/Prefabs` | Cab, trailers, road tiles, props | Scene builders |
| `Assets/Scenes` | `DriveTest`, `DriveLoop`, `SampleScene` (Unity's default) | Scene builders, except `SampleScene` |
| `Assets/Terrain` | Ground of the forest loop | Scene builders |
| `Assets/Scripts` | Game code | You |
| `Assets/Tests` | EditMode and PlayMode tests | You |
| `Assets/Settings` | URP render settings | Unity |
| `Tools/Blender` | Model and texture scripts, preview pictures | You |
| `Tools/check_project.py` | Project checks that need no Unity | You |
| `.github/workflows` | The pipeline | You |
| `docs` | These guides and the README pictures | You |

Do not hand-edit anything made by a script. Change the script and run it again.

## Code

| Assembly | Folder | Goes into the game? |
|----------|--------|---------------------|
| `NightHaul` | `Assets/Scripts` | Yes |
| `NightHaul.Editor` | `Assets/Scripts/Editor` | No, editor only |
| `NightHaul.Tests.EditMode` | `Assets/Tests/EditMode` | No |
| `NightHaul.Tests.PlayMode` | `Assets/Tests/PlayMode` | No |

| Class | Job |
|-------|-----|
| `TruckController` | Reads the controls and drives the cab: engine, brakes, steering, reset |
| `Gearbox` | Picks the gear. Plain C#, so it is tested without a scene |
| `TruckWheel` | One wheel: its collider, its mesh, its load and its grip |
| `Trailer` | Trailer wheels, landing legs, hitching and unhitching |
| `TruckCamera` | Chase camera and driver's view |
| `RoadTile` | Works out the centre line of a road tile |
| `DriveTestBuilder` | Builds the cab and trailer prefabs and the `DriveTest` scene |
| `DriveLoopBuilder` | Builds the road and prop prefabs, the terrain and the `DriveLoop` scene |
| `RoadMaterialImporter` | Sets up road materials when an FBX is imported |

## Conventions

- 1 unit is 1 metre. Masses are in kg, forces in N, torque in Nm, speed in m/s.
- Models face forward along +Z, with the origin at ground level.
- Wheel pivots sit at the axle centre.
- Code finds model parts by name (`FifthWheel`, `Kingpin`, `Wheel_FL`, `End`). Renaming a part in Blender breaks the code that looks for it.

## Layers

| Layer | Used by |
|-------|---------|
| `Trailer` | Trailer colliders |
| `Wheels` | All wheel colliders |

These two layers ignore each other. The trailer's nose sits above the cab's rear wheels, and would block them otherwise.

## Input

All controls are in `Assets/InputSystem_Actions.inputactions`. The game uses the `Truck` map: `Throttle`, `Brake`, `Steer`, `Camera`, `Reset`, `Hitch` and `Look`. The `Player` and `UI` maps are Unity's defaults, and no game script uses them yet.

## Git LFS

Images, models, audio, fonts and the terrain are stored with Git LFS. The list is in `.gitattributes`. If you add a new kind of large binary file, add it there first.

Next: [Truck and trailers](03-truck-and-trailers.md)
