# 16. Driving

[All guides](README.md)

All four [trucks](03-truck-models.md) drive in Unity, on a flat ground and around a looping test road. The semis can pull all eight [trailers](14-trailer-models.md), and the [tractor](15-cargo-models.md#the-tractor) can drive onto the lowboy. You can drive from behind the truck or from the cab.

<img src="images/unity-drive-test.jpg" alt="The dump truck seen from behind on a flat grey test ground, with crates in its bed" width="100%">

## Try it

1. Open `Assets/Scenes/LoopTest.unity` for the test road, or `DriveTest.unity` for the flat ground.
2. Click **Play**, then click in the Game view.
3. Press 1 to 4 to choose a truck, or 5 for the tractor. This also puts it back at its start, with the trailer it pulls, so use it to start again.

| Key | Gamepad | Does |
|-----|---------|------|
| W, up arrow | Right trigger | Drive |
| S, down arrow | Left trigger | Brake, and reverse once the truck has stopped |
| A and D, left and right arrows | Left stick | Steer |
| Space | A | Handbrake |
| H | X | Hitch or unhitch a trailer |
| G | B | Open or close the ramps of the lowboy |
| V | Right stick, pressed | Change between the view from behind and the driver's view |
| Mouse | Right stick | Look around, from behind the truck and in the driver's view |
| R, held for 2 seconds | Y, held for 2 seconds | Put the truck and its trailer back on the road. Only where there is a road |

Keys 1 to 5 work only in these two scenes. The two dump trucks have loose crates in the bed.

## The view from behind

The camera follows the truck. Move the mouse to turn it: all the way around the truck, up until it looks almost straight down, and down to a few metres above the ground. It stays where you put it. Press V twice to put it back behind the truck.

The mouse pointer is hidden while you play. To get it back in Unity, press Escape.

## The driver's view

<img src="images/unity-cab.jpg" alt="The view from the driver's seat: the steering wheel, the gauges, the blue hood and the road" width="100%">

Press V to sit in the driver's seat, and V again to go back outside. In the cab the mouse turns your head: up to 130 degrees to each side, and 60 degrees up and down.

| Left mirror | Right mirror, in a bend |
|---|---|
| <img src="images/unity-cab-mirror-left.jpg" alt="The left door mirror, with the side of the trailer and the road behind" width="340"> | <img src="images/unity-cab-mirror-right.jpg" alt="The right door mirror, with the trailer swinging into view" width="340"> |

The mirrors work only in this view. The semis have a third one inside the cab, which looks down to the hitch. That helps when you back up to a trailer. A dump truck has none, because it would only show the bed.

<img src="images/unity-dashboard.jpg" alt="The steering wheel turned to the right, and the four gauges behind it" width="640">

The steering wheel turns with the front wheels, eight times as far. The gauges:

| Gauge | Shows |
|---|---|
| Large, left | Speed. The dial of a truck goes up to 100 km/h, and that of the tractor up to 37.5 km/h |
| Large, right | Engine speed. It drops at each gear change |
| Small, top | Fuel. It stays still, because there is [no fuel in the game yet](04-game-design.md#fuel-and-breakdowns) |
| Small, bottom | Nothing yet |

To move the eyes, or to change how fast the mouse turns, change the numbers at the top of `Assets/Scripts/DriverView.cs`. For what the mirrors show, change those in `TruckMirror.cs`, and for the gauges those in `Dashboard.cs`.

## The test road

<img src="images/unity-loop.jpg" alt="The whole test road from above: a loop of carpet, gravel, dirt and mud, with a yard at its side" width="100%">

A loop of 1.3 km in the `LoopTest` scene, in daylight. A careful lap at up to 50 km/h takes a little under 2 minutes, with or without a trailer.

- **The yard** is where you start. The trucks face the road, with the trailers in a row behind them. The tractor stands behind the lowboy. Turn left on the road to drive the loop in the usual direction.
- **The surfaces** come in this order: carpet, gravel, dirt, mud, a little gravel, and carpet again. The [road tiles](18-road-tiles.md) show each one.
- **The hill** is 12 m high and climbs up to 10 percent, on gravel. Its top is in a bend.
- **The mud** is 40 m long, near the end of the loop, with 20 m at each side where it begins and ends.
- **The side road** starts across from the yard, inside the loop. It has the ten tiles that the loop does not need, such as hills of carpet and dirt, and it ends in the grass.
- **The forest** has all 150 [nature models](13-nature-models.md), four of each. Trees from every season and climate stand side by side, because this scene is for trying them out.
- **The loads** stand in a row at the side of the yard: the duck, the milk, the eggs and the logs. They are heavy, and you can bump into them.
- **The [roadside props](19-roadside-props.md)** warn of what comes: signs before the hill, bends, dirt and mud, and arrows in two of the dirt bends. A guardrail runs around the bend on top of the hill, and utility poles stand along the dirt road. You drive through the reflector posts, and the rest is solid.

| Up the hill | Into the mud |
|---|---|
| <img src="images/unity-loop-hill.jpg" alt="The semi driving up the gravel hill" width="340"> | <img src="images/unity-loop-mud.jpg" alt="The semi in the ruts and puddles of the mud" width="340"> |

| The loads in the yard | The forest beside the road |
|---|---|
| <img src="images/unity-loads.jpg" alt="Six logs, eggs, two cracked eggs, the milk bottle, the milk carton and the duck in a row on the gravel yard" width="340"> | <img src="images/unity-loop-forest.jpg" alt="The semi on the gravel road between autumn, snowy and green trees" width="340"> |

### How each surface drives

| Surface | Grip | 0 to 30 km/h | Stop from 50 km/h | Slides in a sharp turn at 50 km/h |
|---|---|---|---|---|
| Carpet | 140 percent | 4.3 s | 23 m | 0.2 degrees |
| Gravel, and grass | 100 percent | 4.3 s | 24 m | 1.2 degrees |
| Dirt | 60 percent | 6.0 s | 26 m | 3.4 degrees |
| Mud | 45 percent, and it holds the wheels back | 23 s | 30 m | 4.8 degrees |

Measured on flat ground with the 2-seat semi, without a trailer. On dirt and in mud its rear wheels spin when you press the pedal fully. On carpet and gravel the brakes are the limit, not the tyres, so stopping there takes about the same.

To change the grip, edit `Grip` in `Assets/Scripts/Editor/RoadImport.cs`, raise the number in `GetVersion`, and change the same values in `Assets/Tests/EditMode/RoadModelTests.cs`. For mud, change `MudGrip` and `MudDrag` in `Assets/Scripts/Wheel.cs`.

### After a rollover

| Rolled over | After holding R |
|---|---|
| <img src="images/unity-rollover.jpg" alt="The semi and the tank trailer on their sides beside the road" width="340"> | <img src="images/unity-recovered.jpg" alt="The semi and the tank trailer upright on the road" width="340"> |

Hold R for 2 seconds. The truck comes back upright on the nearest piece of road where nothing stands, facing the way it faced before. A trailer stays hitched and stands straight behind it. It costs nothing.

### Change the test road

1. For mud beside the road, select `Terrain` in the scene and paint with the layer `Mud`. The wheels feel it at once.
2. For the road, change the list `Tiles` at the top of `Assets/Scripts/Editor/LoopTestBuilder.cs`. It names the [road tiles](18-road-tiles.md) in driving order. The last tile must end where the first one starts, or Unity's Console says how far off it is. For the side road, change `SideTiles`. For the yard, change the numbers below the lists.
3. For the signs, posts, guardrail and poles, change the lists and numbers at the top of `Assets/Scripts/Editor/LoopTestProps.cs`. They count points of the road, 10 for each tile, so check them after you change the list of tiles. For the row of loads, change `Loads` in the same file, and for the forest the numbers at the top of `LoopTestNature.cs`.
4. In the menu, click **Night Haul > Build LoopTest scene**. This makes the whole scene again from `DriveTest`, so what you changed or painted by hand in `LoopTest` is lost.
5. [Run the PlayMode tests](07-testing.md). They drive every trailer around the loop.

## Pull a trailer

<img src="images/unity-trailers.jpg" alt="The semi in a row of parked trailers, hitched to the lowboy" width="100%">

Trucks 1 and 2 are the semis. The trailers stand in a row behind them.

1. Back up with S until the hitch is under the front of the trailer. Slow down for the last metres.
2. Stop when the text at the top says **H HITCH**. The hitch must be within half a metre of the pin, and the truck at most 15 degrees crooked.
3. Press H. The trailer locks on and its legs fold up. The truck waits until that is done.
4. To park the trailer, stop and press H again. The legs come down first, and then it lets go.

<img src="images/unity-trailer-pull.jpg" alt="The semi turning with the lowboy, seen from further back" width="100%">

When you reverse, steer the other way: to send the back of the trailer to the left, steer right.

## Load the tractor

| Up the ramps | On the low deck |
|---|---|
| <img src="images/unity-tractor-ramps.jpg" alt="The tractor from behind, driving up the two ramps of the lowboy" width="340"> | <img src="images/unity-tractor-loaded.jpg" alt="The tractor on the low deck of the lowboy, with the ramps up behind it" width="340"> |

The tractor starts behind the lowboy, facing its ramps.

1. Press 5 for the tractor, and drive close to the lowboy. Stop when the text at the top says **G open the ramps**.
2. Press G and wait until the ramps are down. They do not open when something is in their way.
3. Drive straight up the ramps, over the rear deck and down into the low deck. Slow down before the front step.
4. Press G again to close the ramps. You can reach them from the deck.

To unload, open the ramps and reverse out.

A semi can open the ramps of the trailer it pulls too, when it stands still. It does not drive off until they are up again.

Nothing holds the tractor on the deck yet, except its brakes.

## The parts

| Script | Does |
|--------|------|
| `Truck` | The driving. It needs `Throttle`, `Steer` and `Handbrake`, and does not care who sets them |
| `TruckControls` | Sets those three from the keyboard or gamepad. Switched off, it leaves the truck parked |
| `Trailer` | The hitch, the support legs, the ramps and the brakes of a trailer |
| `Wheel` | A wheel collider and the wheel you see. Trucks and trailers share it |
| `Road` | The middle line of the road. The truck uses it to come back after a rollover |
| `Ground` | Tells the wheels how well the ground grips and how muddy it is, on a road tile or where mud is painted on a Terrain |
| `ChaseCamera` | Follows a truck from behind, further away when it pulls a trailer, and turns around it |
| `DriverView` | On the camera. Changes between the chase camera and the driver's seat, and looks around in both |
| `TruckMirror` | A camera at a mirror, and its picture on the glass |
| `Dashboard` | Turns the steering wheel and the needles |
| `TruckPicker` | Keys 1 to 5 in the test scenes. It is with the tests, not in the game |

The trucks are in `Assets/Prefabs/Trucks`, the trailers in `Assets/Prefabs/Trailers` and the tractor in `Assets/Prefabs/Cargo`. Each prefab is the model with its weight, its balance point and the scripts.

## How it drives

- Six wheel colliders. The front two steer and the rear four drive.
- The gears change on their own. There are six, and the power stops for 0.4 seconds at each change.
- The top speed is 80 km/h, and 12 km/h in reverse. The limit is on the wheels, so they cannot race when they slip.
- The faster it goes, the less the front wheels turn. Full steering at top speed would tip it over.
- With no pedal pressed it rolls out slowly. Once it stands, it holds itself.
- The springs follow the weight of the truck, so a heavier truck does not sag.
- On a steep climb it does not change up. The pause in power would let it roll back.

Measured on flat ground, with an empty bed:

| Truck | Weight | 0 to 50 km/h | 0 to 75 km/h | Stops from 80 km/h in |
|-------|--------|--------------|--------------|-----------------------|
| Semi, 2 seats | 7,500 kg | 9.7 s | 18.6 s | 63 m |
| Semi, 4 seats | 8,100 kg | 10.3 s | 19.9 s | 60 m |
| Dump truck, 2 seats | 9,000 kg | 11.1 s | 21.7 s | 51 m |
| Dump truck, 4 seats | 9,600 kg | 11.7 s | 23.0 s | 51 m |

The tractor uses the same script, with four wheels: the front two steer and the rear two drive. It weighs 2,500 kg, reaches 25 km/h in 4.7 seconds, and its top speed is 30 km/h. Its tyres grip 30 percent more than those of the trucks, and keep their grip when they spin. Without that it gets stuck on the ramps.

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
