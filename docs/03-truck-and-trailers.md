# 3. Truck and trailers

[All guides](README.md)

## How the truck drives

Every physics step, `TruckController`:

1. Reads throttle, brake and steering.
2. Works out engine speed from the driven wheels.
3. Lets `Gearbox` pick a gear from road speed.
4. Sends torque to the rear wheels and brakes to all of them.
5. Turns the front wheels, with less steering lock at high speed.

Things worth knowing:

- **Reverse:** stop, then hold the brake. The brake pedal then drives backwards and the throttle brakes. Hold the throttle while stopped to go forward again.
- **Gear changes** use road speed, not wheel speed, so spinning wheels cannot cause a shift. There is at least 1 second between shifts.
- **Rolling over:** `maxLateralAccel` limits steering at speed. A loaded rig tips at about 3.5 m/s2, and the limit is 2.5.
- **Letting go of the pedals** slows the truck with engine braking, then holds it still.
- **Reset (R)** puts the truck and its hitched trailer back on their wheels where they are.

## Tuning the truck

Select `Assets/Prefabs/Truck_Cab.prefab` and find `TruckController`.

| Setting | Default | What it does |
|---------|---------|--------------|
| `maxTorque` | 1800 Nm | Pulling power |
| `idleRpm`, `peakRpm`, `redlineRpm` | 600, 1600, 2100 | Full torque up to peak, none at redline |
| `engineBrake` | 0.15 | How hard the truck slows with no pedal pressed |
| `gearRatios` | 7.0, 5.0, 3.6, 2.6, 1.8, 1.3 | One number per forward gear |
| `reverseRatio` | 7.0 | Reverse gear |
| `finalDrive` | 5.3 | Lower means faster but weaker. Top speed is about 60 km/h |
| `brakeTorque` | 12000 Nm | Braking per wheel |
| `holdTorque` | 3000 Nm | Holds a stopped truck still |
| `maxSteerAngle` | 35 degrees | Steering lock at low speed |
| `maxLateralAccel` | 2.5 m/s2 | Steering limit at high speed |
| `steerSpeed` | 60 degrees/s | How fast the wheels turn |
| `centerOfMass` | 0, 0.9, 0 | Higher tips over more easily |

> [!WARNING]
> **Build Drive Test** makes this prefab again and resets your changes. Try values on the prefab, then put the ones you keep into the defaults in `Assets/Scripts/Truck/TruckController.cs`.

Suspension, wheel size and masses are in `Assets/Scripts/Editor/DriveTestBuilder.cs`.

## Grip

Unity's wheel colliders ignore physics materials. `TruckWheel.UpdateGrip` copies the static friction of the ground under each wheel onto the tyre:

- No physics material means full grip (1).
- Mud is 0.4, set by `MudGrip` in `Assets/Scripts/Editor/DriveLoopBuilder.cs`.

## Trailers

| Trailer | Loaded mass | At the start |
|---------|-------------|--------------|
| `Trailer_Log` | 20,000 kg | Hitched |
| `Trailer_Box` | 18,000 kg | Parked in the yard |
| `Trailer_Tank` | 24,000 kg | Parked in the yard |
| `Trailer_Lowboy` | 9,000 kg | Parked in the yard |
| `Trailer_Eggs` | 6,000 kg | Parked in the yard |
| `Trailer_Pen` | 7,500 kg | Parked in the yard |

The cab alone is 8,000 kg. Each of the 21 eggs is its own object with its own collider, so a later script can let them roll off. The pen trailer carries two cows and a bull, `Animal_1` to `Animal_3`. They stand still for now.

### Swap trailers

1. Stop and press **H**. The trailer lowers its legs, then lets go.
2. Drive forward, then back the cab under the nose of another trailer. The text at the top left shows how far away its kingpin is.
3. Stop when the text says **H: hitch trailer**, and press **H**.
4. Wait for the hitch to close, then drive off.

### How the hitch works

A `ConfigurableJoint` connects the trailer's `Kingpin` to the cab's `FifthWheel`. It turns freely left and right, tilts up to 15 degrees up and down, and up to 3 degrees sideways. Unhitching frees the joint and does not delete it.

You can hitch when all of these are true:

- The truck is stopped, with no trailer attached.
- The kingpin is less than 0.8 m from the fifth wheel (`reach`).
- The cab and trailer are less than 60 degrees apart (`maxHitchAngle`).
- Both are nearly level with each other.

The joint is set up for one cab only. Several cabs in one scene would need it built while the game runs; a `shortcut` comment in `Trailer.cs` marks the place.

Next: [Scenes and roads](04-scenes-and-roads.md)
