# 13. Nature models

[All guides](README.md)

There are 150 trees, plants, rocks, stumps and logs. They are in Unity, with hit boxes and distance versions. They stand along the [test road](16-driving.md#the-test-road). No game scene uses them yet.

<img src="images/nature-day.jpg" alt="Trees, rocks, a log and plants around the blue dump truck" width="640">

[See all 150 with their names](images/nature-all.jpg)

## What there is

| Kind | Names | Versions |
|------|-------|----------|
| Trees with leaves | `CommonTree`, `BirchTree`, `Willow`, 1 to 5 | Green, `Autumn`, `Snow`, `Dead`, `Dead_Snow` |
| Pines | `PineTree`, 1 to 5 | Green, `Autumn`, `Snow` |
| Palms and cactus | `PalmTree` 1 to 4, `Cactus` 1 to 5, `CactusFlowers` 2 to 5, `CactusFlower_1` | |
| Bushes | `Bush` 1 and 2 | Green, `BushBerries`, `Snow` |
| Small plants | `Grass`, `Grass_2`, `Grass_Short`, `Flowers`, `Lilypad`, `Plant` 1 to 5 | |
| Crops | `Corn` 1 and 2, `Wheat` | |
| Rocks | `Rock` 1 to 7 | Bare, `Moss`, `Snow` |
| Dead wood | `TreeStump`, `WoodLog` | Bare, `Moss`, `Snow` |

## Use one in a scene

Drag the `.fbx` file from `Assets/Models/Nature` into the scene. Everything is already set up:

- **Material:** all 150 share `M_Nature` and one small colour picture, `T_Nature_Palette`.
- **Hit boxes:** 130 models are solid. The truck drives through bushes, grass, crops, flowers, lily pads, the small plants and `CactusFlower_1`.
- **Distance versions:** each model has 3 or 4, and changes to a simpler one as it gets smaller on the screen. A model disappears when it covers less than 1.5% of the screen height. At the PC quality setting that is about 1.3 km for a tall pine and 70 m for grass. The far versions of thin plants have thicker stems on purpose. A stem thinner than a pixel breaks into dashes.
- **Wind:** plants carry wind data in their vertex colours. Red is how far a point bends, green is leaf flutter, and blue gives each clump its own timing. No shader uses it yet, so nothing moves.

`Assets/Scripts/Editor/NatureImport.cs` does this setup when Unity imports a model. After you change that file, raise the number in `GetVersion`, or Unity keeps the models it has already imported.

## Try them with a truck

1. Open `Assets/Scenes/NatureTest.unity`. All 150 models stand along a straight road.
2. Press **Play**.
3. Drive the dump truck with **WASD** or the arrow keys. **Space** is the handbrake, **V** sits you in the cab, and **L** switches between day and night.

The name of the last part it hit is at the top of the screen. The headlights are only for this scene.

## Speed

Measured on 2026-12-25 in a Windows build at 1920x1080, on a laptop with an RTX 3050. The scene had 6,000 nature models and nothing else.

| | Average frames per second |
|---|---|
| Day | 208 |
| Night, with 2 headlights | 210 |
| Day, without the distance versions | 149 |

<img src="images/nature-night.jpg" alt="Trees and rocks at night, lit by headlights" width="640">

## Build them again

Python scripts in `Tools/Blender/Nature` make every shape. The Blender files they write are not in Git, because the scripts can make them again.

1. Make the Blender files. All 150 take a few minutes. They go to `Tools/Blender/build/Nature`. To make only some, add their names at the end, such as `-- Rock_1 PineTree_2`. This works for steps 2 and 3 too.

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Nature/nature.py
   ```

2. Check them. The last line must be `Q FAILED 0`.

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Nature/check.py
   ```

3. Export them to Unity.

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Nature/export.py
   ```

4. Open the project in Unity, then [run the tests](07-testing.md).

| Script | What is in it |
|--------|---------------|
| `nature.py` | The list of names, and the season colours |
| `trees.py`, `plants.py`, `rocks.py` | The shapes. Sizes are in tables such as `PINES` and `ROCKS` |
| `core.py` | Colours, shape tools, distance versions, hit boxes and wind |
| `check.py` | Looks for holes, loose parts, surfaces that face the wrong way, wrong origins, distance versions that are too heavy, and hit boxes that stick out |
| `export.py` | Writes the `.fbx` files |
| `review.py` | Makes a picture of some models beside a truck |
