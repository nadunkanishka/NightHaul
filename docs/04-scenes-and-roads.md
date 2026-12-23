# 4. Scenes and roads

[All guides](README.md)

## The two scenes

| Scene | What it is | Menu item that builds it |
|-------|------------|--------------------------|
| `DriveTest` | A flat 1 km square with a post every 25 m, for testing the truck | **Night Haul > Build Drive Test** |
| `DriveLoop` | A 1.4 km forest loop with a 14 m hill and a mud patch | **Night Haul > Build Drive Loop** |

> [!WARNING]
> Both scenes are generated. Anything you change in them by hand is lost at the next build. Change the builder instead.

## Rebuild the scenes

Do this after a model or a builder changes.

1. Save your work in Unity.
2. Click **Night Haul > Build Drive Test**. This makes the cab and trailer prefabs, so it always goes first.
3. Click **Night Haul > Build Drive Loop**.
4. Run the tests.

To do the same without opening Unity, close the project and run these in PowerShell from the repo folder:

```
Start-Process -Wait "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" "-batchmode -quit -projectPath . -executeMethod NightHaul.EditorTools.DriveTestBuilder.Build"
```

```
Start-Process -Wait "C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Unity.exe" "-batchmode -quit -projectPath . -executeMethod NightHaul.EditorTools.DriveLoopBuilder.Build"
```

## How the loop is made

`DriveLoopBuilder` does this in order:

1. Lays road tiles end to end, following the `Half` text.
2. Shapes the terrain so it meets the road, then rolls into hills.
3. Adds guardrails on the hill and the outside of sharp curves.
4. Scatters rocks, trees, wood, bushes and grass.
5. Places the truck, the log trailer and the trailer yard.

The random numbers start from a fixed seed, so the same code should always give the same forest.

### The road text

`Half` describes half of the loop. It is driven twice to close the circle.

| Symbol | Tile |
|--------|------|
| `S` | 20 m straight |
| A number, such as `4` | 20 m straight climbing at that many degrees. In the second half it goes down |
| `l`, `r` | 15 degree curve, left or right |
| `L`, `R` | 45 degree curve, left or right |

Half the loop must turn exactly 180 degrees. If the road does not close, the build stops with `road does not close`.

`BlendIn` and `BlendOut` set where the mud starts and ends, counted in tiles from the start of the second half. A blend tile sits at each end of the mud.

### Main settings in `DriveLoopBuilder.cs`

| Setting | What it does |
|---------|--------------|
| `Half` | Shape of the road |
| `BlendIn`, `BlendOut` | Where the mud is |
| `MudGrip` | Tyre grip on mud, 1 is full |
| `Scatter(...)` calls | How many props, how far from the road, how close together, and which models |
| `YardNear`, `YardFar`, `YardBack`, `YardAhead` | Size of the flat trailer yard |

Next: [3D assets](05-3d-assets.md)
