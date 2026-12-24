# 7. Testing

[All guides](README.md)

## Run the tests in Unity

1. Open **Window > General > Test Runner**.
2. Open the **EditMode** or **PlayMode** tab.
3. Click **Run All**.

## Run them from PowerShell

Close the project in Unity first. Only one Unity can have it open.

```
Start-Process -Wait "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" "-batchmode -projectPath . -runTests -testPlatform EditMode -testResults EditMode.xml -logFile EditMode.log"
```

For the driving tests, change `EditMode` to `PlayMode` in all three places. The result is in the `.xml` file. Do not commit it or the `.log` file.

## Run the project checks

These need only Python and Git:

```
python Tools/check_project.py
```

They look for:

- Missing `.meta` files, and `.meta` files whose asset is gone
- Two assets with the same GUID
- Broken JSON or Python files
- Leftover merge conflict markers
- Files that should be in Git LFS and are not

Only files that Git tracks are checked, so run `git add` first.

## What the tests cover

| EditMode test | Checks |
|---------------|--------|
| `GearboxTests` (4 tests) | Reverse, shifting up and down, waiting between shifts |
| `RoadTextureTests` | Every road material has its textures |
| `CargoModelTests` (11 tests) | Each load has its parts and stands on its base, and the lowboy has a cargo mount |
| `TrailerPrefabTests` | The egg trailer has its hitch, wheels and 21 egg colliders. The animals fit in the pen trailer's stalls, and its prefab carries three |

| PlayMode test | Checks |
|---------------|--------|
| `TruckAndTrailerDriveTurnAndReverse` | Driving, turning and reversing with a trailer |
| `ResetPutsRolledRigBackOnItsWheels` | R works after a crash |
| `GearboxShiftsCleanly` | Reaches top gear without hunting |
| `FullLockAtSpeedDoesNotRollOver` | A hard turn at 40 km/h does not tip the rig |
| `LoopLapTakesAboutTwoMinutes` | A computer driver finishes a full lap and stays on the road |
| `TrailerUnhitchesAndHitchesAgain` | Park, drive off, back up, hitch |
| `TrailerHitchesAtAnAngle` | Hitching at 30 degrees is smooth |
| `HitchesATrailerFromTheYard` | Swapping to the box trailer and to the pen trailer |

Not covered: how things look, sound, the menus Unity adds, real gamepads and frame rate. Check those by playing.

Next: [Git and releases](08-git-and-releases.md)
