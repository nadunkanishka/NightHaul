# 19. Roadside props

[All guides](README.md)

There are 18 props for the side of the road: guardrails, signs, reflector posts and utility poles. They are ready in Blender and not in Unity yet.

<img src="images/roadside-day.jpg" alt="The blue dump truck on a carpet road with a guardrail, signs, a reflector post and utility poles" width="100%">

They use the same paint, wood and steel as the [trucks](03-truck-models.md) and [trailers](14-trailer-models.md). The reflectors glow a little on their own, so that they stand out at night.

<img src="images/roadside-night.jpg" alt="The same road at night, lit by headlights" width="100%">

## What there is

| Kind | Names | Hit boxes |
|------|-------|-----------|
| Guardrail | `Guardrail_Straight`, `Guardrail_EndLeft`, `Guardrail_EndRight`, `Guardrail_Bent` | Yes |
| Warning signs | `Sign_BendLeft`, `Sign_BendRight`, `Sign_Hill`, `Sign_Slippery`, `Sign_Deer`, `Sign_Danger` | Yes |
| Arrows for the outside of a bend | `Sign_ChevronLeft`, `Sign_ChevronRight` | Yes |
| Reflector posts | `ReflectorPost`, `ReflectorPost_Leaning` | None. A truck drives through them |
| Utility poles | `UtilityPole`, `UtilityPole_Transformer`, `UtilityPole_Leaning` | Yes, but not for the fallen wire |
| Wires | `UtilityWires` | None |

Each file name starts with `Prop_`. Every prop has 2 distance versions: the far one has no rounded edges.

<img src="images/roadside-signs.jpg" alt="The eight signs" width="100%">

| Front | Back |
|---|---|
| <img src="images/roadside-guardrail-straight-front.jpg" alt="A straight guardrail from the front" width="340"> | <img src="images/roadside-guardrail-straight-back.jpg" alt="A straight guardrail from the back" width="340"> |
| <img src="images/roadside-guardrail-end-left-front.jpg" alt="The left end of a guardrail from the front" width="340"> | <img src="images/roadside-guardrail-end-left-back.jpg" alt="The left end of a guardrail from the back" width="340"> |
| <img src="images/roadside-guardrail-bent-front.jpg" alt="A bent guardrail from the front" width="340"> | <img src="images/roadside-guardrail-bent-back.jpg" alt="A bent guardrail from the back" width="340"> |
| <img src="images/roadside-sign-deer-front.jpg" alt="The deer sign from the front" width="340"> | <img src="images/roadside-sign-deer-back.jpg" alt="The deer sign from the back" width="340"> |
| <img src="images/roadside-sign-chevron-right-front.jpg" alt="The arrow sign from the front" width="340"> | <img src="images/roadside-sign-chevron-right-back.jpg" alt="The arrow sign from the back" width="340"> |
| <img src="images/roadside-reflector-post-front.jpg" alt="A reflector post from the front" width="340"> | <img src="images/roadside-reflector-post-back.jpg" alt="A reflector post from the back" width="340"> |
| <img src="images/roadside-reflector-post-leaning-front.jpg" alt="A leaning reflector post from the front" width="340"> | <img src="images/roadside-reflector-post-leaning-back.jpg" alt="A leaning reflector post from the back" width="340"> |
| <img src="images/roadside-utility-pole-front.jpg" alt="A utility pole from the front" width="340"> | <img src="images/roadside-utility-pole-back.jpg" alt="A utility pole from the back" width="340"> |
| <img src="images/roadside-utility-pole-transformer-front.jpg" alt="A utility pole with a transformer from the front" width="340"> | <img src="images/roadside-utility-pole-transformer-back.jpg" alt="A utility pole with a transformer from the back" width="340"> |
| <img src="images/roadside-utility-pole-leaning-front.jpg" alt="A leaning utility pole from the front" width="340"> | <img src="images/roadside-utility-pole-leaning-back.jpg" alt="A leaning utility pole from the back" width="340"> |

Every prop has its own page in the [asset sheets](asset-sheets/Props.pdf).

## Put them along a road

The front of each prop faces the driver. All of them stand on the ground at height 0, and their posts go on 0.4 to 1.2 m below it, so that a slope shows no gap.

- **Guardrail:** seen from the road, build it from left to right. Start with `EndLeft`, add as many `Straight` pieces as you need, and finish with `EndRight`. Each piece starts at the `End` marker of the one before. A straight piece is 4 m long. `Bent` fits anywhere a straight piece does. In a bend, turn each piece a little.
- **Reflector posts:** the red side faces the drivers who have the post on their own side of the road. The drivers who come the other way see the white side.
- **Utility poles:** put them 30 m apart on flat ground, and one `UtilityWires` at each pole, at the same place and with the same turn. The next pole goes at its `End` marker. The markers `Wire_1` to `Wire_3` show where the wires touch the pole. On a hill the wires do not fit yet.

<img src="images/roadside-rail.jpg" alt="A guardrail beside the road, with one bent piece" width="100%">

## Build them again

One Python script makes all the shapes and checks them. It takes about 10 seconds. To make only some, add their names at the end, such as `-- Prop_Sign_Deer`.

```
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 1 -P Tools/Blender/Roadside/roadside.py
```

It stops with an error when a prop has a hole, when a part sticks out of the hit boxes, when the far version is too heavy, when two guardrails do not meet, or when the picture on a warning sign does not fit on it. The fallen wire of the leaning pole is not checked against the hit boxes.

The Blender files go to `Tools/Blender/build/Roadside` and are not in Git. The script reads the paint and the mesh tools out of `Truck_Dump_2Seat.blend`, so a change to the truck's paint also reaches the props. Then [update the asset sheets](17-asset-sheets.md#update-the-sheets).
