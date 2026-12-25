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

- Loads with many pieces, such as eggs and logs, pay per piece.
- Single items, such as the duck, pay by condition. A dented duck pays less.
- Something that fell off can be winched back on, by anyone willing to go and get it.

## Cargo in the first release

Each cargo has one quirk, so each one is its own driving puzzle. The [trailers](14-trailer-models.md) are ready in Blender, but the cargo is not.

| Cargo | Kind | Trailer | Quirk | Delivered to |
|-------|------|---------|-------|--------------|
| Logs | Normal | Log | Roll off one by one | Sawmill |
| Crates | Normal | Box | None. The easy load, with low pay | Fuel station |
| Fuel tank | Normal | Tank | The heaviest. Sloshes, and must stay away from fire | Fuel station |
| Old tractor | Normal | Lowboy | Rolls off if its straps come loose | Farm |
| Livestock | Normal | Livestock pen | Panics when something is near, which warns the crew | Farm |
| Giant eggs | Weird | Egg | Crack on hard bumps | Diner |
| Giant duck | Weird | Lowboy | Very heavy and top-heavy, and dents easily | Mansion |
| Giant milk carton | Weird | Lowboy | Tall. Sloshes and pulls the truck in corners | Diner |
| Giant garden gnome | Weird | Lowboy | Moves when nobody watches it, so the Spotter must look back | Mansion |
| Giant jack-in-the-box | Weird | Lowboy | Bumps wind it up until it pops open | Mansion |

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

## How the animals look

Every animal is a chubby toy: cute, simple and a little wrong in a dark forest. This covers the livestock and the giant duck, and later the snail and the teddy bear.

- **Shape.** Big round head, fat body, short stubby legs. Few parts, all rounded.
- **Face.** Small black dot eyes set wide apart. A muzzle or beak is one simple shape. A sleeping animal has two short lines for eyes.
- **Colour.** Two to four flat colours each, with large, clear patches. No fur or feather texture.
- **Surface.** Matt, like soft vinyl. The duck's sunglasses, gold chain and swim ring are the exceptions: they shine. Its dents show as flat, bent panels.
- **Smooth.** Round shapes with soft joints and no flat faces. This is only for the animals. Everything else follows [the look of the game](04-game-design.md#how-it-looks).

| Animal | Look |
|--------|------|
| Livestock: cow | White with black patches, wide pink muzzle, short horns, a tuft of hair |
| Livestock: bull | Orange-brown, cream muzzle and chest patch, long dark horns |
| Giant duck | Yellow bath toy with a round head and body and a plump orange beak. Blue bucket hat, black sunglasses over its eyes, gold chain. Sits in a blue swim ring, so no feet show |
| Snail (later) | Fat body, dot eyes on short stalks, one big round shell |
| Teddy bear (later) | Tall rounded body, tiny ears, stubby arms, sleepy line eyes |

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
