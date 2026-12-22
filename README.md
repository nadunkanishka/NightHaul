# Night Haul

A co-op night trucking horror game, made in Unity 6.6 (6000.6.7f1, URP).

## Setup

1. Install Git and Git LFS.
2. Clone the repo: `git clone https://github.com/nadunkanishka/NightHaul.git`
3. Run `git lfs install` once on your computer.
4. Open the folder in Unity Hub with Unity 6.6 (6000.6.7f1).

Big files (images, models, audio) are stored with Git LFS. See `.gitattributes`.

## Branches

- `main`: released versions only. Every version tag points to a commit on `main`.
- `dev`: work in progress. This is the default branch.
- Feature branches such as `feat/truck-physics` or `fix/log-jitter` start from `dev` and merge back through a pull request.

## Versions

Versions follow [Semantic Versioning](https://semver.org/) and track the project phases:

| Version | Milestone |
|---------|-----------|
| `v0.1.0` | 1 Driving prototype |
| `v0.2.0` | 2 Co-op prototype |
| `v0.3.0` | 3 One complete night |
| `v0.4.0` | 4 Store page and demo |
| `v0.5.0` | 5 Full production |
| `v1.0.0` | 6 Release |

Bump the last number (`v0.1.1`) for fixes and small updates between milestones.
Versions below `v1.0.0` are marked as pre-releases on GitHub.

## Making a release

1. On `dev`, move the `[Unreleased]` notes in `CHANGELOG.md` under the new version (through a pull request).
2. Merge `dev` into `main` through a pull request.
3. Tag `main` and push the tag:

   ```
   git switch main
   git pull
   git tag -a v0.1.0 -m "v0.1.0: driving prototype"
   git push origin v0.1.0
   ```

4. The `Release` GitHub Action creates the release with notes from the merged pull requests, then builds the game for Windows and attaches the zip.

## Pipeline

The `CI` GitHub Action runs on every pull request:

- **Project checks** (on GitHub): missing or orphaned `.meta` files, duplicate GUIDs, broken JSON or Python, conflict markers, and files that should be in Git LFS. Run the same checks locally with `python Tools/check_project.py`.
- **Unity tests** (on our own PC): the EditMode and PlayMode tests.

Unity rejects free Personal licences on GitHub's machines, so the Unity tests and the Windows build run on a PC with Unity installed, through a GitHub self-hosted runner. While that PC is off or the runner is closed, these jobs wait in the queue; GitHub cancels them after 24 hours.

After a Unity upgrade, change the `UNITY` path in `.github/workflows/ci.yml` and `.github/workflows/release.yml`.

Set up the runner once, on a PC with Unity, Git LFS and the [GitHub CLI](https://cli.github.com/), signed in as the Windows user who has the Unity licence:

1. On GitHub, open the repo's **Settings > Actions > Runners** and click **New self-hosted runner**.
2. Choose **Windows** and **x64**, then run the **Download** commands shown there in PowerShell. Use the folder `D:\actions-runner`.
3. Run the `config.cmd` command shown there with ` --labels unity --unattended` added at the end.
4. Start the runner with `D:\actions-runner\run.cmd` and leave its window open.
5. Make it start, minimised, each time you sign in to Windows:

   ```
   Set-Content "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\github-runner.cmd" 'start "GitHub runner" /min D:\actions-runner\run.cmd'
   ```

## Drive test

`Assets/Scenes/DriveTest.unity` is a flat test ground with the drivable cab and the log trailer hitched to it.

| Action | Keyboard | Gamepad |
|--------|----------|---------|
| Throttle | W / Up | Right trigger |
| Brake (hold when stopped to reverse) | S / Down | Left trigger |
| Steer | A, D / Left, Right | Left stick |
| Chase or cab camera | C | Y / Triangle |
| Look around | Hold right mouse and drag | Right stick |
| Reset upright | R | Select |
| Unhitch or hitch the trailer | H | X / Square |

To unhitch, stop and press the button: the trailer lowers its legs, then lets go.
To hitch, back the cab under the trailer and stop. The text at the top left shows how far the kingpin is, and says when the button will work.

Input lives in the `Truck` map of `Assets/InputSystem_Actions.inputactions`.
Truck tuning (torque, gears, brakes, steering) is on the `TruckController` component of `Assets/Prefabs/Truck_Cab.prefab`.
The trailer's mass and suspension are on `Assets/Prefabs/Trailer_Log.prefab`; the hitch joint is set up by the builder.
The builder also makes `Assets/Prefabs/Trailer_Eggs.prefab`, a short single-axle trailer carrying 21 giant eggs. Each egg is its own object with its collider under it, so a later script can let them roll off.

Both drive scenes start with the log trailer hitched and the other four trailers (box, tank, lowboy, eggs) parked side by side in a yard on their landing legs. To swap:

1. Stop and press **H** to unhitch. The trailer lowers its legs, then lets go.
2. Back the cab under the nose of another trailer. With nothing hitched, the text at the top left shows how far the kingpin of the trailer straight behind you is.
3. Stop and press **H** to hitch it, then drive off.
Trailer colliders sit on the `Trailer` layer and wheel colliders on the `Wheels` layer, which ignore each other so the cab's rear wheels are not blocked by the trailer nose.

To rebuild the cab prefab and the scene after the truck model changes, use the menu **Night Haul > Build Drive Test**, or run:

```
& "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" -batchmode -quit -projectPath . -executeMethod NightHaul.EditorTools.DriveTestBuilder.Build
```

Tests run in **Window > General > Test Runner**, or from the command line (replace `EditMode` with `PlayMode` for the drive test):

```
& "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" -batchmode -projectPath . -runTests -testPlatform EditMode -testResults results.xml
```

## Drive loop

`Assets/Scenes/DriveLoop.unity` is a 1.4 km loop road with a hill and a mud patch. The controls are the same as in the drive test.

The scene is generated, so changes made to it by hand are lost at the next build. To change the road, edit the layout in `Assets/Scripts/Editor/DriveLoopBuilder.cs`, then use the menu **Night Haul > Build Drive Loop**, or run:

```
& "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" -batchmode -quit -projectPath . -executeMethod NightHaul.EditorTools.DriveLoopBuilder.Build
```

Tyre grip on mud is the static friction of `Assets/Art/Materials/Mud.physicMaterial` (1 is full grip). Rebuilding resets it to `MudGrip` in the builder.
The terrain in `Assets/Terrain/` is binary and stored with Git LFS.

## Building 3D assets

Models are built by Python scripts in `Tools/Blender/`, run by Blender 5.2 with no UI.

1. Install Blender 5.2.
2. From the repo root, run a build script, for example:

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/build_truck.py
   ```

3. The script writes FBX files to `Assets/Art/Models/` and preview renders to `Tools/Blender/previews/`.
   It stops with an error if a model goes over its triangle budget or the exported FBX does not match what was built.

Scripts:

- `build_truck.py`: the truck cab and trailers.
- `build_roads.py`: the road tiles and their textures. A new `Road_*.fbx` needs **Search textures globally** (`searchTexturesGlobally: 1` in its `.meta`), or Unity shows it without textures.
- `build_props.py`: trees, rocks, logs, ground cover and roadside props. Run it after the other two: its previews use their models.

Conventions: 1 unit = 1 metre, models face forward (+Z in Unity), wheel pivots sit at the axle centre.
