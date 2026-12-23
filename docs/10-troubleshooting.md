# 10. Troubleshooting

[All guides](README.md)

## Unity

| Problem | Cause and fix |
|---------|---------------|
| Models or textures are missing, or files are about 1 KB | Git LFS was not on when you cloned. Run `git lfs install`, then `git lfs pull` |
| Road tiles have no texture | A new `Road_*.fbx` needs **Search textures globally**. Set `searchTexturesGlobally: 1` in its `.meta` file |
| A change to a scene disappeared | `DriveTest` and `DriveLoop` are generated. Change the [builder](04-scenes-and-roads.md) |
| Truck tuning went back to the old values | **Build Drive Test** remakes the prefab. Put the values in `TruckController.cs` |
| Mud grip went back to the old value | Same cause. Change `MudGrip` in `DriveLoopBuilder.cs` |
| `road does not close` | The curves in `Half` do not add up to 180 degrees |
| The command line says another Unity has the project open | Close the project in Unity, or use another copy of the repo |

## Driving

| Problem | Cause and fix |
|---------|---------------|
| **H** does nothing | The truck must be stopped. To hitch, no other trailer may be attached, and the kingpin must be within 0.8 m |
| The truck will not go forward after reversing | Stop fully, then hold the throttle |
| The truck slides or is slow in the mud | Mud has 40% grip on purpose |

## Blender

| Problem | Cause and fix |
|---------|---------------|
| `over budget` | The model has too many triangles. Simplify it, or add a tall prop to `BIG` |
| `build_props.py` stops at the end with a `KeyError` | The new prop is not in `FOREST_LAYOUT` or `ROADSIDE_LAYOUT` |
| `missing ...` or `pivot at ...` after an export | The FBX does not match what was built. Look for two parts with the same name |

## Pipeline

| Problem | Cause and fix |
|---------|---------------|
| **Unity tests** stays queued | The runner is off. Start `D:\actions-runner\run.cmd` |
| `The runner has received a shutdown signal` | The runner was stopped during the job. Start it, then rerun the failed job on GitHub |
| `missing .meta` | Open the project in Unity so it makes the file, then commit it |
| `.meta without its asset` | Delete the `.meta` file, or commit the asset it belongs to |
| `should have been a pointer` | The file skipped Git LFS. Run `git add --renormalize .`, then commit |
| Unity is not found | The `UNITY` path in the workflow files does not match the installed version |
| `TimeStamp validation failed` | A Unity job ran on GitHub's servers. It must use `runs-on: [self-hosted, unity]` |

## Still stuck

Read the Unity log. In the editor, open **Window > General > Console**. From the command line, open the file you gave to `-logFile`. The first error is usually the real one.
