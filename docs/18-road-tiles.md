# 18. Road tiles

[All guides](README.md)

There are 26 road tiles that snap together end to end. The [test road](16-driving.md#the-test-road) is built from them, and uses all 26.

<img src="images/road-asphalt.jpg" alt="The semi on the carpet road, which turns to gravel and climbs a hill" width="100%">

## What there is

| Surface | Looks like | Wheels |
|---------|------------|--------|
| `Asphalt` | A carpet road: smooth, with worn white lines, cracks and a broken edge | [Most grip](16-driving.md#how-each-surface-drives) |
| `Gravel` | Loose stones and two shallow ruts | Normal grip |
| `Dirt` | Packed earth, two ruts, and grass between them | Slippery: 60 percent of the normal grip |
| `Mud` | Deep ruts with puddles that shine in the headlights | [Less than half the grip](16-driving.md#how-each-surface-drives), and it slows the truck |

| Shape | Name | Size |
|-------|------|------|
| Straight | `Straight` | 20 m |
| Bends | `Bend15`, `Bend30` | 15 degrees with a radius of 80 m, 30 degrees with a radius of 40 m. Both are about 21 m long |
| Hill | `HillStart`, `Hill`, `HillTop` | 20 m long. They climb 1, 2 and 1 m. A hill is 10 percent steep. Mud has none |
| From one surface to another | `AsphaltToGravel`, `AsphaltToDirt`, `GravelToDirt`, `GravelToMud`, `DirtToMud` | 20 m, straight |

The road is about 8 m wide. Its sides go down into the ground, up to 6 m from the middle, so no hard edge shows.

| Front | Back |
|---|---|
| <img src="images/road-asphalt-front.jpg" alt="A straight carpet tile from the front" width="340"> | <img src="images/road-asphalt-back.jpg" alt="A straight carpet tile from the back" width="340"> |
| <img src="images/road-gravel-front.jpg" alt="A straight gravel tile from the front" width="340"> | <img src="images/road-gravel-back.jpg" alt="A straight gravel tile from the back" width="340"> |
| <img src="images/road-dirt-front.jpg" alt="A straight dirt tile from the front" width="340"> | <img src="images/road-dirt-back.jpg" alt="A straight dirt tile from the back" width="340"> |
| <img src="images/road-mud-front.jpg" alt="A straight mud tile from the front" width="340"> | <img src="images/road-mud-back.jpg" alt="A straight mud tile from the back" width="340"> |

Every tile has its own page in the [asset sheets](asset-sheets/Roads.pdf).

## Turn a tile around

Every tile also fits when it is turned by 180 degrees. That is why there are no tiles for these:

- A bend to the left is a bend to the right, turned around.
- A hill down is a hill up, turned around: first `HillTop`, then `Hill`, then `HillStart`.
- Mud back to gravel is `GravelToMud`, turned around.

## Build a road by hand

1. Drag a tile from `Assets/Models/Roads` into the scene.
2. Drag in the next one. Give it the position and the Y rotation of the `End` inside the first one.
3. Repeat. Each `End` is where the next tile starts.

On flat ground, put the tiles at the height of the ground. On a Terrain, keep the ground about 25 cm below the middle of the road, so that it does not come through the ruts. Set the Terrain's **Pixel Error** to 1, or the ground covers the road far away.

To lay many tiles, [change the list of the test road](16-driving.md#change-the-test-road) instead. That script also shapes the Terrain.

## What Unity adds

`Assets/Scripts/Editor/RoadImport.cs` sets up each tile when Unity imports it. After you change that file, raise the number in `GetVersion`.

- **Material:** one for each surface, and one for each pair of surfaces. The alpha of its picture is how much the ground shines.
- **Ground to drive on:** the real shape of the road, ruts included. Wheels go through the loose stones.
- **Distance versions:** 2. The far one has no loose stones.
- **Grip and mud:** the `Ground` script, with a value for each end of the tile. On a tile that goes from one surface to another, they change along the way.

## Build them again

One Python script makes the shapes, the pictures and the Unity files. It takes about 20 seconds.

```
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 1 -P Tools/Blender/Roads/roads.py
```

It stops with an error when two tiles do not meet exactly, when a tile does not fit turned around, when a picture shows its joint, or when the ground would show through a rut. The Blender files go to `Tools/Blender/build/Roads` and are not in Git.

The numbers at the top of the script are the length, the steepness, the bends and the depth of the ruts. Then [run the tests](07-testing.md) and [update the asset sheets](17-asset-sheets.md#update-the-sheets).
