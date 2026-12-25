# 16. Driving

[All guides](README.md)

All four [trucks](03-truck-models.md) drive in Unity, on a flat test ground. There is no road, trailer or driver's view yet.

<img src="images/unity-drive-test.jpg" alt="The dump truck seen from behind on a flat grey test ground, with crates in its bed" width="100%">

## Try it

1. Open `Assets/Scenes/DriveTest.unity`.
2. Click **Play**, then click in the Game view.
3. Press 1 to 4 to choose a truck. This also puts it back at its start, so use it after a rollover.

| Key | Gamepad | Does |
|-----|---------|------|
| W, up arrow | Right trigger | Drive |
| S, down arrow | Left trigger | Brake, and reverse once the truck has stopped |
| A and D, left and right arrows | Left stick | Steer |
| Space | A | Handbrake |

Keys 1 to 4 work only in this scene. The two dump trucks have loose crates in the bed.

## The parts

| Script | Does |
|--------|------|
| `Truck` | The driving. It needs `Throttle`, `Steer` and `Handbrake`, and does not care who sets them |
| `TruckControls` | Sets those three from the keyboard or gamepad. Switched off, it leaves the truck parked |
| `ChaseCamera` | Follows a truck from behind |
| `TruckPicker` | Keys 1 to 4 in the test scene. It is with the tests, not in the game |

The trucks are in `Assets/Prefabs/Trucks`. Each prefab is the model with its weight, its balance point and the scripts.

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

## Change how a truck drives

1. Open its prefab in `Assets/Prefabs/Trucks`.
2. On `Truck`, change **Top Speed** or **Power**. On `Rigidbody`, change **Mass** or **Center Of Mass**.
3. For what all trucks share, such as the gears, the brakes and the steering, change the numbers at the top of `Assets/Scripts/Truck.cs`.
4. [Run the PlayMode tests](07-testing.md). They fail when a truck gets too slow, too fast or tips over.
