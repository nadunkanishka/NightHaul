# 15. Cargo models

[All guides](README.md)

There are nine loads here, made in Blender. Each one fits its [trailer](14-trailer-models.md), and both semis can turn with it. The duck, the eggs, the milk, the logs and the [tractor](#the-tractor) are [in Unity](#in-unity). The crates, the livestock, the gnome and the jack-in-the-box are still only in Blender. The fuel has no model of its own, because it is inside the tank trailer.

<img src="images/cargo-on-lowboy.jpg" alt="The blue semi pulling the giant duck on the lowboy" width="100%">

| | Front | Back |
|---|---|---|
| **Duck** | <img src="images/cargo-duck.jpg" alt="Giant yellow bath duck with orange feet" width="340"> | <img src="images/cargo-duck-back.jpg" alt="The duck from behind, with its short tail" width="340"> |
| **Eggs**, white and brown, whole and cracked | <img src="images/cargo-eggs.jpg" alt="White and brown eggs, two of them cracked with the yolk beside them" width="340"> | <img src="images/cargo-eggs-back.jpg" alt="The same eggs from behind" width="340"> |
| **Milk**, with a bottle behind the carton | <img src="images/cargo-milk.jpg" alt="Giant milk carton with black patches" width="340"> | <img src="images/cargo-milk-back.jpg" alt="The milk bottle in front of the carton" width="340"> |
| **Logs**: pine, birch, oak, dead, mossy and peeled | <img src="images/cargo-logs.jpg" alt="Six different logs side by side" width="340"> | <img src="images/cargo-logs-back.jpg" alt="The six logs from the other end" width="340"> |
| **Logs**, a full load | <img src="images/cargo-log-stack.jpg" alt="A stack of mixed logs" width="340"> | <img src="images/cargo-log-stack-back.jpg" alt="The stack from the other end" width="340"> |
| **Crate** | <img src="images/cargo-crate.jpg" alt="Wooden crate with metal corners" width="340"> | <img src="images/cargo-crate-back.jpg" alt="The crate from behind" width="340"> |
| **Crates**, 16 for a full load | <img src="images/cargo-crate-stack.jpg" alt="A stack of 16 crates" width="340"> | <img src="images/cargo-crate-stack-back.jpg" alt="The stack from behind" width="340"> |
| **Old tractor**, which can be driven | <img src="images/cargo-tractor.jpg" alt="Old green tractor with rust patches, mirrors and a tall exhaust" width="340"> | <img src="images/cargo-tractor-back.jpg" alt="The tractor from behind, with its gauges, rear lamps and warning triangle" width="340"> |
| **Cow** | <img src="images/cargo-cow.jpg" alt="Shaggy white cow with black patches" width="340"> | <img src="images/cargo-cow-back.jpg" alt="The cow from behind, with its tail" width="340"> |
| **Bull** | <img src="images/cargo-bull.jpg" alt="Shaggy orange bull with long horns" width="340"> | <img src="images/cargo-bull-back.jpg" alt="The bull from behind, with its tail" width="340"> |
| **Garden gnome** | <img src="images/cargo-gnome.jpg" alt="Giant gnome with a blue hat over its eyes and a white beard" width="340"> | <img src="images/cargo-gnome-back.jpg" alt="The gnome from behind" width="340"> |
| **Jack-in-the-box**, closed | <img src="images/cargo-jack-closed.jpg" alt="Red box with a yellow lid and a crank" width="340"> | <img src="images/cargo-jack-closed-back.jpg" alt="The closed box from behind" width="340"> |
| **Jack-in-the-box**, open | <img src="images/cargo-jack-open.jpg" alt="A jester on a spring above the open box" width="340"> | <img src="images/cargo-jack-open-back.jpg" alt="The open box from behind, with its lid" width="340"> |

What each load does on the road is in the [cargo design](11-cargo-design.md#cargo-in-the-first-release).

## Files and sizes

The files are in `Tools/Blender/Cargo`. Sizes are in metres.

| File | Load | Width | Length | Height | Triangles | Trailer |
|------|------|-------|--------|--------|-----------|---------|
| `Cargo_Duck.blend` | `Duck` | 2.47 | 3.57 | 3.18 | 38,104 | Lowboy |
| `Cargo_Egg.blend` | `EggWhite`, `EggBrown` | 1.05 | 1.45 | 1.05 | 3,248 | Egg |
| | `EggWhiteCracked`, `EggBrownCracked` | | | | 6,768 | |
| `Cargo_Milk.blend` | `MilkCarton` | 1.74 | 1.73 | 3.40 | 13,948 | Lowboy |
| | `MilkBottle` | 1.21 | 1.21 | 2.47 | 8,320 | Lowboy |
| `Cargo_Log.blend` | `LogPine`, `LogBirch`, `LogOak`, `LogDead`, `LogMossy`, `LogPeeled` | 0.40 to 0.66 | 7.8 to 8.0 | 0.38 to 0.61 | 1,660 to 5,568 | Log |
| `Cargo_Crate.blend` | `Crate` | 1.02 | 1.24 | 0.98 | 7,548 | Box |
| `Cargo_Tractor.blend` | `Tractor` | 2.20 | 3.20 | 2.18 | 51,070 | Lowboy |
| `Cargo_Livestock.blend` | `Cow` | 1.40 | 2.45 | 1.63 | 51,088 | Livestock |
| | `Bull` | 1.56 | 2.45 | 1.73 | 51,408 | Livestock |
| `Cargo_Gnome.blend` | `Gnome` | 2.36 | 2.40 | 3.09 | 39,590 | Lowboy |
| `Cargo_Jack.blend` | `JackClosed` | 2.03 | 1.71 | 1.71 | 60,784 | Lowboy |
| | `JackOpen` | 2.08 | 2.36 | 3.59 | 115,484 | Lowboy |

> [!IMPORTANT]
> The jack-in-the-box and the animals are heavy. Unity makes [lighter versions for far away](03-truck-models.md#lighter-versions-for-far-away) when they go in. Check how they look.

## What is in a file

| Name | What it is |
|------|------------|
| `Cargo_...` | The parent of each load. It is where the load touches the trailer, so it goes on the trailer's `Mount_...` point |
| `SM_Cargo_...` | The parts you see |
| `COL_Cargo_...` | Hit boxes, in the hidden `Hitboxes` collection |
| `Stack` | Only for the logs and the crates: a full load, ready to put on the trailer's `Mount_Load` |
| `Studio` collection | Cameras, lights and a floor for pictures. Not part of the load |

In Blender the front of a load points along -Y.

## Parts that move or change

Each part turns around its own origin.

| Load | Parts |
|------|-------|
| Duck | One part. The shape key `Dented` pushes dents into it: 0 is new, 1 is fully dented |
| Cracked eggs | Two halves of shell and a yolk |
| Tractor | Four wheels and the steering wheel |
| Cow, bull | Head, tail and four legs |
| Gnome | Head and two arms |
| Jack-in-the-box | Lid and crank. The open one also has a spring, a body and a head |

The cow and the bull share one material and one small colour picture, `T_Cargo_Livestock`, which is saved inside the file. Every other load uses plain colours. When you bring the animals into Unity, take the picture along.

## The tractor

It is a load like the others, but it can also be driven, so it gets onto the lowboy [by itself](16-driving.md#load-the-tractor). It has one seat and no cab. It has the tyres, seat pads, steering wheel and gauges of the trucks, two mirrors that work, and pedals and levers.

<img src="images/cargo-tractor-seat.jpg" alt="The driver's view: steering wheel, four gauges, green hood and a mirror on each side" width="340">

- The axles are 1.90 apart. The front wheels have a radius of 0.44, and the rear ones 0.74. Their names are `Wheel_FL`, `FR`, `RL` and `RR`.
- The rear wheels have hit boxes that are smaller than the tyres, so that only the wheel colliders touch the ground.
- The mirrors have no hit boxes. Nor does the rear edge of the fenders, so that it does not scrape on a ramp.

In Unity the model and its own two materials are in `Assets/Models/Cargo`, and the prefab is in `Assets/Prefabs/Cargo`. It uses the other materials of the trucks. After a change to the Blender file, [export it](#in-unity).

## In Unity

| Front | Back |
|---|---|
| <img src="images/unity-cargo.jpg" alt="Six logs, a dented and a new duck, the milk and the eggs in Unity, seen from the front" width="440"> | <img src="images/unity-cargo-back.jpg" alt="The same loads from behind. The duck on the right has dents in its head" width="440"> |

Each load is a model of its own in `Assets/Models/Cargo`, with one material for each colour. `TruckImport.cs` adds the hit boxes each time Unity imports a load, so do not add them by hand. It also gives them [lighter versions for far away](03-truck-models.md#lighter-versions-for-far-away).

The prefabs in `Assets/Prefabs/Cargo` are the models with a weight. The weights are a first guess, until the cargo is tuned in step 5 of the [roadmap](05-roadmap.md):

| Prefab | Weight |
|--------|--------|
| `Cargo_Duck` | 4,000 kg |
| `Cargo_MilkCarton` | 3,000 kg |
| `Cargo_Tractor` | 2,500 kg |
| `Cargo_MilkBottle` | 1,000 kg |
| `Cargo_LogPine`, `Birch`, `Oak`, `Dead`, `Mossy`, `Peeled` | 500 kg each |
| `Cargo_EggWhite`, `Cargo_EggBrown` | 200 kg each |

- Put a load on the `Mount_...` point of its trailer. The carton goes 0.80 m in front of `Mount_Load`, and the bottle 0.98 m behind it.
- To dent the duck, set the blend shape `Dented` of its Skinned Mesh Renderer. 0 is new, 100 is fully dented. The hit boxes keep their shape.
- The cracked eggs have no prefab yet, only a model with three loose parts.
- The full stack of logs is only in the Blender file.

After a change to a Blender file, close Blender and run this from the project folder, with the names of the files you changed:

```
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/export_vehicles.py -- Cargo_Duck Cargo_Egg
```

To bring another load into Unity, add it to `CARGO` in that script, and its new materials to `Assets/Models/Cargo` before you export.

## Check the cargo

Run this after every change to a load. It saves nothing.

```
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Cargo/check.py
```

To check only some, add `--` and their paths at the end. Each file must say `PASS`. The [pipeline](09-pipeline.md) runs it on every pull request too. The check looks for:

- Holes, missing materials and parts that should be separate
- Pieces that hang loose, more than 12 mm from the rest of the load, and two faces in the same place
- Hit boxes that are not convex, that are too heavy or that do not follow the shape
- A load that does not fit its trailer, is wider than it, or hangs in the air
- A load that touches either semi when the trailer turns up to 89 degrees, level or tilted 4 degrees
- Dents that are too deep or that move the duck's eyes

It does not move the legs, heads or tails, and it does not walk the animals through the trailer gates.

## Build a load again

One script, `build_cargo.py`, makes every load but the tractor. It takes its paint and tools from the truck script `build_truck.py`. Each file has a copy of both.

1. Open a cargo file in Blender 5.2, and save it under a new name so the old one stays.
2. In the Outliner, right-click the `Cargo_...` collection and choose **Delete Hierarchy**.
3. Choose **File > Clean Up > Purge Unused Data**. Without this, the new parts get names that end in `.001`.
4. Open the **Scripting** tab and choose `build_cargo.py`.
5. Make your change. To build another load, change the name in the `KIND` line near the top.
6. Add `build()` as the last line, then click **Run Script**. The animals take the longest.
7. Save, then [check the cargo](#check-the-cargo).

The tractor has its own script, `build_tractor.py`. Build it the same way, but run that script. It has no `KIND` line.

If you change a part that the other eight loads share, build all eight again, so that every file has the same script.
