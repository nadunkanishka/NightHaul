# 5. 3D assets

[All guides](README.md)

Python scripts in `Tools/Blender/` build every model. They run in Blender 5.2 without opening its window.

## The scripts

| Script | Builds |
|--------|--------|
| `build_truck.py` | The cab and the six trailers |
| `build_cargo.py` | Loads for the lowboy: duck, dented duck, milk carton, milk bottle, garden gnome, jack-in-the-box (closed and open) and old tractor. Livestock: cow and bull |
| `build_roads.py` | 25 road tiles, 2 blend tiles and all road textures |
| `build_props.py` | Trees, rocks, wood, ground cover and roadside props |
| `road_textures.py` | Road textures. `build_roads.py` runs it for you |
| `common.py` | Shared colours, mesh helpers, FBX export and checks |
| `skin.py` | Melts round shapes into one smooth skin with soft joints |

Each script also saves its own Blender file with all of its models: `truck.blend`, `cargo.blend`, `roads.blend` and `props.blend` in `Tools/Blender/build`. They are not in Git. Changes made in them by hand are lost at the next build, so change the script instead.

## Build the models

1. Open PowerShell in the repo folder.
2. Run the script you changed:

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/build_truck.py
   ```

   For the others, change the file name to `build_cargo.py`, `build_roads.py` or `build_props.py`. Run `build_truck.py` before `build_cargo.py`, and `build_props.py` last, because their previews use the other models.
   To build only some models, add their names after `--`, for example `-- Cargo_Gnome`. This is quicker, and skips the pictures and the `.blend` file.
3. Look at the new pictures in `Tools/Blender/previews/`.
4. Open Unity and let it import the models.
5. [Rebuild the scenes](04-scenes-and-roads.md#rebuild-the-scenes).

## What a script checks

It stops with an error if:

- A model has too many triangles.
- The exported FBX does not match what was built.
- A part hangs in the air. Every piece must touch another one.
- A hit box is too far from the model. Leaves, mirrors, wheels, the inside of the cab and the deck behind it are left out on purpose.
- A load is too big for the lowboy, or does not stand on its base (`build_cargo.py` only).
- The truck and trailer would not fit the road (`build_roads.py` only).

| Model | Triangle limit |
|-------|----------------|
| Cab plus the biggest trailer | 65,000 |
| Load for the lowboy | 9,000 |
| Cow or bull | 3,500 |
| Road tile | 2,500 |
| Small prop | 2,000 |
| Tall prop (names in `BIG`) | 5,000 |

The check for parts and hit boxes covers only the models named in `REBUILT` in each script. These are the ones already made in the new style: the cab, the garden gnome and the first spruce (parts only). The other models are still in the old, faceted style.

## Style

- Smooth and rounded, with chunky shapes. No flat facets, nature included.
- Parts flow into each other with soft joints. Use `skin.py` for bodies, and `pipe` or `lathe` in `common.py` for tubes and round parts.
- Hit boxes follow the solid parts closely. Leaves and thin branches have none.
- Plain colours from `PALETTE` in `common.py`.
- Only roads and ground use textures.
- Dark, muted colours that suit the night.

## Part names the game needs

| Model | Part | Used for |
|-------|------|----------|
| Cab | `FifthWheel` | Hitch point |
| Cab | `DriverEye` | Cab camera |
| Cab | `Wheel_FL`, `Wheel_FR`, `Wheel_RL1`, `Wheel_RR1`, `Wheel_RL2`, `Wheel_RR2` | Wheels |
| Trailer | `Kingpin` | Hitch point |
| Trailer | `LandingLegs` | Legs that lower when parked |
| Trailer | `Wheel_` and any name | Wheels |
| Lowboy trailer | `CargoMount` | Where a load stands |
| Pen trailer | `CargoMount_1`, `CargoMount_2`, `CargoMount_3` | Where an animal stands, front to back |
| Pen trailer | `Divider_1`, `Divider_2`, `Gate_L`, `Gate_R` | Gates that turn at their hinges, to let the animals out |
| Cargo | `Body`, `Straps` | The load, and straps to hide when it comes loose. Livestock has no straps |
| Cow, bull | `Head`, `Tail`, `Leg_FL`, `Leg_FR`, `Leg_RL`, `Leg_RR` | Turn at the neck, rump and hips, so the animal can panic |
| Duck | `Hat`, `Glasses` | Separate, so they can fly off |
| Garden gnome | `Head`, `Arm_L`, `Arm_R` | Turn at the neck and shoulders, so he can move when nobody looks |
| Jack-in-the-box | `Lid`, `Crank` | Lid turns at its hinge, crank turns around X |
| Open jack-in-the-box | `Jack` | The clown and his spring |
| Old tractor | `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` | Turn at the axle, so it can roll off |
| Road tile | `Road`, `End` | Surface, and where the next tile starts |
| Any | `Collider` and any ending | Turned into a convex collider. `Collider_Door_L` moves with `Door_L` |

The lamps (`Lamp_Low_L`, `Lamp_Tail_L` and so on) are separate objects, and `Headlight_L` and `Headlight_R` mark where Unity lights can go. Nothing in the game uses them yet.

## Blender and Unity directions

Blender models face -Y with Z up. The export turns them to face +Z with Y up in Unity. A curve named `_L` turns to the driver's left.

Next: [Step-by-step guides](06-step-by-step.md)
