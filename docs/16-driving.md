# 16. Driving

[All guides](README.md)

All four [trucks](03-truck-models.md) drive in Unity, on a flat test ground. The semis can pull all eight [trailers](14-trailer-models.md). There is no road or driver's view yet.

<img src="images/unity-drive-test.jpg" alt="The dump truck seen from behind on a flat grey test ground, with crates in its bed" width="100%">

## Try it

1. Open `Assets/Scenes/DriveTest.unity`.
2. Click **Play**, then click in the Game view.
3. Press 1 to 4 to choose a truck. This also puts it back at its start, with the trailer it pulls, so use it after a rollover.

| Key | Gamepad | Does |
|-----|---------|------|
| W, up arrow | Right trigger | Drive |
| S, down arrow | Left trigger | Brake, and reverse once the truck has stopped |
| A and D, left and right arrows | Left stick | Steer |
| Space | A | Handbrake |
| H | X | Hitch or unhitch a trailer |

Keys 1 to 4 work only in this scene. The two dump trucks have loose crates in the bed.

## Pull a trailer

<img src="images/unity-trailers.jpg" alt="The semi in a row of parked trailers, hitched to the lowboy" width="100%">

Trucks 1 and 2 are the semis. The trailers stand in a row behind them.

1. Back up with S until the hitch is under the front of the trailer. Slow down for the last metres.
2. Stop when the text at the top says **H HITCH**. The hitch must be within half a metre of the pin, and the truck at most 15 degrees crooked.
3. Press H. The trailer locks on and its legs fold up. The truck waits until that is done.
4. To park the trailer, stop and press H again. The legs come down first, and then it lets go.

<img src="images/unity-trailer-pull.jpg" alt="The semi turning with the lowboy, seen from further back" width="100%">

When you reverse, steer the other way: to send the back of the trailer to the left, steer right.

## The parts

| Script | Does |
|--------|------|
| `Truck` | The driving. It needs `Throttle`, `Steer` and `Handbrake`, and does not care who sets them |
| `TruckControls` | Sets those three from the keyboard or gamepad. Switched off, it leaves the truck parked |
| `Trailer` | The hitch, the support legs and the brakes of a trailer |
| `Wheel` | A wheel collider and the wheel you see. Trucks and trailers share it |
| `ChaseCamera` | Follows a truck from behind, further away when it pulls a trailer |
| `TruckPicker` | Keys 1 to 4 in the test scene. It is with the tests, not in the game |

The trucks are in `Assets/Prefabs/Trucks`, and the trailers in `Assets/Prefabs/Trailers`. Each prefab is the model with its weight, its balance point and the scripts.

## How it drives

- Six wheel colliders. The front two steer and the rear four drive.
- The gears change on their own. There are six, and the power stops for 0.4 seconds at each change.
- The top speed is 80 km/h, and 12 km/h in reverse. The limit is on the wheels, so they cannot race when they slip.
- The faster it goes, the less the front wheels turn. Full steering at top speed would tip it over.
- With no pedal pressed it rolls out slowly. Once it stands, it holds itself.
- The springs follow the weight of the truck, so a heavier truck does not sag.

Measured on flat ground, with an empty bed:

| Truck | Weight | 0 to 50 km/h | 0 to 75 km/h | Stops from 80 km/h in |
|-------|--------|--------------|--------------|-----------------------|
| Semi, 2 seats | 7,500 kg | 9.7 s | 18.6 s | 63 m |
| Semi, 4 seats | 8,100 kg | 10.3 s | 19.9 s | 60 m |
| Dump truck, 2 seats | 9,000 kg | 11.1 s | 21.7 s | 51 m |
| Dump truck, 4 seats | 9,600 kg | 11.7 s | 23.0 s | 51 m |

With an empty trailer, the 2-seat semi takes 13 to 15 seconds to 50 km/h, and the 4-seat one 14 to 15.

### With a trailer

- The hitch turns up to 85 degrees each way, tilts 15 degrees over a hill and leans 3 degrees.
- The trailer has brakes of its own, which follow the brake pedal. Parked, they stay on.
- The empty trailers weigh 3,500 to 5,000 kg.

## Change how a truck drives

1. Open its prefab in `Assets/Prefabs/Trucks`.
2. On `Truck`, change **Top Speed** or **Power**. On `Rigidbody`, change **Mass** or **Center Of Mass**.
3. For what all trucks share, such as the gears, the brakes and the steering, change the numbers at the top of `Assets/Scripts/Truck.cs`.
4. [Run the PlayMode tests](07-testing.md). They fail when a truck gets too slow, too fast or tips over.
