# Changelog

All notable changes to Night Haul are listed here.
Versions follow [Semantic Versioning](https://semver.org/): `vMAJOR.MINOR.PATCH`.

## [Unreleased]

### Added

- Unhitch and hitch the trailer with H, or X / Square on a gamepad. It parks on landing legs with its brakes on, and couples again when the cab is backed under it.
- Trailer yard in both drive scenes: the box, tank, lowboy, egg and pen trailers stand parked beside the start, and any of them can be hitched.
- Giant duck (with a hat, shades, a gold chain and a swim ring), a dented version of it, and giant milk carton and bottle models for the lowboy trailer. They are not in a scene yet.
- Giant garden gnome, giant jack-in-the-box (closed and popped open) and old tractor models for the lowboy trailer. They are not in a scene yet.
- Livestock pen trailer with two cows and a bull aboard, parked in the yard of both drive scenes. It can be hitched like the others.
- Blend road tiles that turn gravel into mud and back along one tile.
- Undergrowth on the drive loop: grass, ferns, bushes, stumps and logs, with the trees in thickets.
- Four new truck models in a smooth, chunky look: a dump truck and a semi, each with 2 seats for single player and 4 for multiplayer. All have full interiors and hit boxes. They are Blender files and not in Unity yet.

### Changed

- Gravel, dirt and mud roads have soft, ragged edges and wheel tracks, and only wet ruts shine.
- Props use darker, muted colours that fit the ground.
- The cab, the garden gnome and the first spruce are rebuilt in a new smooth, rounded look with soft joints.
- The cab's hit boxes follow its shape, and now cover the frame behind the sleeper.

### Fixed

- Road tiles show their textures in Unity.

### Removed

- The driving prototype: the truck, trailers, cargo, roads, props, drive scenes and controls, including everything listed above except the four new truck models. The game is being rebuilt from here.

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
