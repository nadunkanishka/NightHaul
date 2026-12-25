# 6. Step-by-step guides

[All guides](README.md)

- [Add a script](#add-a-script)
- [Add a new control](#add-a-new-control)
- [Add a test](#add-a-test)
- [Upgrade Unity](#upgrade-unity)
- [Change how a truck drives](16-driving.md#change-how-a-truck-drives)
- [Build a truck again](03-truck-models.md#build-a-truck-again)
- [Export the trucks to Unity](03-truck-models.md#export-the-trucks)
- [Build a trailer again](14-trailer-models.md#build-a-trailer-again)
- [Check the trailers](14-trailer-models.md#check-the-trailers)
- [Build a load of cargo again](15-cargo-models.md#build-a-load-again)
- [Check the cargo](15-cargo-models.md#check-the-cargo)
- [Build the nature models again](13-nature-models.md#build-them-again)
- [Build a road from tiles](18-road-tiles.md#build-a-road-by-hand)
- [Make a release](08-git-and-releases.md#making-a-release)
- [Set up the runner PC](09-pipeline.md#set-it-up)
- [Add a decision](12-decisions.md#add-a-decision)

Start each one on a new branch, as in [Git and releases](08-git-and-releases.md#make-a-change).

## Add a script

1. In Unity, right-click `Assets/Scripts` and create a C# script. Name it after what it does, such as `TruckHorn`.
2. Put the class in the namespace `NightHaul`:

   ```csharp
   using UnityEngine;

   namespace NightHaul
   {
       public class TruckHorn : MonoBehaviour
       {
       }
   }
   ```

3. Comment why, not what. See [Comments in code](README.md#comments-in-code).
4. [Add a test](#add-a-test) for its logic.
5. Commit the script together with its `.meta` file.

## Add a new control

1. In Unity, double-click `Assets/InputSystem_Actions.inputactions`.
2. Select the `Truck` map for driving, or `Player` for walking, and add an action, such as `Horn`.
3. Add a keyboard and a gamepad binding, then click **Save Asset**.

   <img src="images/unity-input-actions.jpg" alt="Unity's Input Actions window, with the Player map and its actions" width="100%">

4. In your script, get the action in `Awake`:

   ```csharp
   hornAction = InputSystem.actions.FindAction("Truck/Horn", true);
   ```

5. Use it in `Update`:

   ```csharp
   if (hornAction.WasPressedThisFrame()) PlayHorn();
   ```

6. Add the control to the table in [Driving](16-driving.md#try-it).

Unity turns these actions on when the game starts, so you do not need to enable them yourself.

## Add a test

1. Pick the kind. Use EditMode for plain logic. Use PlayMode for anything that needs physics or a running scene.
2. Add a method to a file in `Assets/Tests/EditMode` or `Assets/Tests/PlayMode`.
3. Mark it `[Test]` in EditMode, or `[UnityTest]` in PlayMode.
4. Give it a name that says what must be true, such as `FirstSceneOpensWithACamera`.
5. Run it once with the code broken on purpose, to see that it fails.

## Upgrade Unity

1. Install the new version in Unity Hub, on your PC and on the runner PC.
2. On a new branch, open the project with it and let it convert.
3. Change the `UNITY` path in `.github/workflows/ci.yml` and `.github/workflows/release.yml`.
4. Replace the old version number in the main README, in these guides and in the paths on the [Testing](07-testing.md) page.
5. Run all tests, then open a pull request.

Next: [Testing](07-testing.md)
