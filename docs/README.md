# Night Haul technical docs

Everything needed to set up, understand, change, test and release the game. For what the game is, see the [main README](../README.md).

## Introduction

Night Haul is a Unity 6.6 project (6000.6.7f1, URP) written in C#. Every pull request is tested: the pipeline checks the project files and runs the Unity tests before anything reaches `dev`.

The game is being rebuilt from the start of the driving prototype. The project setup, the tests and the pipeline are in place, nine loads of cargo are ready in Blender, and four trucks, eight trailers, the old tractor, the duck, the eggs, the milk, the logs, 150 nature models, 26 road tiles and 18 roadside props are in Unity. All four trucks drive, the semis pull the trailers, and the tractor drives onto the lowboy, on a flat ground and around a looping test road. You can drive from the cab, with working mirrors and gauges. Guides 4, 5 and 11 describe the plan. The other guides cover only what exists.

```mermaid
flowchart LR
    A["Blender models<br>Tools/Blender"] -- all but some of<br>the cargo for now --> B["Unity project<br>Assets"]
    C["C# scripts<br>Assets/Scripts"] --> B
    B --> D["Tests<br>Assets/Tests"]
    D --> E["Pull request<br>to dev"]
    E --> F["Release<br>from main"]
```

The version from before the rebuild is saved in Git as the tag `before-rebuild`.

## Guides

| # | Guide | Read it to |
|---|-------|------------|
| 1 | [Setup](01-setup.md) | Install everything and check that it works |
| 2 | [Project structure](02-project-structure.md) | Find your way around the folders, code and conventions |
| 3 | [Truck models](03-truck-models.md) | See the four trucks, their parts and hit boxes, and build one again |
| 4 | [Game design](04-game-design.md) | See the plan for the crew, the driving and the look |
| 5 | [Roadmap](05-roadmap.md) | See every step from the empty project to the release |
| 6 | [Step-by-step guides](06-step-by-step.md) | Add a script, a control or a test, or upgrade Unity |
| 7 | [Testing](07-testing.md) | Run the tests and know what they cover |
| 8 | [Git and releases](08-git-and-releases.md) | Branch, open a pull request, release a version |
| 9 | [Pipeline](09-pipeline.md) | Understand CI and set up the runner PC |
| 10 | [Troubleshooting](10-troubleshooting.md) | Fix a known problem |
| 11 | [Cargo design](11-cargo-design.md) | See the plan for cargo, pay, nights and endings |
| 12 | [Decisions](12-decisions.md) | Learn why things are the way they are |
| 13 | [Nature models](13-nature-models.md) | See and use the trees, plants and rocks, and build them again |
| 14 | [Trailer models](14-trailer-models.md) | See the eight trailers, how they open, and check or build one again |
| 15 | [Cargo models](15-cargo-models.md) | See the nine loads, their moving parts, and check or build one again |
| 16 | [Driving](16-driving.md) | Drive the trucks, pull a trailer, load the tractor, and change the driving or the test road |
| 17 | [Asset sheets](17-asset-sheets.md) | See every model on its own page, with its status, and update the PDFs |
| 18 | [Road tiles](18-road-tiles.md) | See the road tiles, build a road from them, and make them again |
| 19 | [Roadside props](19-roadside-props.md) | See the guardrails, signs, reflector posts and utility poles, and make them again |
| 20 | [Asset review](20-asset-review.md) | See which models had loose parts or holes, how they were repaired, and how to review a new one |

New here? Read 1, 2 and 6 to work on the project, or 4, 11 and 5 to learn about the game.

## Keeping these docs right

**Every pull request updates all the docs it affects.** Before you open one, go through every row of this table. Say in the pull request which docs you changed, or that none needed it.

| What changed | Update |
|-----------------|--------|
| Something a player would notice | `[Unreleased]` in the [changelog](../CHANGELOG.md) |
| What the game is | The [main README](../README.md). It is only for the game itself |
| Tools or versions someone must install | [Setup](01-setup.md) |
| Folders, assemblies, packages or conventions | [Project structure](02-project-structure.md) |
| A truck model | [Truck models](03-truck-models.md) |
| How a truck or trailer drives, the controls or the test road | [Driving](16-driving.md) |
| A trailer model | [Trailer models](14-trailer-models.md) |
| A cargo model | [Cargo models](15-cargo-models.md) |
| A tree, plant or rock model | [Nature models](13-nature-models.md) |
| A road tile | [Road tiles](18-road-tiles.md) |
| A guardrail, sign, post or pole | [Roadside props](19-roadside-props.md) |
| A review of the models, or what counts as a fault | [Asset review](20-asset-review.md) |
| Any model, or the scene it is in | [Asset sheets](17-asset-sheets.md#update-the-sheets) |
| The plan for the crew, the driving or the look | [Game design](04-game-design.md) |
| A step or phase of the plan | [Roadmap](05-roadmap.md) |
| A task people will repeat | [Step-by-step guides](06-step-by-step.md) |
| Tests or project checks | [Testing](07-testing.md) |
| Branch rules, versions or releases | [Git and releases](08-git-and-releases.md) |
| Workflows or the runner | [Pipeline](09-pipeline.md) |
| The plan for cargo, pay, nights or endings | [Cargo design](11-cargo-design.md) |
| A choice that is hard to undo | [Decisions](12-decisions.md) |
| A fix for a problem that could come back | [Troubleshooting](10-troubleshooting.md) |

### Writing a guide

- Describe only what exists. Mark anything else as planned.
- Write each fact in one place, and link to it from the others.
- Use short sentences and plain words. Use numbered steps for anything done in order.
- Show each model from two sides, at an angle: one picture of the front and one of the back.
- Run every command before you write it down.
- Give a new part of the game its own guide, and add it to both tables on this page. Use the next free number.

The [project checks](07-testing.md#run-the-project-checks) fail when a link between these files is broken. They cannot tell when a sentence is out of date, so read the guide again after each change.

### Comments in code

- Say why, not what. Good names already say what.
- Comment a limit, a workaround or a number that looks odd.
- Put a `///` comment on a public class or method when its name does not say enough, such as its units or when to call it.
- Fix or delete a comment when the code under it changes.
