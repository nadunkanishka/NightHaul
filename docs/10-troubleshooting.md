# 10. Troubleshooting

[All guides](README.md)

## Unity

| Problem | Cause and fix |
|---------|---------------|
| Models or textures are missing, or files are about 1 KB | Git LFS was not on when you cloned. Run `git lfs install`, then `git lfs pull` |
| Something on wheel colliders, such as a trailer, will not move when it is pulled | Unity holds the wheels of a standing vehicle while none of them has motor torque. Give each a tiny one, as `Trailer.cs` does |
| A truck that stops on soft ground can never drive out again | The ground slows the wheels with brake torque, and Unity holds a braked wheel that stands still. Push against the movement of the body instead, as `Wheel.cs` does in mud |
| The ground covers a road or another low model, but only from far away | Unity draws a Terrain more roughly in the distance. Set **Pixel Error** of the Terrain to 1, as `LoopTestBuilder.cs` does |
| The command line says another Unity has the project open | Close the project in Unity, or use another copy of the repo |

## Blender

| Problem | Cause and fix |
|---------|---------------|
| New truck or trailer parts have names that end in `.001` | The old model was still in the file. Delete it and purge unused data, as in [Build a truck again](03-truck-models.md#build-a-truck-again) |
| A truck faces backwards in Unity, or a part such as the tailgate floats away from it | The parts were turned twice, or not at all. Export with `export_vehicles.py`, not by hand, and keep **Bake Axis Conversion** off in the import settings |
| The hit boxes do not show | Their collection is hidden. Click the eye icon next to `Hitboxes` in the Outliner |

## Pipeline

| Problem | Cause and fix |
|---------|---------------|
| **Unity tests** stays queued | The runner is off. Start `D:\actions-runner\run.cmd` |
| `The runner has received a shutdown signal` | The runner was stopped during the job. Start it, then rerun the failed job on GitHub |
| `missing .meta` | Open the project in Unity so it makes the file, then commit it |
| `.meta without its asset` | Delete the `.meta` file, or commit the asset it belongs to |
| `broken link` | The file or heading in the link was moved or renamed. Fix the link, or run `git add` if the file is new |
| `should have been a pointer` | The file skipped Git LFS. Run `git add --renormalize .`, then commit |
| Unity is not found | The `UNITY` path in the workflow files does not match the installed version |
| `TimeStamp validation failed` | A Unity job ran on GitHub's servers. It must use `runs-on: [self-hosted, unity]` |

## Still stuck

Read the Unity log. In the editor, open **Window > General > Console**. From the command line, open the file you gave to `-logFile`. The first error is usually the real one.

Next: [Cargo design](11-cargo-design.md)
