# 3. Truck models

[All guides](README.md)

There are four trucks, made in Blender. They are not in Unity yet, and nothing drives.

| | Front | Back |
|---|---|---|
| **Dump truck**, 2 seats, for single player | <img src="images/truck-dump-2seat.jpg" alt="Blue dump truck with one door on each side" width="340"> | <img src="images/truck-dump-2seat-back.jpg" alt="The dump truck from behind, with its tailgate" width="340"> |
| **Dump truck**, 4 seats, for multiplayer | <img src="images/truck-dump-4seat.jpg" alt="Blue dump truck with two doors on each side" width="340"> | <img src="images/truck-dump-4seat-back.jpg" alt="The longer dump truck from behind" width="340"> |
| **Semi**, 2 seats, for single player | <img src="images/truck-semi-2seat.jpg" alt="Blue semi with one door on each side" width="340"> | <img src="images/truck-semi-2seat-back.jpg" alt="The semi from behind, with the plate that holds a trailer" width="340"> |
| **Semi**, 4 seats, for multiplayer | <img src="images/truck-semi-4seat.jpg" alt="Blue semi with two doors on each side" width="340"> | <img src="images/truck-semi-4seat-back.jpg" alt="The longer semi from behind" width="340"> |

The semi pulls the [trailers](14-trailer-models.md).

## Files and sizes

The files are in `Tools/Blender/Trucks`. Sizes are in metres.

| File | Length | Front axle to first rear axle | Triangles |
|------|--------|-------------------------------|-----------|
| `Truck_Dump_2Seat.blend` | 6.17 | 3.17 | 115,370 |
| `Truck_Dump_4Seat.blend` | 6.94 | 3.94 | 131,176 |
| `Truck_Semi_2Seat.blend` | 5.98 | 3.17 | 125,002 |
| `Truck_Semi_4Seat.blend` | 6.75 | 3.94 | 141,092 |

All four are 2.77 wide with the mirrors and 3.62 high. Each has three axles, and every wheel has a radius of 0.51.

> [!IMPORTANT]
> Keep `.blend` files out of `Assets`. Unity tries to convert each one with Blender when it imports it.

## What is in a file

| Name | What it is |
|------|------------|
| `Truck_Root` or `Semi_Root` | The parent of every part. It is on the ground, under the front axle |
| `SM_..._Body`, `Glass`, `Chassis`, `Interior` and others | The parts you see |
| `SM_..._Wheel_FL`, `FR`, `R1L` to `R2R` | The wheels: front, first rear axle and second rear axle, left and right. Each is its own part, so it can turn |
| `SM_..._SteeringWheel`, `Seat_...`, `Mirror_...` | Separate parts of the cab |
| `SM_Truck_Bed` and `SM_Truck_Tailgate` | Dump truck only. The tailgate moves with the bed |
| `Semi_Hitch` | Semi only. The point where the `Trailer_Hitch` of a [trailer](14-trailer-models.md) connects |
| `COL_...` | Hit boxes |
| `Studio` collection | Cameras, lights and a floor for pictures. Not part of the truck |

In Blender the front of the truck points along -Y.

## Hit boxes

- They are in the hidden `Hitboxes` collection. Click its eye icon to see them.
- Each one is convex and has at most 124 triangles. The limit for a Unity convex mesh collider is 255.
- The front wheels have none, because wheel colliders will carry them.
- The rear ones are smaller than the tyres, so that only the wheel colliders touch the road.
- The dump bed has separate walls and a floor, so cargo can lie in it.

## Build a truck again

One script, `build_truck.py`, makes all four trucks. Each file has a copy inside it. Two switches near the top choose the version:

| Switch | `False` | `True` |
|--------|---------|--------|
| `SEMI` | Dump truck | Semi |
| `CREW` | 2 seats | 4 seats |

1. Open the truck file in Blender 5.2, and save it under a new name so the old one stays.
2. In the Outliner, right-click the `Truck` or `Semi` collection and choose **Delete Hierarchy**.
3. Choose **File > Clean Up > Purge Unused Data**. Without this, the new parts get names that end in `.001`, and the hit boxes fail.
4. Open the **Scripting** tab and choose `build_truck.py`.
5. Make your change. To switch the version, change the `True` or `False` in the `SEMI` and `CREW` lines.
6. Add `build()` as the last line, then click **Run Script**. It takes a few seconds.
7. Check the truck and its hit boxes, then save.

Next: [Game design](04-game-design.md)
