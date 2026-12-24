# 11. Cargo design

[All guides](README.md)

> [!NOTE]
> **Planned, not built.** This page is the design for cargo, pay and nights. The trailers and the models for every lowboy load below exist, and so do the cow, the bull and the pen trailer. Loose cargo, jobs, pay, delivery places and scares do not.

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

Each cargo has one quirk, so each one is its own driving puzzle.

| Cargo | Kind | Trailer | Quirk | Delivered to |
|-------|------|---------|-------|--------------|
| Logs | Normal | `Trailer_Log` | Roll off one by one | Sawmill |
| Crates | Normal | `Trailer_Box` | None. The easy load, with low pay | Fuel station |
| Fuel tank | Normal | `Trailer_Tank` | The heaviest. Sloshes, and must stay away from fire | Fuel station |
| Old tractor | Normal | `Trailer_Lowboy` | Rolls off if its straps come loose | Farm |
| Livestock | Normal | `Trailer_Pen` | Panics when something is near, which warns the crew | Farm |
| Giant eggs | Weird | `Trailer_Eggs` | Crack on hard bumps | Diner |
| Giant duck | Weird | `Trailer_Lowboy` | Very heavy and top-heavy, and dents easily | Mansion |
| Giant milk carton | Weird | `Trailer_Lowboy` | Tall. Sloshes and pulls the truck in corners | Diner |
| Giant garden gnome | Weird | `Trailer_Lowboy` | Moves when nobody watches it, so the Spotter must look back | Mansion |
| Giant jack-in-the-box | Weird | `Trailer_Lowboy` | Bumps wind it up until it pops open | Mansion |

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
- **Low-poly.** Keep the round outline, but let the flat faces show, so the animals match the rest of the game.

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

## Notes for building it

- **Eggs** are ready first. `build_eggs` in `Tools/Blender/build_truck.py` already makes 21 separate eggs, each with its own convex collider. They need a Rigidbody and a cargo script.
- **Lowboy loads** come from `Tools/Blender/build_cargo.py`. Put a load's root on the lowboy's `CargoMount`. `Cargo_Duck` (yellow, with a hat, shades, a gold chain and a swim ring), `Cargo_Milk` and `Cargo_MilkBottle` are ready but not in a scene yet. The bottle is an extra that can ride behind the carton. Swap `Cargo_Duck` for `Cargo_Duck_Dented` after a hard hit; both have the same parts. `Cargo_Gnome`, `Cargo_JackBox` and `Cargo_Tractor` are ready too. Swap `Cargo_JackBox` for `Cargo_JackBox_Open` when it pops; it then stands well above the cab.
- **Livestock** comes from the same script: `Cargo_Cow` and `Cargo_Bull`, about 2.6 m long and 1.5 m wide at most. Put one on each `CargoMount_1` to `CargoMount_3` of `Trailer_Pen`. That trailer is a model only: it still needs its prefab, its mass and a place in the yard. The head, tail and legs are separate, for the panic.
- **Logs** are one joined mesh called `Cargo`, and the trailer's single collider fills the whole load space. Split both before logs can fall.
- **Mass.** The trailer masses in `Assets/Scripts/Editor/DriveTestBuilder.cs` include the load. Loose cargo brings its own mass, so change those to empty masses, then tune the wheel springs and run the rollover tests again.
