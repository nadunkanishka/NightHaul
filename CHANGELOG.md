# Changelog

All notable changes to Night Haul are listed here.
Versions follow [Semantic Versioning](https://semver.org/): `vMAJOR.MINOR.PATCH`.

## [Unreleased]

### Fixed

- You can look around in the view from behind the truck too, with the mouse or the right stick. Before, that worked only in the cab.
- Loose parts, holes and flickering faces on 27 models. The exhaust pipes of the trucks no longer look bitten off, pine tops and palm leaves sit on their trunks, and the snow on one willow no longer hangs folded down its front. The [asset review](docs/20-asset-review.md) lists them all.

## [0.0.6] - 2026-12-26

### Added

- The steering wheel turns, and the gauges show speed and engine speed, in all four trucks and the tractor. The gauge for fuel is ready, but there is no fuel yet.
- The mirror inside the semis works. It looks down to the hitch, so backing up to a trailer is easier.
- The `LoopTest` scene has every model for driving: a forest with all 150 nature models, a side road with the other road tiles, and the loads in a row in the yard.
- Checks for the four truck models. The pipeline now checks the trucks, trailers and cargo in Blender on every pull request, and a bad model stops it.
- 26 road tiles that snap together: carpet road (asphalt), gravel, dirt and mud, with straights, two bends, hills, and tiles that go from one surface to another. The ruts are real, and puddles shine in the headlights.
- The old tractor can be driven. It has a new, more detailed model with gauges, mirrors, lights and levers. Press 5 in the `DriveTest` or `LoopTest` scene.
- The ramps of the lowboy open and close with G. Drive the tractor up them and park it on the low deck.
- Each road surface has its own grip: carpet the most, then gravel, dirt and mud. On dirt the semi spins its wheels and slides a little in bends.
- The duck, the eggs, the milk and the six logs are in Unity, with their weights and hit boxes. They stand still on their trailers. The duck can show its dents.
- 18 roadside props in the look of the trucks: guardrails that snap together, eight signs, reflector posts, and utility poles with wires. They stand along the `LoopTest` road. The posts let a truck through, and the rest is solid.

### Changed

- In the `NatureTest` scene you drive the real dump truck, with the driver's view, in place of a truck made of grey boxes.
- Trucks, trailers and loads get simpler as they get farther away, so the game stays fast. The lamps stay complete.
- The ramps of the lowboy are longer and less steep.
- The `LoopTest` road is built from the new tiles. The loop has a new shape, 1.3 km long, and goes over all four surfaces.

## [0.0.5] - 2026-12-25

### Added

- Four new truck models in a chunky look: a dump truck and a semi, each with 2 seats for single player and 4 for multiplayer. All have full interiors and hit boxes.
- All four trucks drive, with keyboard or gamepad: automatic gears, brakes that turn into reverse, and a handbrake. Try them on the flat ground of the `DriveTest` scene, with loose crates in the dump trucks.
- Eight new trailer models for the semi: lowboy, egg, log, box, tank, livestock, flatbed and high-sided. The livestock trailer has a side gate with a ramp for each of its three animals.
- Both semis can pull all eight trailers. Back up to one and press H: it locks on, and the support legs fold up. Press H again when you stand still to park it and take another. They stand ready in the `DriveTest` scene.
- `LoopTest` scene: a 1.25 km loop of gravel road with bends, a 12 m hill and a mud patch, and a yard beside the start with the trucks and trailers. A careful lap takes a little under 2 minutes.
- Mud slows the wheels and takes away more than half of their grip.
- Rolled over or stuck? Hold R for 2 seconds. The truck and its trailer stand upright on the nearest free piece of road.
- Driver's view: press V to sit in the cab and look around with the mouse or the right stick. Both door mirrors show what is behind you.
- 150 nature models in the same look as the trucks: trees in green, autumn, snow and dead versions, plants, crops, rocks, stumps and logs. The solid ones stop the truck. They are in a test scene, not in the game yet.
- Nine new loads of cargo: a giant duck, white and brown eggs, milk, six kinds of log, crates, an old tractor, a shaggy cow and bull, a giant gnome and a jack-in-the-box. The eggs come cracked too, the duck can be dented and the box can pop open. They are Blender files and not in Unity yet.

### Removed

- The driving prototype: the truck, trailers, cargo, roads, props, drive scenes and controls. The game is being rebuilt from here. The Git tag `before-rebuild` keeps the old version.

## [0.0.4] - 2026-12-22

### Added

- `DriveLoop` scene: a 1.4 km loop of gravel road tiles on a Terrain, with a 14 m hill, a mud patch, guardrails, rocks and trees. A careful lap takes a little over 2 minutes.
- Mud lowers tyre grip: wheels copy the friction of the surface they stand on.
- Full cab interior, seen from the driver's eye.

### Fixed

- Reset puts the rig back on its wheels where it is, instead of dropping it.
- The loaded rig no longer rolls over at full steering lock, and the drive wheels no longer spin freely.
- The gearbox waits between shifts, so it no longer hunts between gears.

## [0.0.3] - 2026-12-21

### Added

- Log trailer hitched to the cab with a ConfigurableJoint at the fifth wheel. It brakes with the cab and can jackknife into it.

### Fixed

- Wheels sat inside the wheel arches: each wheel now carries its real share of the hitched rig's weight.
- Trailer landing legs clipped through the cab's rear tyres: they are cranked up, and the log trailer's legs sit further back.

## [0.0.2] - 2026-12-20

### Added

- Unity 6.6 URP project.
- Blender build scripts and models: truck cab, four trailers, five road types as snapping tiles, forest and roadside props.
- Drivable truck cab: 6 wheel colliders, rear-wheel drive, automatic 6-speed gearbox with reverse, keyboard and gamepad controls.
- Chase and cab cameras, and a flat `DriveTest` scene.
- Physics runs at 100 Hz.

## [0.0.1] - 2026-12-20

### Added

- Git and Git LFS setup, Unity `.gitignore` and `.gitattributes`.
- README with setup steps and the version plan.
- Release workflow: pushing a `v*` tag creates a GitHub release.
