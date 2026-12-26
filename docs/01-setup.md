# 1. Setup

[All guides](README.md)

## What you need

| Tool | Version | Needed for |
|------|---------|------------|
| Windows | 10 or 11 | Everything |
| [Git](https://git-scm.com/) and [Git LFS](https://git-lfs.com/) | Any recent version | Everything |
| [Unity Hub](https://unity.com/download) and Unity | 6000.6.7f1 exactly | Everything |
| [Visual Studio](https://visualstudio.microsoft.com/) with the **Game development with Unity** workload, or another C# editor | Any recent version | Writing code |
| [Blender](https://www.blender.org/download/) | 5.2 | Only to open or change the [truck](03-truck-models.md), [trailer](14-trailer-models.md) and [cargo models](15-cargo-models.md), or build the [nature models](13-nature-models.md), [road tiles](18-road-tiles.md) or [roadside props](19-roadside-props.md) again |
| [Python](https://www.python.org/downloads/) | 3 | Only to run the project checks yourself, or update the [asset sheets](17-asset-sheets.md#update-the-sheets) |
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

There is no game to play yet, but you can [drive the trucks](16-driving.md#try-it).

## Check that it works

Run the PlayMode tests: **Window > General > Test Runner**, open the **PlayMode** tab, click **Run All**. All of them should pass, with a green tick each. More in [Testing](07-testing.md).

<img src="images/unity-tests-play.jpg" alt="Unity's Test Runner on the PlayMode tab, with a green tick and no failed tests" width="100%">

Next: [Project structure](02-project-structure.md)
