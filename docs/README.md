# Night Haul technical docs

Everything needed to set up, understand, change, test and release the game. For what the game is, see the [main README](../README.md).

## Introduction

Night Haul is a Unity 6.6 project (6000.6.7f1, URP) written in C#. Three ideas explain most of it:

1. **Models are made by code.** Python scripts in `Tools/Blender/` build every truck, trailer, road tile and prop, and export them as FBX files. Nobody edits models by hand.
2. **Scenes are made by code.** Two menu items in Unity turn those models into prefabs and playable scenes. Changes made to those scenes by hand are lost at the next build.
3. **Every pull request is tested.** The pipeline checks the project files and runs the Unity tests before anything reaches `dev`.

```mermaid
flowchart LR
    A["Blender scripts<br>Tools/Blender"] --> B["FBX models and textures<br>Assets/Art"]
    B --> C["Scene builders<br>Night Haul menu"]
    C --> D["Prefabs and scenes<br>Assets/Prefabs, Assets/Scenes"]
    D --> E["Tests<br>Assets/Tests"]
    E --> F["Pull request to dev"]
    F --> G["Release from main"]
```

The game is at the driving prototype stage. Co-op, night lighting, loose cargo, roles and scares are planned and not built. Guide 11 has the design for cargo and nights. The other guides cover only what exists.

## Guides

| # | Guide | Read it to |
|---|-------|------------|
| 1 | [Setup](01-setup.md) | Install everything and drive the truck for the first time |
| 2 | [Project structure](02-project-structure.md) | Find your way around the folders, code and conventions |
| 3 | [Truck and trailers](03-truck-and-trailers.md) | Understand and tune the driving |
| 4 | [Scenes and roads](04-scenes-and-roads.md) | Understand and rebuild the test ground and the forest loop |
| 5 | [3D assets](05-3d-assets.md) | Build models and textures with Blender |
| 6 | [Step-by-step guides](06-step-by-step.md) | Add a trailer, prop, control, test and more |
| 7 | [Testing](07-testing.md) | Run the tests and know what they cover |
| 8 | [Git and releases](08-git-and-releases.md) | Branch, open a pull request, release a version |
| 9 | [Pipeline](09-pipeline.md) | Understand CI and set up the runner PC |
| 10 | [Troubleshooting](10-troubleshooting.md) | Fix a known problem |
| 11 | [Cargo design](11-cargo-design.md) | See the plan for cargo, pay, nights and endings |

New here? Read 1, 2 and 6.

## Keeping these docs right

Change the guide in the same pull request as the thing it describes. The main README is only for the game itself.
