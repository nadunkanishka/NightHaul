# 1. Setup

[All guides](README.md)

## What you need

| Tool | Version | Needed for |
|------|---------|------------|
| Windows | 10 or 11 | Everything |
| [Git](https://git-scm.com/) and [Git LFS](https://git-lfs.com/) | Any recent version | Everything |
| [Unity Hub](https://unity.com/download) and Unity | 6000.6.7f1 exactly | Everything |
| [Blender](https://www.blender.org/download/) | 5.2 | Only to change models |
| [Python](https://www.python.org/downloads/) | 3 | Only to run the project checks yourself |
| [GitHub CLI](https://cli.github.com/) | Any recent version | Opening pull requests, and the runner PC |

A free Unity Personal licence is enough.

## Install the project

1. Install Git, Git LFS and Unity Hub.
2. In Unity Hub, sign in and install Unity 6000.6.7f1.
3. Turn on Git LFS. You do this once per computer:

   ```
   git lfs install
   ```

4. Clone the repo:

   ```
   git clone https://github.com/nadunkanishka/NightHaul.git
   ```

5. In Unity Hub, click **Add** and choose the `NightHaul` folder.
6. Open the project. The first time is slow, because Unity imports every asset.

## Drive the truck

1. In Unity, open `Assets/Scenes/DriveLoop.unity`.
2. Press **Play**.
3. Hold **W** to drive off.

| Action | Keyboard | Gamepad |
|--------|----------|---------|
| Throttle | W / Up | Right trigger |
| Brake (hold when stopped to reverse) | S / Down | Left trigger |
| Steer | A, D / Left, Right | Left stick |
| Chase or cab camera | C | Y / Triangle |
| Look around | Hold right mouse and drag | Right stick |
| Reset upright | R | Select |
| Hitch or unhitch the trailer | H | X / Square |

## Check that it works

Run the EditMode tests: **Window > General > Test Runner**, open the **EditMode** tab, click **Run All**. All of them should pass. More in [Testing](07-testing.md).

Next: [Project structure](02-project-structure.md)
