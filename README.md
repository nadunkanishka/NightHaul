<p align="center">
  <img src="docs/images/cover.jpg" alt="Night Haul: a red logging truck with its headlights on, alone on a forest road at night" width="100%">
</p>

<p align="center">
  <b>A co-op horror game for 1 to 4 players about one truck, one bad road, and a forest that wants its things back.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/status-early%20development-e0a458?style=flat-square" alt="Status: early development">
  <img src="https://img.shields.io/badge/players-1--4%20co--op-8b1e1e?style=flat-square" alt="Players: 1 to 4, co-op">
  <img src="https://img.shields.io/badge/platform-Windows-1f3a5f?style=flat-square" alt="Platform: Windows">
  <img src="https://img.shields.io/badge/made%20with-Unity%206.6-222222?style=flat-square" alt="Made with Unity 6.6">
</p>

## The job is simple

Pick a load at the camp. Drive it through the forest. Deliver it before sunrise.

Some nights it is logs. Some nights it is a giant duck. Nobody at the camp will say where any of it came from, but it was all taken from deep in the woods, and the forest has noticed it is gone.

At first, it is only a fallen branch and a deer that stares for too long. Keep taking the money, and one night the road you drove an hour ago is not there any more. Then the trees in your mirrors start to look closer.

And one night, the radio answers you in your own voice.

<p align="center">
  <img src="docs/images/night-road.jpg" alt="The loaded log trailer seen from behind, heading into a dark forest" width="100%">
</p>

## What are we hauling tonight?

The crew votes on a job board. Safe loads pay a little. Strange loads pay a lot, and each one is trouble in its own way:

| Tonight's load | The problem |
|----------------|-------------|
| **Logs** | They roll off one by one |
| **Livestock** | They panic when something is near. Listen to them |
| **Giant eggs** | They crack on every hard bump |
| **A giant duck** | Far too heavy, far too tall, and it dents |
| **A giant milk carton** | It sloshes, and pulls the truck with it |
| **A giant garden gnome** | It moves when nobody is watching |

<sub>Planned. The trailers for logs, eggs and livestock are in the game today, but nothing falls off or panics yet. See the [cargo design](docs/11-cargo-design.md) for the full list.</sub>

## Your crew

Nobody can do everything. Every job needs the others, and someone always has to get out of the truck.

| Role | The job | The catch |
|------|---------|-----------|
| **Driver** | Steers, brakes and keeps the trailer straight | Sees almost nothing past the headlights |
| **Spotter** | Aims the roof spotlight and calls out danger | Cannot touch the controls |
| **Navigator** | Reads the paper map and works the CB radio | The map is not always right |
| **Wrangler** | Winches the truck, clears branches, straps the load | Works outside. In the dark. Alone. |

With two players, one drives and the other switches between the remaining three.

## What makes it scary

- **The truck is heavy.** Mud, steep hills, rotting bridges and a long trailer that wants to jackknife.
- **The cargo is loose.** Drive badly and you leave your pay on the road. Someone can always walk back for it.
- **Voices fade with distance.** Walk too far from the truck and your friends turn to static.
- **The forest is listening.** It learns your friends' voices, and it uses them.
- **Greed has a price.** Spend your money on better tyres, lights or a chainsaw bumper. But the more you earn, the more the forest notices you.

The nights go on until you get rich, escape, or stay with the forest forever. There are three ways this ends.

<table>
  <tr>
    <td width="50%"><img src="docs/images/night-cab.jpg" alt="The driver's view from the cab at night"></td>
    <td width="50%"><img src="docs/images/night-mud.jpg" alt="The truck in deep mud ruts at night"></td>
  </tr>
  <tr>
    <td align="center"><sub>The view from the driver's seat</sub></td>
    <td align="center"><sub>Mud: the first thing that will stop you</sub></td>
  </tr>
</table>

<sub>The night pictures use the game's real models and road, with lighting staged for the picture. Night lighting is not in the game yet.</sub>

## What you can drive today

Night Haul is in early development. Right now it is a driving prototype in daylight, with no monsters yet:

- A drivable truck with gears, heavy brakes, and chase and cab cameras
- Six trailers to hitch, haul and park: logs, box, tank, lowboy, one full of giant eggs and one with two cows and a bull
- A 1.4 km forest loop with a hill and a slippery mud patch

<table>
  <tr>
    <td width="50%"><img src="docs/images/drive-mud.jpg" alt="The truck hauling logs along the muddy part of the loop"></td>
    <td width="50%"><img src="docs/images/trailer-yard.jpg" alt="The truck beside the yard of parked trailers"></td>
  </tr>
  <tr>
    <td align="center"><sub>The mud patch on the forest loop</sub></td>
    <td align="center"><sub>The trailer yard. Yes, those are eggs</sub></td>
  </tr>
</table>

### Controls

| Action | Keyboard | Gamepad |
|--------|----------|---------|
| Drive | W / S | Right / left trigger |
| Steer | A / D | Left stick |
| Change camera | C | Y / Triangle |
| Look around | Hold right mouse and drag | Right stick |
| Hitch or unhitch the trailer | H | X / Square |
| Reset the truck | R | Select |

## The road ahead

| Version | Milestone | |
|---------|-----------|---|
| `v0.1.0` | Driving prototype | **In progress** |
| `v0.2.0` | Co-op prototype | |
| `v0.3.0` | One complete night | |
| `v0.4.0` | Store page and demo | |
| `v0.5.0` | Full production | |
| `v1.0.0` | Release | |

See the [changelog](CHANGELOG.md) for what is new.

## For developers

Everything technical is in the [docs folder](docs/README.md): setup, how the code works, step-by-step guides, tests, the pipeline and releases. Start with [Setup](docs/01-setup.md).
