# 12. Decisions

[All guides](README.md)

The big choices and why we made them, newest first. Read this before you change one of them.

| Date | Decision | Why |
|------|----------|-----|
| 2026-12-26 | The mirror inside a semi works too. It looks through the back wall of the cab, down to the hitch | A real one would show only the cab wall. Three mirrors cost at most 0.4 ms more per picture than two, because they still take turns |
| 2026-12-26 | `LoopTest` holds every model for driving, with a side road and a mixed forest | One place shows whether all models fit together and drive well. It is a test scene, not a map of the game |
| 2026-12-26 | The needles of the gauges are parts of their own in the Blender files | The game can turn them, and there is one ready for fuel |
| 2026-12-26 | The dump truck gets a job of its own: giant potatoes, loose in its bed. That makes 11 loads in the first release, not 10 | It was built and drives, but no load used it. See [the dump truck job](11-cargo-design.md#the-dump-truck-job) |
| 2026-12-26 | The truck can run out of fuel and break down | Careful driving should help the truck too, not only the load. See [Fuel and breakdowns](04-game-design.md#fuel-and-breakdowns) |
| 2026-12-26 | A monster shoots burning arrows at the fuel tank | The tank must stay away from fire, but nothing in the game burned. See [the fire monster](11-cargo-design.md#the-fire-monster) |
| 2026-12-25 | Unity makes the lighter versions of the trucks, trailers and loads. They are not made in Blender, as they are for the nature models, road tiles and roadside props | Trucks have many moving parts, and Unity makes versions of each part. There is nothing to build again after a change to a model. See [Truck models](03-truck-models.md#lighter-versions-for-far-away) |
| 2026-12-25 | The old tractor is cargo that can be driven, and it drives itself onto the lowboy. It is kept with the other loads, not with the trucks | Loading it is part of the job, and one script drives it and the trucks. See [Driving](16-driving.md#load-the-tractor) |
| 2026-12-25 | The ramps of the lowboy are 2.62 m long, not 1.85 m | At 32 degrees the tractor got stuck or tipped over backwards. Now they are 22 degrees steep, and folded up they are as high as the truck |
| 2026-12-25 | Guardrails, signs and utility poles stop a truck. Reflector posts do not | A thin plastic post that stops a 9-tonne truck would feel wrong, like the [small plants](13-nature-models.md#use-one-in-a-scene) |
| 2026-12-25 | The roadside props are made by a script that takes its paint and tools from the dump truck's file | They always match the trucks, and small text files are easy to compare. See [Roadside props](19-roadside-props.md) |
| 2026-12-25 | The road is built from tiles that also fit turned around. This replaces the road painted on the Terrain | One model is a bend to the right and to the left, or a hill up and down, so there are half as many models. See [Road tiles](18-road-tiles.md) |
| 2026-12-25 | Carpet road grips most, then gravel, dirt and mud. Gravel keeps the normal grip | The choice of road should matter. Driving was tuned with the normal grip, so the others are measured against it. See [Driving](16-driving.md#how-each-surface-drives) |
| 2026-12-25 | Mirrors work only in the driver's view, and they take turns: one new picture each frame | Each mirror draws the world once more, which costs speed. Changed on 2026-12-26: the one inside a semi works too |
| 2026-12-25 | The mirrors see more than a flat mirror would, and do not change when you move your head | Real truck mirrors are curved for the same reason: you see the trailer and the road beside it |
| 2026-12-25 | The test road is painted on a Unity Terrain, and a script builds it | Replaced on 2026-12-25 by the road tiles. Until then, a few numbers in one file change the bends, the hill or the mud. See [Driving](16-driving.md#the-test-road) |
| 2026-12-25 | Mud is a painted layer of the Terrain, and the wheels read it | Anyone can paint more mud in Unity, with no extra objects |
| 2026-12-25 | Getting back on the road costs nothing, and the trailer stays hitched | It keeps test driving quick. A price can come with jobs and pay |
| 2026-12-25 | All eight trailers came into Unity in step 2, not only the lowboy, egg and log | They share their wheels, legs and hitch, so the other five were little extra work |
| 2026-12-25 | A hitched trailer and its semi do not collide with each other. The hitch stops the turn at 85 degrees | The Blender check shows that nothing touches up to there, and two colliding vehicles in one joint shake |
| 2026-12-25 | The asset sheets are PDFs made by scripts, one for each kind of asset, and the PDFs are in Git | Anyone can see every model without Blender or Unity, and the scripts make them again after a change. See [Asset sheets](17-asset-sheets.md) |
| 2026-12-25 | Step 2 uses the real truck and trailer models, not simple boxes | They were finished early, the driver's view needs a real cab, and boxes would mean tuning the driving twice |
| 2026-12-25 | One script drives all four trucks, and it does not read the keyboard itself | A fix reaches every truck, and in co-op another player's truck can use the same script. See [Driving](16-driving.md#the-parts) |
| 2026-12-25 | The front wheels turn less at speed | One key press gives full steering, and at top speed that would tip any truck |
| 2026-12-25 | The duck, the gnome, the jack-in-the-box and the livestock do not follow the look of the trucks. This replaces the rule that all animals are smooth toys | The strange loads must stand out, and the livestock looks better as shaggy highland cattle. See [how the strange loads look](11-cargo-design.md#how-the-strange-loads-look) |
| 2026-12-25 | The cow and the bull get their colours from one small picture, not from plain colours like every other model | Their hair fades smoothly from light to dark, and plain colours cannot do that |
| 2026-12-25 | The duck wears no hat, glasses, chain or swim ring | A plain bath duck is easier to recognise |
| 2026-12-25 | The livestock trailer has three gates on its side, one for each stall, and none at the rear | It carries three animals, and one gate for all of them makes no sense. The crew opens each gate and loads each animal on its own |
| 2026-12-25 | There are eight trailers, one Blender file each, and one script builds them all with the truck's own paint and wheels | They always match the trucks, and a change to a shared part is made once. See [Trailer models](14-trailer-models.md) |
| 2026-12-25 | The nature models are made by scripts, and their Blender files are not in Git | The scripts make the same files again in a few minutes, and small text files are easy to compare |
| 2026-12-25 | The truck drives through bushes and small plants. Trees, cactus, rocks, stumps and logs stop it | Small plants that stop a 9-tonne truck would feel wrong, and fewer hit boxes cost less |
| 2026-12-25 | Every pull request from outside the project needs our approval before its checks run | The repo is public, and the checks run on our own PC. See [Pipeline](09-pipeline.md#the-runner-pc) |
| 2026-12-25 | Truck `.blend` files are kept in `Tools/Blender/Trucks`, not in `Assets` | Unity tries to convert every `.blend` file in `Assets` with Blender |
| 2026-12-25 | Each truck has two models: 2 seats for single player and 4 seats for multiplayer | A second row of seats did not fit, so the 4-seat trucks have a wheelbase 0.77 m longer |
| 2026-12-25 | The old prototype is removed, and the game is rebuilt from step 2 of the plan | Every step from 2 on is done again, so nothing old counts as finished. The tag `before-rebuild` keeps the old version |
| 2026-12-24 | All models share one chunky style, set by the truck models. This replaces the low-poly style | Everything, nature included, must look like it belongs to the same game. See [How it looks](04-game-design.md#how-it-looks) |
| 2026-12-24 | The nights are endless. This replaces a fixed set of 7 nights | The danger grows with nights worked and money earned, so the crew chooses how far to push it. See [the forest level](11-cargo-design.md#the-forest-level) |
| 2026-12-24 | Each cargo has one quirk | Each one becomes its own driving puzzle. See [Cargo design](11-cargo-design.md) |
| 2026-12-23 | The Unity tests and builds run on our own PC | Unity rejects free licences on GitHub's servers. See [Pipeline](09-pipeline.md#why-unity-runs-on-our-own-pc) |
| 2026-12-23 | The runner starts when we open a pull request, not with Windows | Most of the time nothing else needs it |
| 2026-12-23 | The main README is only about the game. Technical guides are in `docs` | The README is the introduction to the game |

## Add a decision

Add a row at the top when a choice is hard to undo, or when someone would later ask "why is it like this?".

- Say what was chosen and what it replaces.
- Give the real reason, in one or two sentences.
- Do not delete an old row when a choice changes. Add a new row, and write "Replaced on" and the date in the old one.
