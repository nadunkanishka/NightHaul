# 3. Truck models

[All guides](README.md)

There are four trucks, made in Blender. All four are in Unity and [can be driven](16-driving.md).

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
| `Truck_Dump_2Seat.blend` | 6.17 | 3.17 | 116,234 |
| `Truck_Dump_4Seat.blend` | 6.94 | 3.94 | 132,040 |
| `Truck_Semi_2Seat.blend` | 5.98 | 3.17 | 125,866 |
| `Truck_Semi_4Seat.blend` | 6.75 | 3.94 | 141,956 |

The four trucks are 2.77 wide with the mirrors and 3.62 high. Each has three axles, and every wheel has a radius of 0.51.

> [!IMPORTANT]
> Keep `.blend` files out of `Assets`. Unity tries to convert each one with Blender when it imports it.

## What is in a file

| Name | What it is |
|------|------------|
| `Truck_Root` or `Semi_Root` | The parent of every part. It is on the ground, under the front axle |
| `SM_..._Body`, `Glass`, `Chassis`, `Interior` and others | The parts you see |
| `SM_..._Wheel_FL`, `FR`, `R1L` to `R2R` | The wheels: front, first rear axle and second rear axle, left and right. Each is its own part, so it can turn |
| `SM_..._SteeringWheel`, `Seat_...`, `Mirror_...` | Separate parts of the cab |
| `SM_..._Needle_Speed`, `Needle_Engine`, `Needle_Fuel` | The needles of three gauges. Each points at the first mark of its dial, and turns 260 degrees to the last. The fourth gauge has no needle of its own |
| `SM_Truck_Bed` and `SM_Truck_Tailgate` | Dump truck only. The tailgate moves with the bed |
| `Semi_Hitch` | Semi only. The point where the `Trailer_Hitch` of a [trailer](14-trailer-models.md) connects |
| `COL_...` | Hit boxes |
| `Studio` collection | Cameras, lights and a floor for pictures. Not part of the truck |

In Blender the front of the truck points along -Y.

## Hit boxes

- They are in the hidden `Hitboxes` collection. Click its eye icon to see them.
- Each one is convex and has at most 124 triangles. The limit for a Unity convex mesh collider is 255.
- The front wheels have none, because wheel colliders carry them.
- The rear ones are smaller than the tyres, so that only the wheel colliders touch the road.
- The dump bed has separate walls and a floor, so cargo can lie in it.

## In Unity

| Front | Back |
|---|---|
| <img src="images/unity-trucks.jpg" alt="The four blue trucks side by side in Unity, seen from the front" width="340"> | <img src="images/unity-trucks-back.jpg" alt="The four trucks in Unity from behind" width="340"> |

The models are in `Assets/Models/Trucks`, with one material for each colour. `TruckImport.cs` adds the hit boxes and the wheel colliders each time Unity imports a truck, so do not add them by hand. It also lays out the glass of the mirrors, so that they can show a [picture of what is behind](16-driving.md#the-drivers-view).

### Lighter versions for far away

Unity makes them itself when it imports a model. `TruckImport.cs` turns this on (**Generate Mesh LODs**) for the trucks, the trailers and the loads.

- **Each part has its own versions,** so wheels, mirrors and gates still move. Every version has about half the triangles of the one before it.
- **A part changes to a lighter version as it gets smaller on the screen.** **Mesh LOD Threshold** in **Edit > Project Settings > Quality** says how soon. It is 4 at both quality levels. A higher number is faster, but the parts change sooner. At 8, some marks on the dashboard were already missing from the driver's seat.
- **The milk bottle has only four versions.** Any lighter one lost its shape at 40 metres, where you still see it well.
- **Lamps keep all their triangles.** The lighter versions lost whole lamps, and at night the lamps are what you see from far away.
- **Two trailer bodies lose their UV map,** the lowboy and the livestock trailer, because its seams stopped Unity from making lighter versions. The glass loses it too. They use plain colours, so nothing looks different. Do not put a picture on these parts.

Measured with the four trucks and the lowboy, egg and log trailers side by side, at 1920 x 1080. The numbers include the shadows:

| Distance | Triangles before | Triangles now |
|---|---|---|
| 15 m | 3.4 million | 3.0 million |
| 30 m | 2.8 million | 1.9 million |
| 60 m | 1.5 million | 0.8 million |
| 250 m | 1.5 million | 0.5 million |

### Export the trucks

Do this after every change to a truck file. It does not change the Blender files.

1. Close Blender, and save your truck first.
2. Run this in PowerShell, from the project folder:

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/export_vehicles.py
   ```

   This exports the trucks, the [trailers](14-trailer-models.md) and the [cargo that is in Unity](15-cargo-models.md#in-unity). To export only some, add their names at the end, such as `-- Truck_Semi_2Seat Trailer_Log`.

3. Open Unity, which imports them again, and [run the tests](07-testing.md).

A new material in Blender needs a material with the same name in `Assets/Models/Trucks`. Without it, the test `ModelIsSetUp` fails.

## Check the trucks

Run this after every change to a truck. It takes about 30 seconds and saves nothing.

```
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Trucks/check.py
```

To check only some, add `--` and their paths at the end. Each file must say `PASS`. The check looks for:

- A piece that hangs loose, more than 12 mm from the rest of the truck, or 3 cm on a wheel. It names the part and the place
- Surfaces that face the wrong way, which are holes in Unity, and two faces in the same place
- Pieces that are inside out, and parts without a material or a UV map
- Parts that the game needs and cannot find, such as a wheel, a seat, a mirror, a needle or the hitch point
- Wheels that are not on the ground, are on the wrong side, or hit the cab when they steer 35 degrees
- Hit boxes with a hole, that are not convex, that are too heavy, that do not follow the shape, or that do not move with the dump bed

It does not tip the dump bed. The [pipeline](09-pipeline.md) runs the same check on every pull request, so a bad truck cannot be merged unseen.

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
7. Save it, and [check it](#check-the-trucks).
8. [Export it to Unity](#export-the-trucks).

Next: [Game design](04-game-design.md)
