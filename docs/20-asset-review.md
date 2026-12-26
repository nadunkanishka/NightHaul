# 20. Asset review

[All guides](README.md)

On 2026-12-26 all 226 models were checked one by one for loose parts, missing parts and holes. **199 passed and 27 needed a repair. All 27 are repaired.** This page says what was wrong, so that a new model does not repeat it.

<img src="images/asset-review.jpg" alt="Four models before and after the repair: the exhaust tips of a truck, the bent guardrail, a plant with loose leaves, and a willow with folded snow" width="100%">

## What counts as a fault

- **Loose:** a fixed part that hangs 10 mm or more from the rest of the model
- **Hole:** a surface you can see through. Unity draws only the front of a surface, so one that faces the wrong way is a hole in the game. Blender draws both sides and hides this
- **Doubled:** two faces in the same place, which flicker, or a stray speck

## What was repaired

| Model | What was wrong | Repair |
|-------|----------------|--------|
| `Truck_Dump_2Seat`, `Truck_Dump_4Seat` | The exhaust tips faced the wrong way, and looked bitten off. You could see through the front rims from behind. The mud flaps (25 mm), the exhaust rack (20 mm) and the rear axles (15 mm) hung loose | Tips turned around, rims closed. New brackets, feet, axle clamps and spring saddles |
| `Truck_Semi_2Seat`, `Truck_Semi_4Seat` | The same, but the mud flaps were fine | The same |
| `Trailer_Lowboy` | The rear bumper with its lights and plate hung loose (25 mm) | Two hangers |
| `Trailer_Flatbed` | The four strap winches hung loose (20 mm) | Wider brackets |
| `Trailer_Livestock` | 192 doubled faces in the corners of the gates. Loose slats on the gates (8 mm) | Rails made shorter, slats set into the panel |
| `Cargo_Tractor` | The work lights (31 mm) and a pedal arm (17 mm) hung loose | Longer posts, and the arm moved |
| `Cargo_JackOpen` | The spring hung above the floor of the box (13 mm). One speck | Spring starts in the floor, speck removed |
| `Cargo_Cow`, `Cargo_Bull` | Specks and doubled faces in the fur | Removed. The coat looks the same |
| `Cargo_Crate` | 96 doubled faces in the corners | Two sides moved in a little |
| `Prop_Guardrail_Bent` | A bolt hung in the air behind the rail (26 mm) | Bolt put on the rail |
| `PineTree_1` to `3`, in green, autumn and snow | The top of the tree did not touch the trunk (60 to 220 mm). On `PineTree_Snow_3` only from far away | The trunk goes up into the top |
| `PalmTree_1` to `4` | The leaves did not touch the trunk (19 to 43 mm) | The leaves start inside the trunk |
| `Plant_4` | The leaves did not touch their stems (32 mm) | The stems go up to the leaves |
| `Willow_Snow_3` | The snow was folded over and hung down the front, with holes | New snow |

## What passed

| Kind | Passed |
|------|--------|
| Trailers | `Box`, `Egg`, `HighSide`, `Log`, `Tank` |
| Cargo | `Duck`, the four eggs, `MilkCarton`, `MilkBottle`, `Gnome`, `JackClosed` and the six logs |
| Roadside props | 17 of 18 |
| Road tiles | All 26 |
| Nature models | 136 of 150 |

These look like faults, but are not:

- Two tyres side by side are 18 mm apart, and a wheel is 10 mm from its axle, so that they can turn.
- The side panels of the high-sided trailer and the gates of the livestock trailer have up to 10 mm of room, because they come off or open.
- The axles and mud flaps of the trailers have gaps of 5 to 8 mm that nobody can see.
- The yolk of a cracked egg, the wires between two poles, and blades of grass stand on their own.
- A road tile has no underside.

These are small and were left as they are. They are gaps of 10 to 116 mm that are only in the versions for far away: `BirchTree_5` in three seasons, `Cactus_1`, `Cactus_4`, `CactusFlower_1`, `CactusFlowers_4`, `CommonTree_Dead_1` and its snow version, `Corn_1`, `Corn_2`, `PineTree_2`, `PineTree_Autumn_2`, `Plant_1`, `Plant_2`, `Plant_4`, `Prop_UtilityPole` and `Prop_UtilityPole_Leaning`.

## Why the old checks missed them

| Before | Now |
|--------|-----|
| A part could hang 3 cm loose, because wheel bolts do | 12 mm. Only wheels may have 3 cm |
| Nothing looked for surfaces that face the wrong way | The checks of the trucks, trailers and nature models look at each one from 24 sides |
| Nothing looked for doubled faces | The checks of the trucks, trailers and cargo do |
| Cargo and roadside props had no test for loose pieces | They have one |
| The nature check compared one piece with the rest, so two loose pieces that touch each other passed | Pieces that touch count as one, and it must stand on the ground |

The new checks were run on the old files too. They stop all the faults above, except the two that only show from far away or stay under 12 mm: `PineTree_Snow_3` and the slats of the livestock gates.

## Review a new model

1. Run the check for its kind: [trucks](03-truck-models.md#check-the-trucks), [trailers](14-trailer-models.md#check-the-trailers), [cargo](15-cargo-models.md#check-the-cargo), [nature](13-nature-models.md#build-them-again) or [roadside](19-roadside-props.md#build-them-again).
2. In Blender, open the **Viewport Shading** menu and turn on **Backface Culling**. Now Blender hides the back of a surface, like Unity. Turn the model around and look for holes.
3. Look at the far versions of nature models and props too. The checks look for loose parts only in the near one.
