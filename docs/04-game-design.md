# 4. Game design

[All guides](README.md)

> [!NOTE]
> **Planned, not built.** This page is the design for the crew, the driving and the look. Cargo, pay, nights and endings are in [Cargo design](11-cargo-design.md).

## The game

Night Haul is a co-op horror game for 1 to 4 players. The crew drives a truck through a forest at night, picks up a load at a camp and delivers it before sunrise. Every load was taken from deep in the woods, and the forest wants it back.

It should be tense and creepy, and also funny: the driver leaves the Wrangler behind, the winch drags a friend, someone hits the horn at the worst time.

## Driving

Driving is the main challenge. The truck is heavy and slow to react.

- Mud, steep hills and rotting bridges.
- A long trailer that can jackknife.
- Loose cargo that falls off or breaks when the driving is rough.
- A truck that can run out of fuel and break down.

### Fuel and breakdowns

- **Fuel.** Driving uses fuel, and a heavy load uses more. The gauge in the cab shows what is left. An empty tank stops the truck. The crew fills up at the camp, or carries a fuel can to the truck on the road.
- **Breakdowns.** Hard hits and rough driving damage the truck. Smoke and a warning light come first. Then it stops, until a player gets out and repairs it.

## The crew

Nobody can do everything.

| Role | Does | Cannot |
|------|------|--------|
| **Driver** | Steers and brakes | See much past the headlights |
| **Spotter** | Aims the roof spotlight and calls out danger | Touch the controls |
| **Navigator** | Reads the paper map and works the CB radio | Trust the map. It is not always right |
| **Wrangler** | Leaves the truck to winch, clear branches and strap the load | Stay safe. They are alone in the woods |

With 2 players, one drives and the other switches between the other three jobs.

Single player uses the 2-seat trucks, and multiplayer uses the 4-seat trucks. The job decides between the semi, which pulls a trailer, and the dump truck, which has [a job of its own](11-cargo-design.md#the-dump-truck-job). See [Truck models](03-truck-models.md).

## Voice

- Voices fade with distance. Too far from the truck, friends turn to static.
- The forest copies players' voices.
- Sometimes only the Spotter sees a danger, and must convince the Driver.

## Between nights

The crew shares one pot of money and votes on upgrades, such as tyres, lights and a chainsaw bumper. It can also vote to give a load back to the forest for no pay.

## How it looks

<img src="images/cargo-on-lowboy.jpg" alt="The blue semi pulling a giant yellow duck" width="100%">

Every model follows one style, nature included. The [truck models](03-truck-models.md) set it, and the [trailer](14-trailer-models.md), [nature](13-nature-models.md) [roadside props](19-roadside-props.md) and most [cargo models](15-cargo-models.md) follow it.

- Chunky shapes that look properly built, with clean panels and small rounded edges.
- Nature is a little sharper than soft, round shapes, so that it fits the trucks.
- Muted colours, fog and night light.
- Hit boxes that fit closely.
- Some loads are the exception, so that they stand out: the duck, the gnome and the jack-in-the-box are smooth toys, and the cow and the bull have shaggy coats. See [how the strange loads look](11-cargo-design.md#how-the-strange-loads-look).

## Not decided yet

- How one player does all four jobs alone.
- What happens to a player who is hurt or left behind.
- What a failed night costs.
- Whether getting the truck back on the road with R stays free.
- What the danger that only the Spotter sees looks like.
- The numbers for money and the forest level. Playtests will set them.

Next: [Roadmap](05-roadmap.md)
