# 14. Trailer models

[All guides](README.md)

There are eight trailers, made in Blender in the same style as the [trucks](03-truck-models.md). All eight are in Unity, and both semis can [pull them](16-driving.md#pull-a-trailer).

| | Front | Back |
|---|---|---|
| **Lowboy**, for tall and heavy loads | <img src="images/trailer-lowboy.jpg" alt="Trailer with a low wooden deck and two ramps at the rear" width="340"> | <img src="images/trailer-lowboy-back.jpg" alt="The lowboy from behind, with both ramps up" width="340"> |
| **Egg**, with 8 straw nests | <img src="images/trailer-egg.jpg" alt="Trailer with low sides and eight straw nests" width="340"> | <img src="images/trailer-egg-back.jpg" alt="The egg trailer from behind" width="340"> |
| **Log**, with posts and straps | <img src="images/trailer-log.jpg" alt="Open trailer with four pairs of posts" width="340"> | <img src="images/trailer-log-back.jpg" alt="The log trailer from behind" width="340"> |
| **Box**, closed, with two rear doors | <img src="images/trailer-box.jpg" alt="Closed blue box trailer" width="340"> | <img src="images/trailer-box-back.jpg" alt="The box trailer from behind, with its two doors shut" width="340"> |
| **Tank**, for fuel | <img src="images/trailer-tank.jpg" alt="Silver tank trailer with a red stripe" width="340"> | <img src="images/trailer-tank-back.jpg" alt="The tank trailer from behind, with its ladder" width="340"> |
| **Livestock**, with a gate for each animal | <img src="images/trailer-livestock.jpg" alt="Livestock trailer with one side gate folded down as a ramp" width="340"> | <img src="images/trailer-livestock-back.jpg" alt="The livestock trailer from behind, with all gates shut" width="340"> |
| **Flatbed**, an open deck | <img src="images/trailer-flatbed.jpg" alt="Trailer with a flat wooden deck" width="340"> | <img src="images/trailer-flatbed-back.jpg" alt="The flatbed from behind" width="340"> |
| **High-sided**, with panels that can break off | <img src="images/trailer-highside.jpg" alt="Trailer with high wooden sides" width="340"> | <img src="images/trailer-highside-back.jpg" alt="The high-sided trailer from behind" width="340"> |

The [cargo design](11-cargo-design.md#cargo-in-the-first-release) says which load goes on which trailer, and the loads are in [Cargo models](15-cargo-models.md). No cargo of the first release uses the flatbed or the high-sided trailer yet.

## Files and sizes

The files are in `Tools/Blender/Trailers`. Sizes are in metres.

| File | Length | Height | Triangles | Parts that move or come off |
|------|--------|--------|-----------|-----------------------------|
| `Trailer_Lowboy.blend` | 10.11 | 3.63 | 80,816 | 2 ramps |
| `Trailer_Egg.blend` | 8.59 | 1.98 | 79,060 | |
| `Trailer_Log.blend` | 9.09 | 3.23 | 71,128 | 4 straps |
| `Trailer_Box.blend` | 8.60 | 3.79 | 76,524 | 2 doors |
| `Trailer_Tank.blend` | 8.57 | 3.76 | 76,144 | |
| `Trailer_Livestock.blend` | 8.59 | 3.55 | 88,484 | 3 gates, each with a ramp |
| `Trailer_Flatbed.blend` | 8.59 | 2.62 | 74,216 | |
| `Trailer_HighSide.blend` | 8.59 | 3.08 | 86,428 | 9 side panels |

All are about 2.5 wide and have two axles. The wheels are the truck's own, with a radius of 0.51. On every trailer the wheels turn and the support legs move too.

> [!IMPORTANT]
> Keep `.blend` files out of `Assets`. Unity tries to convert each one with Blender when it imports it.

## What is in a file

| Name | What it is |
|------|------------|
| `Trailer_Root` | The parent of every part. It is on the ground, under the hitch pin |
| `Trailer_Hitch` | The point that goes on the truck's `Semi_Hitch`, 1.28 above the ground |
| `Mount_Load`, `Mount_Egg_1` to `8`, `Mount_Stall_1` to `3` | Where the cargo goes. The tank has none |
| `SM_..._Body`, `Chassis`, `Floor`, `Lights_Red` and others | The parts you see |
| `SM_..._Wheel_1L`, `1R`, `2L`, `2R` | The wheels: first and second axle, left and right |
| `SM_..._Legs` | The support legs. They are up for driving. Move them down 0.38 to park |
| `COL_...` | Hit boxes, in the hidden `Hitboxes` collection |
| `Studio` collection | Cameras, lights and a floor for pictures. Not part of the trailer |

In Blender the front of the trailer points along -Y.

## Parts that open

Turn each part around its own origin, which is on its hinge.

| Part | How it opens |
|------|--------------|
| `Ramp_L`, `Ramp_R` on the lowboy | Around X, to -112 degrees. The end is then on the ground, and the ramp is 22 degrees steep |
| `Door_L`, `Door_R` on the box | Around Z, `Door_L` to negative angles and `Door_R` to positive ones |
| `Gate_1` to `3` on the livestock trailer | Around Y, to -117 degrees |
| `GateRamp_1` to `3` on the livestock trailer | Around Y, to 180 degrees. Each one hangs on its gate, so open the gate first |

Each livestock gate leads to one stall, and gate 1 is at the front. All three are on the right side. An open gate makes a ramp of 27 degrees that reaches about 3 m out from the trailer.

## Hit boxes

- Each one is convex and has at most 124 triangles. The limit for a Unity convex mesh collider is 255.
- Ramps, doors, gates and panels have their own, which move with them.
- The ones for the wheels are smaller than the tyres, so that only the wheel colliders touch the road.
- Mud flaps, the leg crank and some other small parts have none.

- The ones for the support legs end 4 cm above the feet. The import into Unity adds the missing part.

## In Unity

| Front | Back |
|---|---|
| <img src="images/unity-trailer-hitched.jpg" alt="The semi pulling the lowboy in Unity, seen from the front" width="340"> | <img src="images/unity-trailer-hitched-back.jpg" alt="The semi pulling the lowboy in Unity, from behind" width="340"> |

The models are in `Assets/Models/Trailers`. They use the materials of the trucks, and three of their own: wood, straw and cream. `TruckImport.cs` adds the hit boxes, the wheel colliders and the feet each time Unity imports a trailer.

After a change, [export them](03-truck-models.md#export-the-trucks) with the same command as the trucks.

The [ramps of the lowboy open](16-driving.md#load-the-tractor) with a key. The doors and gates are on their hinges, but no control opens them yet. The side panels and straps do not come off yet. They have [lighter versions for far away](03-truck-models.md#lighter-versions-for-far-away), like the trucks.

## Check the trailers

Run this after every change to a trailer. It takes about a minute and saves nothing.

```
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Trailers/check.py
```

To check only some, add `--` and their paths at the end. Each file must say `PASS`. The [pipeline](09-pipeline.md) runs it on every pull request too. The check looks for:

- A piece that hangs loose, more than 12 mm from the rest of the trailer, or 3 cm on a wheel, or that is inside out
- Surfaces that face the wrong way, which are holes in Unity, and two faces in the same place
- Hit boxes with a hole, that are not convex, that are too heavy or that do not follow the shape
- Wheels that are not on the ground, or that hit the trailer when they move up 10 cm
- A trailer that touches either semi when it turns up to 85 degrees, level or tilted 4 degrees
- Livestock gates that hit the trailer, the truck or each other
- Eight eggs and twelve logs that no longer fit

> [!NOTE]
> A tall trailer needs cut front corners, like the box and the livestock trailer. The semi's exhaust pipes bend back, and a square corner would hit them in a tight turn.

## Build a trailer again

One script, `build_trailer.py`, makes all eight trailers. It takes its paint, wheels and tools from the truck script `build_truck.py`. Each file has a copy of both.

1. Open a trailer file in Blender 5.2, and save it under a new name so the old one stays.
2. In the Outliner, right-click the `Trailer_...` collection and choose **Delete Hierarchy**.
3. Choose **File > Clean Up > Purge Unused Data**. Without this, the new parts get names that end in `.001`.
4. Open the **Scripting** tab and choose `build_trailer.py`.
5. Make your change. To build another trailer, change the name in the `KIND` line near the top.
6. Add `build()` as the last line, then click **Run Script**. It takes a few seconds.
7. Save, then [check the trailer](#check-the-trailers) and [export it to Unity](03-truck-models.md#export-the-trucks).

If you change a part that all trailers share, build all eight again, so that every file has the same script.
