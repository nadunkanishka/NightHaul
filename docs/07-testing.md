# 7. Testing

[All guides](README.md)

## Run the tests in Unity

1. Open **Window > General > Test Runner**.
2. Open the **EditMode** or **PlayMode** tab.
3. Click **Run All**.

A green tick means the test passed. Click a red one to read why it failed.

<img src="images/unity-tests-edit.jpg" alt="Unity's Test Runner on the EditMode tab, with 151 tests passed and none failed" width="100%">

## Run them from PowerShell

Close the project in Unity first. Only one Unity can have it open.

```
Start-Process -Wait "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" "-batchmode -projectPath . -runTests -testPlatform EditMode -testResults EditMode.xml -logFile EditMode.log"
```

For the PlayMode tests, change `EditMode` to `PlayMode` in all three places. The result is in the `.xml` file. Do not commit it or the `.log` file.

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
- Broken links between the Markdown files, and to their pictures
- Files that should be in Git LFS and are not

Only files that Git tracks are checked, so run `git add` first.

## Check the Blender models

The [trucks](03-truck-models.md#check-the-trucks), the [trailers](14-trailer-models.md#check-the-trailers) and the [cargo](15-cargo-models.md#check-the-cargo) have their own checks, which need Blender. The pipeline runs all three on every pull request. The [asset review](20-asset-review.md) lists the faults they look for, and why.

The [nature models](13-nature-models.md#build-them-again), the [road tiles](18-road-tiles.md) and the [roadside props](19-roadside-props.md) are checked when their scripts make them. Their Blender files are not in Git, so the pipeline cannot check those.

## What the tests cover

| PlayMode test | Checks |
|---------------|--------|
| `FirstSceneOpensWithACamera` | The first scene in the build list opens and has a camera |
| `DriveInto` | A dump truck drives at each nature model and roadside prop at 36 km/h. Solid ones stop it, and soft plants, reflector posts and wires do not slow it |
| `SceneHasEveryModelAndCanBeDriven` | `NatureTest` has all 150 models, and the W key drives the dump truck |
| `StandsLevelAndStill` | Each truck stands level at the right height and does not creep |
| `SpeedsUpSlowlyThenStops` | Each truck takes 8 to 20 seconds to 50 km/h, reaches 80 km/h, drives straight and stops |
| `BrakesFirstThenReverses` | Holding S brakes, then reverses at 12 km/h |
| `FullLockTurnsWithoutTipping` | Full steering turns each truck and does not tip it, slow or at top speed |
| `EachSurfaceGripsDifferently` | From carpet to gravel, dirt and mud, a semi needs further to stop and slides more in a bend |
| `HandbrakeStopsIt` | The handbrake stops each truck, even at full throttle |
| `LoadStaysInTheBedOnACarefulDrive` | Six crates stay in the bed of each dump truck |
| `SceneCanBeDriven` | In `DriveTest`, keys 1 to 5 choose a truck or the tractor, and W and D drive it |
| `DrivesTurnsAndStops` | The tractor stands still, reaches 30 km/h, turns without tipping, stops and reverses |
| `DrivesOntoTheLowboyAndOffAgain` | The tractor drives up the ramps into the low deck, stands still there, and backs out. Also with half the pedal, and after a stop halfway up |
| `RampsWaitForWhatIsInTheirWay` | The ramps do not come down on the tractor |
| `SemiWaitsUntilTheRampsAreUp` | A semi opens the ramps of its trailer, and does not drive off with them down |
| `SceneTractorCanBeLoaded` | In `DriveTest` and in the yard of `LoopTest`, 5, G and W put the tractor on the lowboy |
| `DuckStandsOnTheLowboy`, `MilkStandsOnTheLowboy`, `EggsLieInTheirNests` | Each load stands still on its parked trailer: the duck, the carton with the bottle behind it, and all eight eggs |
| `LogStaysBetweenThePosts` | One log of each kind stays on the log trailer |
| `ParkedTrailerStandsStill` | Each trailer stands level on its legs and wheels and does not creep |
| `HitchesAndPulls` | Both semis back up to each of the eight trailers, hitch it, pull it, turn both ways and stop, and the pin stays in the hitch |
| `FullLockDoesNotTipIt` | Full steering tips no empty trailer, slow or at top speed, on gravel or on carpet road |
| `ReversesAndFoldsWithoutTrouble` | Each trailer reverses, and folds up to 85 degrees without breaking loose |
| `ParksOneTrailerAndTakesAnother` | A trailer is let go only when the truck stands still, stays where it is, and another can be hitched |
| `HitchesOnlyInReach` | A trailer that is too far away or too crooked is not hitched |
| `DumpTruckHasNoHitch` | A dump truck cannot take a trailer |
| `SceneTrailerCanBeHitched` | In `DriveTest` and in the yard of `LoopTest`, S and H fetch a trailer, W pulls it, and 1 puts both back |
| `PullsATrailerAroundTheLoop` | Both semis pull each of the eight trailers around the whole test road in 90 to 150 seconds. They stay on the road and upright, and the trailer stays hitched |
| `DumpTruckDrivesAroundTheLoop` | The same for both dump trucks, without a trailer |
| `PropsStandBesideTheRoad` | In `LoopTest`, all 18 roadside props are there, stand on the ground and leave the road free. The guardrail and the wires have no gaps |
| `StartsAgainOnTheHillAndInTheMud` | A semi with the lowboy stops on the hill and in the mud, does not roll away, and gets going again |
| `MudIsSlowerAndSlippery` | In mud a truck speeds up slower and needs further to stop |
| `ComesBackAfterARollover` | From its side or its roof, a semi and its trailer come back upright on the road, still hitched, and drive on |
| `ComesBackBesideAParkedTrailerNotInsideIt` | A truck does not come back in a place where something stands |
| `HoldingRBringsItBack` | Holding R for 2 seconds works, and a short press does nothing |
| `EveryModelIsInTheScene` | `LoopTest` has every truck, trailer, load, road tile, roadside prop and nature model that is in Unity |
| `ForestStandsBesideTheRoad` | The nature models in `LoopTest` stand on the ground, and not on a road |
| `LoadsStandStillInTheYard` | The row of loads in `LoopTest` does not roll or fall |
| `VSitsInTheDriversSeat` | V puts the camera in the driver's seat of each truck and the tractor, and V again brings back the chase camera and switches the mirrors off |
| `MouseLooksAround` | In the cab, the mouse turns the view the right way and stops at the limits |
| `MouseLooksAroundOutside` | Outside, the mouse moves the camera all the way around the truck, never under the ground, and V twice puts it back |
| `MirrorsShowWhatIsBehind` | A box behind one side of the truck shows in the door mirror of that side only |
| `InsideMirrorShowsWhatIsBehindTheCab` | The mirror inside a semi shows a box behind the cab |
| `SteeringWheelAndNeedlesMove` | In each truck and the tractor, the steering wheel turns the right way, the speed gauge shows the real speed, the engine gauge moves and the fuel gauge does not |

| EditMode test | Checks |
|---------------|--------|
| `All150ModelsAreHere` | No nature model is missing |
| `All26TilesAreHere` | No road tile is missing |
| `TileIsSetUp` | Each road tile has its material, distance versions, ground to drive on, grip and mud, and its `End` is in the right place |
| `All18PropsAreHere` | No roadside prop is missing |
| `PropIsSetUp` | Each roadside prop has its materials, distance versions and hit boxes, and its `End` is in the right place |
| `MirrorTurnsThePictureAround` | The mirrors of each truck and the tractor show left and right the way a real mirror does |
| `ModelIsSetUp` | Each nature model has its material, distance versions, wind data and hit boxes, and stands on the ground. Each truck and trailer has its materials, distance versions, hit boxes, wheels and seats, and every part is in its place |
| `TractorIsSetUp` | The same for the tractor |
| `LoadIsSetUp` | The duck, the eggs, the milk and the logs have their materials, hit boxes, size and weight |
| `CrackedEggHasThreeLooseParts` | Both shells and the yolk are separate, each with its own hit box |
| `DuckCanBeDented` | The dents of the duck came along from Blender |
| `PrefabIsReadyToDrive`, `PrefabIsReadyToPull` | Each truck and trailer prefab has its weight and scripts |
| `RampReachesTheGround`, `BoxDoorOpensBackwards` | The ramps, gates and doors of the trailers are on the right hinges |

Next: [Git and releases](08-git-and-releases.md)
