# 2. Project structure

[All guides](README.md)

## Folders

| Folder | What is in it |
|--------|---------------|
| `Assets/Scenes` | `SampleScene`, Unity's default scene |
| `Assets/Scripts` | Game code. Empty for now |
| `Assets/Tests` | EditMode and PlayMode tests |
| `Assets/Settings` | URP render settings |
| `Tools` | `check_project.py`, the project checks that need no Unity, and `pr.cmd`, which opens a pull request |
| `Tools/Blender/Trucks` | The four truck models, as Blender files. They are not in Unity yet |
| `.github/workflows` | The pipeline |
| `docs` | These guides and the README pictures |

## Code

| Assembly | Folder | Goes into the game? |
|----------|--------|---------------------|
| `NightHaul` | `Assets/Scripts` | Yes |
| `NightHaul.Editor` | `Assets/Scripts/Editor` | No, editor only |
| `NightHaul.Tests.EditMode` | `Assets/Tests/EditMode` | No |
| `NightHaul.Tests.PlayMode` | `Assets/Tests/PlayMode` | No |

## Conventions

- 1 unit is 1 metre. Masses are in kg, forces in N, torque in Nm, speed in m/s.
- Models face forward along +Z, with the origin at ground level.

## Truck models

| File | Truck | Seats | For |
|------|-------|-------|-----|
| `Truck_Dump_2Seat.blend` | Dump truck | 2 | Single player |
| `Truck_Dump_4Seat.blend` | Dump truck | 4 | Multiplayer |
| `Truck_Semi_2Seat.blend` | Semi, pulls the trailers | 2 | Single player |
| `Truck_Semi_4Seat.blend` | Semi, pulls the trailers | 4 | Multiplayer |

- Keep `.blend` files out of `Assets`. Unity tries to convert each one with Blender when it imports it.
- Hit boxes are the parts that start with `COL_`, in the hidden `Hitboxes` collection. Click its eye icon to see them. Each one is convex and has fewer than 255 triangles, the limit for a Unity convex mesh collider.
- The front wheels have no hit box, because wheel colliders carry them.
- Each file holds the script that built it: open the **Scripting** tab and choose `build_truck.py`.

## Input

All controls are in `Assets/InputSystem_Actions.inputactions`. It has only Unity's default `Player` and `UI` maps, and no game script uses them yet.

## Git LFS

Images, models, audio and fonts are stored with Git LFS. The list is in `.gitattributes`. If you add a new kind of large binary file, add it there first.

Next: [Step-by-step guides](06-step-by-step.md)
