# 6. Step-by-step guides

[All guides](README.md)

- [Add a new control](#add-a-new-control)
- [Add a test](#add-a-test)
- [Upgrade Unity](#upgrade-unity)

Start each one on a new branch, as in [Git and releases](08-git-and-releases.md#make-a-change).

## Add a new control

1. In Unity, double-click `Assets/InputSystem_Actions.inputactions`.
2. Select the `Player` map and add an action, such as `Horn`.
3. Add a keyboard and a gamepad binding, then click **Save Asset**.
4. In your script, get the action in `Awake`:

   ```csharp
   hornAction = InputSystem.actions.FindAction("Player/Horn", true);
   ```

5. Use it in `Update`:

   ```csharp
   if (hornAction.WasPressedThisFrame()) PlayHorn();
   ```

6. Add the control to the [main README](../README.md).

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
4. Replace the old version number in the main README and in these guides.
5. Run all tests, then open a pull request.
