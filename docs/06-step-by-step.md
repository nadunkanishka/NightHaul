# 6. Step-by-step guides

[All guides](README.md)

- [Change how the truck feels](#change-how-the-truck-feels)
- [Change the road](#change-the-road)
- [Add more trees or rocks](#add-more-trees-or-rocks)
- [Add a new prop](#add-a-new-prop)
- [Add a new trailer](#add-a-new-trailer)
- [Add a new control](#add-a-new-control)
- [Add a test](#add-a-test)
- [Upgrade Unity](#upgrade-unity)

Start each one on a new branch, as in [Git and releases](08-git-and-releases.md#make-a-change).

## Change how the truck feels

1. Open `Assets/Prefabs/Truck_Cab.prefab` and select the root object.
2. Change a value on `TruckController`. The [tuning table](03-truck-and-trailers.md#tuning-the-truck) says what each one does.
3. Open `DriveTest`, press **Play** and drive.
4. When you like it, copy the value into the defaults in `Assets/Scripts/Truck/TruckController.cs`.
5. Click **Night Haul > Build Drive Test**.
6. Run the PlayMode tests. They catch a truck that rolls over, hunts between gears or cannot finish a lap.

## Change the road

1. Open `Assets/Scripts/Editor/DriveLoopBuilder.cs`.
2. Edit `Half`, using the [road symbols](04-scenes-and-roads.md#the-road-text).
3. Check that the curves add up to 180 degrees to the left. Left curves add, right curves subtract.
4. Check that `BlendIn` and `BlendOut` still point at the right tiles. The blend tiles that exist are a straight for gravel to mud, and a left 15 degree curve for mud to gravel. Any other shape needs a new entry in `BLENDS` in `build_roads.py`.
5. Click **Night Haul > Build Drive Loop**.
6. Run the PlayMode tests. The lap test expects a lap of 100 to 140 seconds and a hill of more than 10 m, so a very different road needs new numbers there.

## Add more trees or rocks

1. Open `Assets/Scripts/Editor/DriveLoopBuilder.cs` and find the `Scatter(` lines.
2. Change the first number, which is how many to place. To make one kind more common, list its name more than once.
3. Click **Night Haul > Build Drive Loop**.
4. Press **Play** and check that the game still runs smoothly.

## Add a new prop

1. In `Tools/Blender/build_props.py`, write a `build_...` function. Copy a similar one, such as `build_stump`.
2. Add it to `PROPS`, with a name that starts with `Prop_`.
3. If it needs more than 2,000 triangles, add the name to `BIG`.
4. Add it to `FOREST_LAYOUT` or `ROADSIDE_LAYOUT` with a free position. The script fails at the end without this.
5. Leave out the `Collider` part if the truck should drive through it.
6. [Build the models](05-3d-assets.md#build-the-models) and look at the preview pictures.
7. Add the name to a `Scatter(` line in `DriveLoopBuilder.cs`.
8. Click **Night Haul > Build Drive Loop**.

## Add a new trailer

1. In `Tools/Blender/build_truck.py`, write a `build_...` function. Copy a similar one, such as `build_lowboy`. Keep the `trailer_common` call, which adds the wheels, legs and lights.
2. Add it to `TRAILERS`, **before** `Trailer_Eggs`. The egg close-up pictures use the last one in the list.
3. [Build the models](05-3d-assets.md#build-the-models).
4. In `Assets/Scripts/Editor/DriveTestBuilder.cs`, add the name and its loaded mass in kg to `Trailers`.
5. In `Assets/Scripts/Editor/DriveLoopBuilder.cs`, raise `YardFar` by 5.5. The yard has room for five parked trailers, 5.5 m apart.
6. [Rebuild both scenes](04-scenes-and-roads.md#rebuild-the-scenes).
7. Press **Play**, hitch the new trailer and drive it.

## Add a new control

1. In Unity, double-click `Assets/InputSystem_Actions.inputactions`.
2. Select the `Truck` map and add an action, such as `Horn`.
3. Add a keyboard and a gamepad binding, then click **Save Asset**.
4. In your script, get the action in `Awake`:

   ```csharp
   hornAction = InputSystem.actions.FindAction("Truck/Horn", true);
   ```

5. Use it in `Update`:

   ```csharp
   if (hornAction.WasPressedThisFrame()) PlayHorn();
   ```

6. Add the control to the tables in [Setup](01-setup.md#drive-the-truck) and the [main README](../README.md).

`TruckController` turns the whole `Truck` map on, so you do not need to enable the action yourself.

## Add a test

1. Pick the kind. Use EditMode for plain logic and prefab checks. Use PlayMode for anything that needs physics or a running scene.
2. Add a method to a file in `Assets/Tests/EditMode` or `Assets/Tests/PlayMode`. Copy a similar one.
3. Mark it `[Test]` in EditMode, or `[UnityTest]` in PlayMode.
4. Give it a name that says what must be true, such as `BrakeWhileMovingDoesNotSelectReverse`.
5. Run it once with the code broken on purpose, to see that it fails.

In PlayMode, `Hold(Key.W)` presses keys and `Hold()` lets go. Tests run faster than real time.

## Upgrade Unity

1. Install the new version in Unity Hub, on your PC and on the runner PC.
2. On a new branch, open the project with it and let it convert.
3. Change the `UNITY` path in `.github/workflows/ci.yml` and `.github/workflows/release.yml`.
4. Replace the old version number in the main README and in these guides.
5. Run all tests, then open a pull request.
