# 11. Cargo design

[All guides](README.md)

> [!NOTE]
> **Planned, not built.** This page is the design for cargo, pay, nights and endings. The crew, the driving and the look are in [Game design](04-game-design.md).

## The idea

The crew hauls anything, from ordinary logs to a giant duck. Every load was taken from deep in the forest, and nobody at the camp says how it got there. The forest wants all of it back.

## One night

1. **Vote.** The job board at the camp offers 2 or 3 loads. Each shows its pay and its danger.
2. **Haul.** Drive the load through the forest.
3. **Deliver** before sunrise, at the place that ordered it.
4. **Get paid** for what arrives, minus damage.
5. **Spend.** Vote on upgrades, then take the next job. Nights go on until the crew reaches an ending.

Early nights carry one cargo type. Later nights can mix them.

## Pay

- Loads with many pieces, such as eggs, logs and potatoes, pay per piece.
- Single items, such as the duck, pay by condition. A dented duck pays less.
- Something that fell off can be winched back on, by anyone willing to go and get it.

## Cargo in the first release

Each cargo has one quirk, so each one is its own driving puzzle. The [trailers](14-trailer-models.md) and the [cargo](15-cargo-models.md) are ready in Blender, except the potatoes, and [half of the loads](15-cargo-models.md#in-unity) are in Unity too. None has its quirk yet.

| Cargo | Kind | Trailer | Quirk | Delivered to |
|-------|------|---------|-------|--------------|
| Logs | Normal | Log | Roll off one by one | Sawmill |
| Crates | Normal | Box | None. The easy load, with low pay | Fuel station |
| Fuel tank | Normal | Tank | The heaviest. Sloshes, and must stay away from [fire](#the-fire-monster) | Fuel station |
| Old tractor | Normal | Lowboy | Rolls off if its straps come loose | Farm |
| Livestock | Normal | Livestock pen | Panics when something is near, which warns the crew | Farm |
| Giant eggs | Weird | Egg | Crack on hard bumps | Diner |
| Giant duck | Weird | Lowboy | Very heavy and top-heavy, and dents easily | Mansion |
| Giant milk carton | Weird | Lowboy | Tall. Sloshes and pulls the truck in corners | Diner |
| Giant garden gnome | Weird | Lowboy | Moves when nobody watches it, so the Spotter must look back | Mansion |
| Giant jack-in-the-box | Weird | Lowboy | Bumps wind it up until it pops open | Mansion |
| Giant potatoes | Weird | None. They lie in the bed of the [dump truck](#the-dump-truck-job) | Bounce out on bumps and roll away | Farm |

### The dump truck job

| Front | Back |
|---|---|
| <img src="images/truck-dump-4seat.jpg" alt="The blue dump truck with four seats, from the front" width="340"> | <img src="images/truck-dump-4seat-back.jpg" alt="The dump truck from behind, with its bed" width="340"> |

The giant potatoes are the only load for the dump truck. All others go on a trailer behind the semi.

- They lie loose in the bed, with no straps. On bumps they bounce over the sides, and on a hill they keep rolling.
- At the farm the truck stops and tips its bed, and the potatoes roll out. Tipping it on a slope can turn the truck over.
- The job board shows that the job uses the dump truck.

### The fire monster

It comes only when the crew hauls fuel. It hides in the trees and shoots burning arrows at the tank.

- The glow of an arrow gives it away, and the Spotter can see it first.
- The light of the spotlight scares it off.
- An arrow in the tank keeps burning until a player gets out and removes it.

Its look is not decided, nor what happens when nobody removes the arrow in time: the fuel is lost, or the tank explodes.

## Cargo for later updates

| Cargo | Quirk |
|-------|-------|
| Jelly | Wobbles, and throws the truck off balance |
| Cheese wheel | Rolls away |
| Fizzy bottle | Blasts off if it is shaken too much |
| Snail | Slowly crawls off the trailer |
| Teddy bear | Asleep. Do not wake it |
| Beach ball | Weighs almost nothing and catches the wind |
| Bowling ball | Smashes through the side |
| Grandfather clock | Its chime attracts the forest |
| Bathtub | Full, and spills |
| Snow globe | Shaking it makes it snow around the truck |

## How the strange loads look

Most cargo follows [the look of the game](04-game-design.md#how-it-looks). These loads do not, on purpose. The [cargo models](15-cargo-models.md) show how they came out.

| | |
|---|---|
| **Livestock.** Highland cattle with one thick coat of hair in chunky locks. It hangs over the eyes and almost to the ground. The bull is golden on top and dark red at the feet, with long horns. The cow is white with black patches and a pink muzzle | <img src="images/cargo-livestock.jpg" alt="Shaggy cow and shaggy orange bull" width="380"> |
| **Giant duck.** A plain yellow bath toy: round head, fat body, black eyes, orange beak and feet. No clothes. Its dents show as pushed-in panels | <img src="images/cargo-duck.jpg" alt="Giant yellow bath duck" width="380"> |
| **Giant gnome.** A huge blue hat pulled down over the eyes, a big nose, a big pale beard and short arms. No eyes and no legs show, so nobody can tell where it is looking | <img src="images/cargo-gnome.jpg" alt="Giant gnome with a blue hat over its eyes" width="380"> |
| **Giant jack-in-the-box.** Smooth, matt and in calm colours, built up in raised layers. A jester waits inside | <img src="images/cargo-jack-open.jpg" alt="Open jack-in-the-box with a jester on a spring" width="380"> |

Later, the snail gets a fat body, eyes on short stalks and one big round shell. The teddy bear gets a tall, rounded body, tiny ears, stubby arms and sleepy eyes. Both are smooth toys, like the duck.

The giant potatoes have no look yet.

The look changes nothing about a cargo's quirk, pay or trailer.

## The forest level

The forest level decides how strange and how dangerous a night is. It rises with:

- nights worked
- all the money the crew has ever earned

Spending money does not lower it. A greedy crew meets the worst of the forest sooner.

| Level | New at this level |
|-------|-------------------|
| 1 | A fallen branch, and a deer that stares for too long |
| 2 | Stronger weather and more branches |
| 3 | A road that disappears |
| 4 | A rotting bridge |
| 5 | Trees that look closer in the mirrors |
| 6 | Dangers that only the Spotter can see |
| 7 | The radio answers in a player's own voice |

The job board follows the level too. At level 1 it is mostly normal cargo with one odd job. At the top nearly everything is weird, and it pays better.

## Endings

| Ending | How the crew gets it |
|--------|----------------------|
| **Get rich** | Save enough money to buy out the contract |
| **Escape** | Vote to give enough loads back to the forest, for no pay, until the safe road out opens |
| **The forest's driver** | The forest level passes the top before either of the others |

How much money, how many loads and how fast the level rises are not decided. Playtests will set them.

Next: [Decisions](12-decisions.md)
