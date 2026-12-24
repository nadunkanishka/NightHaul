# Night Haul technical docs

Everything needed to set up, understand, change, test and release the game. For what the game is, see the [main README](../README.md).

## Introduction

Night Haul is a Unity 6.6 project (6000.6.7f1, URP) written in C#. Every pull request is tested: the pipeline checks the project files and runs the Unity tests before anything reaches `dev`.

The game is being rebuilt from the start of the driving prototype. The project setup, the tests and the pipeline are in place, and four truck models are ready in Blender. There is no road or cargo yet, and nothing to drive. Guide 11 has the design for cargo and nights. The other guides cover only what exists.

The version from before the rebuild is saved in Git as the tag `before-rebuild`.

## Guides

| # | Guide | Read it to |
|---|-------|------------|
| 1 | [Setup](01-setup.md) | Install everything and check that it works |
| 2 | [Project structure](02-project-structure.md) | Find your way around the folders, code and conventions |
| 6 | [Step-by-step guides](06-step-by-step.md) | Add a control or a test, or upgrade Unity |
| 7 | [Testing](07-testing.md) | Run the tests and know what they cover |
| 8 | [Git and releases](08-git-and-releases.md) | Branch, open a pull request, release a version |
| 9 | [Pipeline](09-pipeline.md) | Understand CI and set up the runner PC |
| 10 | [Troubleshooting](10-troubleshooting.md) | Fix a known problem |
| 11 | [Cargo design](11-cargo-design.md) | See the plan for cargo, pay, nights and endings |

New here? Read 1, 2 and 6.

## Keeping these docs right

Numbers 3 to 5 are free for the new truck, scene and model guides.

Change the guide in the same pull request as the thing it describes. The main README is only for the game itself.
