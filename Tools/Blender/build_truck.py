"""Build the semi-truck cab and its hitchable trailers.

Run:  blender -b --factory-startup -P Tools/Blender/build_truck.py [-- Truck_Cab]

Outputs:
  Assets/Art/Models/Truck_Cab.fbx
  Assets/Art/Models/Trailer_Box.fbx, Trailer_Tank.fbx, Trailer_Log.fbx,
                    Trailer_Lowboy.fbx, Trailer_Pen.fbx, Trailer_Eggs.fbx
  Tools/Blender/previews/truck_front.png, truck_lineup.png
  Tools/Blender/build/truck.blend (not in Git)

FBX hierarchies (Unity names):
  Truck_Cab   Body, Door_L/R (pivot on front hinge), Wheel_* (pivot at axle
              centre), FifthWheel (hitch point), Collider
  Trailer_*   Body, Wheel_L1/R1/L2/R2, Kingpin (hitch point), Collider*,
              Cargo (log trailer only, so the load can be hidden or swapped),
              LandingLegs (inner legs and feet, modelled cranked up: move them
              down LEG_UP = 0.30 m to stand on the ground)
  Trailer_Lowboy  CargoMount: middle of the low deck, where a load from
              build_cargo.py stands
  Trailer_Pen  short single-axle farm trailer with three stalls for livestock:
              CargoMount_1..3 (front to back, one animal from build_cargo.py
              each), Divider_1/2 (gates between the stalls, pivot at the left
              wall), Gate_L/R (rear gates, pivot at the outer hinge)
  Trailer_Eggs  short single-axle stake trailer, a giant egg tray and 21
              comically large eggs: Egg_01..21 (pivot at the egg's base) with
              Collider_Egg_01..21, and Straps (hide them when eggs come
              loose). Unity parents each Collider_<Part> under <Part>.

Lights (separate objects so scripts can switch each one; pivot at the lens):
  Cab         Lamp_Low_L/R, Lamp_High_L/R, Lamp_Turn_FL/FR, Lamp_Turn_RL/RR,
              Lamp_Tail_L/R (tail + brake), Lamp_Reverse_L/R, Lamp_Marker
  Trailer_*   Lamp_Tail_L/R, Lamp_Turn_RL/RR, Lamp_Marker
  Points for Unity Light components: Headlight_L/R face forward,
  Taillight_L/R face backward (empty +Z in Unity = the way the light shines).

Interior (cab): hollow cab and sleeper with dash, gauges, seats, bunk and
door trims, all in Body. Moving parts are their own objects:
  SteeringWheel    pivot at the hub; turn it around its local Z (the column)
  Pedal_Clutch/Brake  pivot at the top hinge; Pedal_Gas pivot at the floor hinge
  GearLever        pivot at the base of the lever
  DriverEye        empty at the driver's eye, for the in-cab camera
  Collider_*       convex pieces that keep the cab hollow for physics;
                   parent Collider_Door_L/R under Door_L/R in Unity

Mirrors (cab):
  Mirror_L/R, Mirror_HoodL/HoodR   empty at the mount, the fold pivot
  MirrorFrame_*                    arms, housing and rims (pivot = the mount)
  MirrorGlass_*                    glass with UVs 0..1 for a RenderTexture
                                   (pivot = the mount)
  MirrorCam_L/R, MirrorCam_HoodL/R camera points, looking back and 6-10 deg out
  Every part is a direct child of the root (nesting breaks the FBX export).
  To fold a mirror in Unity, parent its Frame, Glass and Cam under Mirror_*.
Every trailer has its Kingpin at the same spot, so any trailer hitches to the
cab by placing Kingpin on FifthWheel. Left (_L) is the driver's left.
Blender -Y is forward (Unity +Z).
"""
import math
import os
import random
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import skin as sk  # noqa: E402
from skin import Skin  # noqa: E402
from common import xr  # noqa: E402

TRI_BUDGET = 65000              # cab + one trailer
WHEEL_R = 0.52                  # tyre radius (1.04 m tyre)
FIFTH_WHEEL = (0, 2.45, 1.22)   # cab hitch point
KINGPIN = (0, 0, 1.22)          # trailer hitch point (trailer origin below it)
FRONT = -0.9                    # trailer front face, relative to the kingpin
LEG_UP = 0.30                   # landing-leg feet height when cranked up
# landing legs at least this far behind the kingpin, so they clear the cab's
# rear tyres even at a 90 deg jackknife
GEAR_CLEAR = 2.4


# ---------------------------------------------------------------- wheels

TREAD_DEPTH = 0.018    # groove depth: ribs reach WHEEL_R, groove floors sit this far in
TIRE_SEGS = 28         # sides around the tyre
SHOULDER_BLOCKS = 24   # drive tyres: blocks per shoulder


def stud_ring(b, base, n, r, t, size, mat, a0=0.0):
    """n blocks evenly round the axis at radius r, axial position t."""
    for k in range(n):
        m = (base @ c.Matrix.Rotation(a0 + 2 * math.pi * k / n, 4, "Z")
             @ c.Matrix.Translation((r, 0, t)))
        b.block(m, size, mat)


def tire(b, center, w, side, outer, inside=False, drive=False):
    """One truck tyre on axis X; side +1 faces +X.

    The tread is a highway pattern cut into the lathe profile: straight ribs
    split by V grooves running round the tyre. drive tyres get deep shoulder
    blocks on their visible shoulder instead of the outer rib.
    outer adds the chrome rim and hub on the +side face.
    inside adds the back of the wheel on the -side face: sidewall bulge, a
    deep-dished dirty steel rim with hand holes, and the brake drum with its
    stud nuts sitting inside the dish."""
    R, h = WHEEL_R, w / 2
    g = R - TREAD_DEPTH
    d = -h
    if inside:
        p = [(0.16 * R, d - 0.045, "Metal"), (0.22 * R, d - 0.045, "Metal"),   # hub nose
             (0.24 * R, d - 0.03, "Metal"), (0.27 * R, d - 0.03, "Metal"),     # hub
             (0.46 * R, d - 0.03, "Metal"), (0.48 * R, d - 0.015, "Metal"),    # drum back
             (0.48 * R, d + 0.10, "RimDirty"), (0.56 * R, d + 0.10, "RimDirty"),  # disc
             (0.59 * R, d + 0.04, "RimDirty"), (0.61 * R, d + 0.005, "RimDirty"),  # dish, flange
             (0.64 * R, d - 0.006, "Tire"), (0.78 * R, d - 0.018, "Tire")]     # bead, bulge
    else:
        p = [(0.62 * R, d + 0.01, "Tire")]                                    # hidden face
    # tread across the width, from -h to +h
    sh = h - 0.03                       # where the shoulder meets the tread face
    p += [(0.90 * R, -h, "Tire"), (0.97 * R, -h + 0.012, "Tire")]
    lo = -sh
    p += [(R, -sh + 0.01)]
    lo = -sh + 0.01
    hi = sh - (0.06 if drive and outer else 0.01)
    n = 1 if drive else 2
    for k in range(n):
        gt = lo + (hi - lo) * (k + 1) / (n + 1)
        p += [(R, gt - 0.008), (g, gt), (R, gt + 0.008)]
    if drive and outer:                 # outer dual: blocks on the +side shoulder
        p += [(R, sh - 0.06), (g, sh - 0.055), (g, sh)]
    else:
        p += [(R, sh - 0.01)]
    p += [(0.97 * R, h - 0.012, "Tire"), (0.90 * R, h, "Tire")]
    p = [q if len(q) == 3 else (*q, "Tire") for q in p]
    if outer:
        p += [(0.78 * R, h + 0.012, "Tire"), (0.64 * R, h + 0.004, "Tire"),
              (0.62 * R, h, "Chrome"), (0.54 * R, h - 0.03, "Rim"),
              (0.30 * R, h - 0.03, "Chrome"), (0.30 * R, h + 0.02, "Chrome"),
              (0.20 * R, h + 0.04, "Chrome"), (0.08 * R, h + 0.10, "Chrome")]
    else:
        p += [(0.62 * R, h - 0.01, "Tire")]                                   # hidden face
    b.lathe(center, "X", p, TIRE_SEGS if outer else 20, cap_start=p[0][2], cap_end=p[-1][2], flip=side < 0)

    base = c.Matrix.Translation(center) @ c.AXIS_ROT["X"]
    f = -1 if side < 0 else 1           # flips axial positions like the lathe
    if inside:
        # stud nuts on the drum back, hand holes in the disc
        stud_ring(b, base, 10, 0.36 * R, f * (d - 0.04), (0.02, 0.02, 0.022), "Steel", 0.15)
        stud_ring(b, base, 5, 0.52 * R, f * (d + 0.098), (0.032, 0.055, 0.006), "Tire", 0.3)
    if outer:
        # wheel nuts round the hub and hand holes in the rim disc
        stud_ring(b, base, 10, 0.40 * R, f * (h - 0.02), (0.025, 0.025, 0.024), "Chrome")
        stud_ring(b, base, 5, 0.48 * R, f * (h - 0.029), (0.025, 0.05, 0.006), "Tire", 0.3)
    if drive and outer:                 # blocks on the shoulder you see
        stud_ring(b, base, SHOULDER_BLOCKS, R - TREAD_DEPTH / 2, f * (sh - 0.027),
                  (TREAD_DEPTH, 0.62 * R * 2 * math.pi / SHOULDER_BLOCKS, 0.062), "Tire")


def wheel(name, x, y, parent, dual, drive=False):
    """Wheel object with its pivot at the axle centre (x, y, WHEEL_R)."""
    s = 1 if x > 0 else -1
    b = c.MeshBuilder()
    if dual:
        tire(b, (x - s * 0.16, y, WHEEL_R), 0.28, s, outer=False, inside=True, drive=drive)
        tire(b, (x + s * 0.16, y, WHEEL_R), 0.28, s, outer=True, drive=drive)
        b.cylinder((x, y, WHEEL_R), 0.24, 0.14, "X", "Metal", segments=12)       # hub both tyres sit on
    else:
        tire(b, (x, y, WHEEL_R), 0.32, s, outer=True, inside=True)
    return b.to_object(name, parent, origin=(x, y, WHEEL_R))


def running_gear(b, axles, hub_x, hang_z, spring_x=0.50):
    """Axle housings out to the wheel hubs, leaf springs along each side and
    hangers up to the frame at hang_z, so the wheels are carried by the body."""
    for y in axles:
        b.tube((-hub_x, y, WHEEL_R), (hub_x, y, WHEEL_R), 0.09, "Metal", segments=10)
    y0, y1 = min(axles) - 0.55, max(axles) + 0.55
    for s in (1, -1):
        x0, x1 = xr(s, spring_x - 0.07, spring_x + 0.07)
        b.box((x0, y0, WHEEL_R + 0.04), (x1, y1, WHEEL_R + 0.14), "Metal", bevel=0.015)
        hangers = [y0 + 0.05, y1 - 0.05] + ([sum(axles) / 2] if len(axles) > 1 else [])
        for y in hangers:
            b.box((x0, y - 0.05, WHEEL_R + 0.14), (x1, y + 0.05, hang_z), "Metal")


def lamp_rect(body, lamp, x0, x1, z0, z1, yf, f, mat, rim=0.018):
    """Rectangular lamp with its lens face at y=yf, shining toward f
    (-1 forward, +1 back). The lens goes in lamp; a chrome frame standing
    proud of the lens goes in body, so the lens sits recessed."""
    ly = sorted((yf, yf - f * 0.03))
    lamp.box((x0, ly[0], z0), (x1, ly[1], z1), mat, bevel=0.006)
    fy = sorted((yf + f * 0.018, yf - f * 0.05))
    for lo, hi in (((x0 - rim, fy[0], z1), (x1 + rim, fy[1], z1 + rim)),
                   ((x0 - rim, fy[0], z0 - rim), (x1 + rim, fy[1], z0)),
                   ((x0 - rim, fy[0], z0), (x0, fy[1], z1)),
                   ((x1, fy[0], z0), (x1 + rim, fy[1], z1))):
        body.box(lo, hi, "Chrome")


def lamp_round(body, lamp, center, axis, sign, r, mat, segments=14):
    """Round lamp shining toward sign along axis: domed lens in lamp,
    chrome grommet ring around it in body."""
    lamp.lathe(center, axis, [(r, -0.01, mat), (0.85 * r, 0.012, mat),
                              (0.45 * r, 0.02, mat), (0, 0.023, mat)],
               segments, cap_start=mat, flip=sign < 0)
    body.lathe(center, axis, [(r, -0.012, "Chrome"), (r + 0.022, -0.012, "Chrome"),
                              (r + 0.022, 0.006, "Chrome"), (r + 0.004, 0.012, "Chrome"),
                              (r, -0.012, "Chrome")], segments, flip=sign < 0)


def lamp(name, root, center, build):
    """Make one Lamp_* object with its pivot at center."""
    lb = c.MeshBuilder()
    build(lb)
    return lb.to_object(name, root, origin=center)


def facing_back(ob):
    ob.rotation_euler.z = math.pi
    return ob


def mirror_cam(name, loc, s, out_deg, parent):
    """Camera point looking backwards and out_deg outward from the truck."""
    cam = c.empty(name, loc, size=0.1)
    cam.rotation_euler.z = math.pi - s * math.radians(out_deg)
    cam.parent = parent
    return cam


def side_mirror(s, root):
    """West-coast mirror: two arms and a brace from the cab side to a rod
    carrying the tall main mirror and a round spotter below it."""
    side = "L" if s > 0 else "R"
    m = c.MeshBuilder()
    for z in (1.98, 2.40):
        p0, p1 = xr(s, 1.15, 1.22)  # base plates sit into the leaning cab side
        m.box((p0, -1.31, z - 0.05), (p1, -1.21, z + 0.05), "Chrome", bevel=0.015)
    # one bent tube: out from the top plate, down behind the glass, back to the lower plate
    m.pipe([(s * 1.18, -1.26, 2.40), (s * 1.46, -1.175, 2.40), (s * 1.46, -1.175, 1.70)], 0.016, "Chrome", 8, bend=0.07)
    m.pipe([(s * 1.18, -1.26, 1.98), (s * 1.46, -1.175, 1.98)], 0.016, "Chrome", 8)
    gx = s * 1.56
    # main head: one rounded shell with the glass set into it behind a chrome lip
    h0, h1 = xr(s, 1.465, 1.655)
    head = Skin().add(sk.box((h0, -1.235, 1.915), (h1, -1.112, 2.485), 0.035))
    head.cut(sk.box((gx - 0.076, -1.127, 1.939), (gx + 0.076, -1.0, 2.461), 0.004), 0.006)
    head.mesh(m, "Plastic", 0.014, 300, [(lambda p: -1.150 - p[:, 1], "Chrome")])
    # spotter head on a short bracket from the rod
    m.box((*xr(s, 1.46, 1.50)[:1], -1.19, 1.76), (*xr(s, 1.46, 1.50)[1:], -1.17, 1.80), "Chrome")
    m.lathe((gx, -1.18, 1.78), "Y", [(0.0, -0.04, "Plastic"), (0.06, -0.035, "Plastic"),
                                     (0.08, -0.01, "Plastic"), (0.08, 0.035, "Chrome"),
                                     (0.07, 0.04, "Chrome")], 16, cap_end="Plastic")
    # All parts sit directly under the root: Blender's FBX exporter (with
    # bake_space_transform) mis-places anything nested two levels deep.
    pivot = (s * 1.20, -1.26, 2.19)
    ob = c.empty(f"Mirror_{side}", pivot, root, size=0.1)
    m.to_object(f"MirrorFrame_{side}", root, origin=pivot)
    c.mirror_glass(f"MirrorGlass_{side}", (gx, -1.123, 2.20), (0.15, 0.52), root, pivot)
    c.mirror_glass(f"MirrorGlass_Spot{side}", (gx, -1.137, 1.78), (0.14, 0.14), root, pivot,
                   round_segments=16)
    mirror_cam(f"MirrorCam_{side}", (gx, -1.10, 2.20), s, 6, root)
    return ob


def hood_mirror(s, root):
    """Round mirror on the fender stalk, looking back along the hood."""
    side = "L" if s > 0 else "R"
    cx, cy, cz = s * 1.32, -2.76, 2.00   # high enough to show over the dash
    m = c.MeshBuilder()
    m.lathe((cx, cy, cz), "Y", [(0.0, -0.04, "Chrome"), (0.06, -0.035, "Chrome"),
                                (0.085, -0.01, "Chrome"), (0.085, 0.013, "Chrome")],
            16, cap_end="Plastic")
    pivot = (cx, -2.72, 1.92)
    ob = c.empty(f"Mirror_Hood{side}", pivot, root, size=0.1)
    m.to_object(f"MirrorFrame_Hood{side}", root, origin=pivot)
    c.mirror_glass(f"MirrorGlass_Hood{side}", (cx, cy + 0.015, cz), (0.15, 0.15), root, pivot,
                   round_segments=16)
    mirror_cam(f"MirrorCam_Hood{side}", (cx, cy + 0.03, cz), s, 10, root)
    return ob


# ------------------------------------------------------------------- cab

BELT_Z = 2.22      # cab belt line: the sides lean inward above it
CAB_TOP = 3.55
TUMBLE = 0.06      # sides are 6 % narrower at the roof than at the belt


def in_cab(co):
    return -1.50 <= co.y <= 0.86 and co.z > BELT_Z - 1e-4


def tumble(co):
    """Tumblehome: lean the cab sides in above the belt line, like a real
    cab, so the glasshouse and sleeper are not a straight-sided box."""
    co.x *= 1 - TUMBLE * min(1.0, (co.z - BELT_Z) / (CAB_TOP - BELT_Z))
    return co


DOOR = [(-1.22, 1.20), (-1.22, 2.22), (-1.00, 2.95), (-0.14, 2.95), (-0.14, 1.20)]
# door glass with a dropped front corner, so the driver sees the mirrors
DOOR_GLASS = [(-1.16, 2.02), (-0.97, 2.86), (-0.24, 2.86), (-0.24, 2.30),
              (-0.74, 2.30), (-0.84, 2.02)]
WALL = 0.06        # cab skin thickness; the interior surface sits this far in
FLOOR_Z = 1.27     # top of the cab floor


def door(name, s, parent):
    """Door: one panel the full wall thickness, so closed it fills the
    opening in the cab side exactly. Painted outside, trimmed inside
    (armrest, pull handle, pocket, speaker), with the glass set in a
    real window opening."""
    x0, x1 = xr(s, 1.20 - WALL, 1.255)
    b = c.MeshBuilder()
    b.prism(DOOR, x0, x1, "Paint", bevel=0.015)
    inner = 1.20 - WALL + 0.001
    for f in b.bm.faces:   # the face toward the cab is trim, not paint
        if abs(f.calc_center_median().x) < inner and all(abs(v.co.x) < inner for v in f.verts):
            f.material_index = b._mat_index("Trim")
    win = c.MeshBuilder()
    win.prism(DOOR_GLASS, *xr(s, 1.0, 1.4), "Metal")   # cut faces: black rubber seal
    b.cut(win)
    b.prism(DOOR_GLASS, *xr(s, 1.222, 1.230), "Glass")
    # outside handle
    b.pipe([(s * 1.24, -0.38, 1.97), (s * 1.285, -0.38, 1.97), (s * 1.285, -0.21, 1.97), (s * 1.24, -0.21, 1.97)],
           0.013, "Chrome", 8, bend=0.03, turns=3)
    # inside: armrest, pull cup, door pocket, speaker, lock knob
    i0 = s * (1.20 - WALL)
    a0, a1 = xr(s, abs(i0) - 0.07, abs(i0))
    b.box((a0, -0.78, 1.93), (a1, -0.30, 2.00), "Seat", bevel=0.02)
    b.box((*xr(s, abs(i0) - 0.05, abs(i0))[:1], -0.95, 1.80),
          (*xr(s, abs(i0) - 0.05, abs(i0))[1:], -0.85, 1.86), "Chrome", bevel=0.008)
    p0, p1 = xr(s, abs(i0) - 0.05, abs(i0))
    b.box((p0, -0.95, 1.42), (p1, -0.40, 1.62), "Dash", bevel=0.015)
    b.lathe((i0, -0.30, 1.72), "X", [(0.0, 0.0, "Metal"), (0.07, 0.0, "Trim"),
                                    (0.085, 0.012, "Trim")], 16, flip=s > 0)
    b.cylinder((s * (abs(i0) + 0.02), -0.50, 2.30), 0.008, 0.05, "Z", "Chrome", segments=6)
    b.warp(tumble, in_cab, cut_z=BELT_Z)
    hinge = (x1 if s > 0 else x0, -1.22, 2.0)
    return b.to_object(name, parent, origin=hinge)


# --------------------------------------------------------- cab interior
# Left-hand drive: the driver sits on +X (the _L side).

DRIVER_X = 0.60
DRIVER_EYE = (DRIVER_X, -0.26, 2.52)
WHEEL_HUB = (DRIVER_X, -0.76, 2.08)
WHEEL_TILT = -math.radians(35)  # wheel tipped 35 deg from flat, toward the driver


def cab_shell():
    """Cab and sleeper as one hollow shell: the old solid prism with the
    cabin carved out (walls WALL thick), the door openings cut to the door
    outline and the windshield and sleeper windows cut through."""
    sh = c.MeshBuilder()
    rise = [k / 8 for k in range(9)]                 # roof sweeps up to the sleeper in one curve
    fairing = [(-0.55 + 0.90 * t, 3.10 + 0.45 * t * t * (3 - 2 * t)) for t in rise]
    shell = [(0.85, 1.15), (-1.32, 1.15), (-1.32, BELT_Z), (-1.05, 2.95),
             (-0.95, 3.10)] + fairing + [(0.85, CAB_TOP)]
    sh.prism(shell, -1.20, 1.20, "Paint", bevel=0.07,
             chamfer=[(-1.32, 0.10), (0.85, 0.14)], smooth=range(4, 14))
    cut = c.MeshBuilder()
    cavity = [(0.79, FLOOR_Z), (-1.26, FLOOR_Z), (-1.26, 2.21), (-0.97, 3.00),
              (-0.90, 3.04), (-0.40, 3.04), (-0.20, 3.10), (-0.02, 3.22),
              (0.14, 3.36), (0.32, 3.47), (0.79, 3.47)]
    cut.prism(cavity, -1.20 + WALL, 1.20 - WALL, "Trim")
    for s in (1, -1):
        cut.prism(DOOR, *xr(s, 1.0, 1.4), "Trim")                    # door jambs, seen from the seat
        cut.box((*xr(s, 1.0, 1.4)[:1], 0.25, 2.75), (*xr(s, 1.0, 1.4)[1:], 0.65, 3.10), "Metal")
    for x0, x1 in ((0.05, 1.06), (-1.06, -0.05)):
        cut.prism(windshield_quad(0.2), x0, x1, "Metal")
    sh.warp(tumble, in_cab, cut_z=BELT_Z)
    cut.warp(tumble, in_cab, cut_z=BELT_Z)
    sh.cut(cut)
    # the carved-out faces: headliner on the ceiling, mat on the floor
    trim = sh._mat_index("Trim")
    head, floor = sh._mat_index("Headliner"), sh._mat_index("FloorMat")
    for f in sh.bm.faces:
        if f.material_index == trim:
            if f.normal.z < -0.6:
                f.material_index = head
            elif f.normal.z > 0.6:
                f.material_index = floor
    return sh


def windshield_quad(depth):
    """(y, z) quad along the windshield slope, from just above the belt to
    under the brow, standing depth either side of the skin."""
    p0, p1 = c.Vector((-1.32, BELT_Z)), c.Vector((-1.05, 2.95))
    u = (p1 - p0).normalized()
    nrm = c.Vector((-u.y, u.x))
    g0, g1 = p0 + u * 0.05, p1 - u * 0.09
    return [tuple(g0 - nrm * depth), tuple(g1 - nrm * depth),
            tuple(g1 + nrm * depth), tuple(g0 + nrm * depth)]


def gauge(b, x, z, r, y=-0.975, angle=0.6):
    """Round gauge on the dash face: lit face, chrome bezel, needle."""
    b.lathe((x, y, z), "Y", [(0.0, 0.003, "Gauge"), (r, 0.003, "Chrome"),
                             (r + 0.008, 0.012, "Chrome"), (r + 0.012, 0.0, "Chrome")],
            16, cap_end="Chrome")
    m = (c.Matrix.Translation((x, y + 0.006, z)) @ c.Matrix.Rotation(angle, 4, "Y")
         @ c.Matrix.Translation((0, 0, r * 0.35)))
    b.block(m, (0.005, 0.003, r * 0.8), "Needle")


def seat(b, cx, s):
    """Air-ride truck seat: pedestal, bolstered cushion and backrest,
    headrest on posts, armrest on the inboard side."""
    b.box((cx - 0.17, -0.55, FLOOR_Z), (cx + 0.17, -0.22, 1.50), "Metal", bevel=0.02)
    b.lathe((cx, -0.38, 1.36), "Z", [(0.15, 0.0, "Dash"), (0.17, 0.04, "Dash"),
                                     (0.15, 0.08, "Dash"), (0.17, 0.12, "Dash")], 12)
    pad = Skin().add(sk.box((cx - 0.27, -0.68, 1.50), (cx + 0.27, -0.10, 1.66), 0.06))      # cushion
    for e in (-1, 1):
        pad.add(sk.limb([(cx + e * 0.25, -0.62, 1.64), (cx + e * 0.25, -0.18, 1.65)], [0.05, 0.05]), 0.04)
        pad.add(sk.limb([(cx + e * 0.235, -0.12, 1.72), (cx + e * 0.215, -0.045, 2.36)], [0.055, 0.045]), 0.05)
    pad.add(sk.plate([(-0.19, 1.60), (-0.05, 1.58), (0.035, 2.44), (-0.075, 2.44)], 0, cx - 0.25, cx + 0.25, 0.045), 0.05)
    pad.add(sk.box((cx - 0.14, -0.075, 2.50), (cx + 0.14, 0.045, 2.73), 0.045), 0.07)
    pad.add(sk.limb([(cx, -0.02, 2.38), (cx, -0.015, 2.56)], [0.05, 0.05]), 0.05)        # headrest
    pad.mesh(b, "Seat", 0.03, 440)
    ax = cx - s * 0.31
    b.box((ax - 0.035, -0.50, 1.86), (ax + 0.035, -0.08, 1.93), "Seat", bevel=0.02)
    b.box((ax - 0.015, -0.12, 1.70), (ax + 0.015, -0.06, 1.88), "Metal")


def interior(b):
    """Static cab interior, built into the body before the tumblehome warp."""
    F = FLOOR_Z
    # engine doghouse between the seats
    b.box((-0.30, -1.26, F), (0.30, -0.72, 1.52), "Trim", bevel=0.06)
    # dashboard: full width, wrapping under the windshield
    b.prism([(-1.26, 1.60), (-1.26, 2.20), (-1.05, 2.20), (-0.98, 2.18),
             (-0.98, 1.84), (-1.00, 1.62)], -1.13, 1.13, "Dash", bevel=0.02)
    b.box((-1.10, -0.99, 1.90), (1.10, -0.97, 1.93), "Trim")            # trim strip
    # driver's gauge cluster, high on the dash so it shows through the wheel
    b.box((0.30, -0.99, 1.95), (0.94, -0.972, 2.18), "Metal")
    b.box((0.28, -1.06, 2.18), (0.96, -0.99, 2.22), "Dash", bevel=0.012)
    gauge(b, 0.48, 2.10, 0.062, y=-0.972, angle=0.9)                    # speedo
    gauge(b, 0.76, 2.10, 0.062, y=-0.972, angle=-0.4)                   # tach
    for k in range(6):
        gauge(b, 0.37 + 0.11 * k, 1.995, 0.024, y=-0.972, angle=0.5 - 0.3 * k)
    # centre stack: switch rows, radio, park brake knobs
    b.box((-0.02, -0.995, 1.66), (0.28, -0.972, 2.07), "Metal")
    for row in range(2):
        for k in range(5):
            x = 0.025 + 0.052 * k
            z = 2.02 - 0.045 * row
            b.box((x, -0.985, z - 0.012), (x + 0.032, -0.962, z + 0.012),
                  "Turn" if (row, k) == (0, 4) else "Trim")
    b.lathe((0.07, -0.972, 1.88), "Y", [(0.0, 0.035, "Turn"), (0.028, 0.03, "Turn"),
                                        (0.028, 0.0, "Turn")], 4)        # trailer air
    b.lathe((0.18, -0.972, 1.88), "Y", [(0.0, 0.035, "Taillight"), (0.028, 0.03, "Taillight"),
                                        (0.028, 0.0, "Taillight")], 8)   # park brake
    b.box((0.02, -0.99, 1.69), (0.26, -0.962, 1.79), "Dash", bevel=0.006)
    b.box((0.06, -0.963, 1.73), (0.16, -0.958, 1.76), "Gauge")          # radio display
    # passenger side: glovebox and round vents
    b.box((-0.90, -0.985, 1.88), (-0.40, -0.972, 2.04), "Trim", bevel=0.005)
    b.box((-0.68, -0.972, 1.95), (-0.62, -0.962, 1.97), "Chrome")
    for x, z in ((1.04, 1.98), (-1.04, 1.98), (-0.22, 1.98), (-0.08, 1.98)):
        b.lathe((x, -0.975, z), "Y", [(0.0, -0.01, "Metal"), (0.04, 0.0, "Chrome"),
                                      (0.048, 0.008, "Chrome"), (0.05, 0.0, "Chrome")], 12)
    # steering column up to the wheel hub
    hub = c.Vector(WHEEL_HUB)
    axis = c.Vector((0, -math.sin(WHEEL_TILT), math.cos(WHEEL_TILT)))
    b.tube(tuple(hub - axis * 0.45), tuple(hub - axis * 0.04), 0.045, "Dash", segments=10)
    # shifter boot on the doghouse
    b.lathe((0.30, -0.76, 1.50), "Z", [(0.08, 0.0, "Dash"), (0.06, 0.05, "Dash"),
                                       (0.03, 0.11, "Dash")], 10)
    seat(b, DRIVER_X, 1)
    seat(b, -0.62, -1)
    # sleeper opening: side posts, header with a dome light, curtain rail
    for s in (1, -1):
        b.box((*xr(s, 0.95, 1.20 - WALL)[:1], -0.13, F), (*xr(s, 0.95, 1.20 - WALL)[1:], -0.07, 2.88),
              "Trim")
        for k in range(6):   # curtain pulled back in folds
            x = s * (0.78 + 0.03 * k)
            dy = 0.02 * (k % 2)
            b.box((x - 0.016, -0.125 + dy, 1.32), (x + 0.016, -0.095 + dy, 2.86), "Fabric")
    b.box((-1.14, -0.13, 2.88), (1.14, -0.07, 3.20), "Trim")
    b.box((-0.12, -0.16, 2.872), (0.12, -0.04, 2.882), "Reverse")
    b.tube((-0.98, -0.10, 2.865), (0.98, -0.10, 2.865), 0.008, "Chrome", segments=6)
    # sleeper: bunk on a storage base, pillow, cabinets over the bed
    b.box((-1.14, 0.22, F), (1.14, 0.79, 1.52), "Trim")
    for x0 in (-1.0, -0.33, 0.34):
        b.box((x0, 0.212, 1.32), (x0 + 0.62, 0.222, 1.47), "Dash", bevel=0.004)
    b.box((-1.12, 0.24, 1.52), (1.12, 0.79, 1.68), "Fabric", bevel=0.04)
    b.box((0.70, 0.30, 1.68), (1.08, 0.74, 1.78), "Headliner", bevel=0.04)
    # padded back wall behind the bunk, with a reading lamp
    b.box((-1.10, 0.765, 1.68), (1.10, 0.79, 3.08), "Fabric", bevel=0.01)
    for x in (-0.55, 0.0, 0.55):
        b.box((x - 0.004, 0.760, 1.70), (x + 0.004, 0.766, 3.06), "Trim")
    b.box((-1.10, 0.760, 2.36), (1.10, 0.766, 2.372), "Trim")
    b.lathe((0.80, 0.765, 2.70), "Y", [(0.0, -0.05, "Reverse"), (0.045, -0.04, "Chrome"),
                                       (0.05, 0.0, "Chrome")], 12)
    b.box((-1.08, 0.46, 3.13), (1.08, 0.79, 3.48), "Trim", bevel=0.02)
    for x in (-0.72, -0.36, 0.0, 0.36, 0.72):
        b.box((x - 0.004, 0.452, 3.15), (x + 0.004, 0.462, 3.46), "Dash")
    for x in (-0.54, -0.18, 0.18, 0.54):
        b.box((x - 0.04, 0.44, 3.16), (x + 0.04, 0.455, 3.175), "Chrome")
    # overhead console with the CB radio, and sun visors
    b.box((-0.55, -0.90, 2.94), (0.55, -0.50, 3.05), "Dash", bevel=0.02)
    b.box((-0.20, -0.506, 2.96), (0.20, -0.496, 3.02), "Metal")
    b.box((-0.08, -0.497, 2.98), (0.04, -0.492, 3.00), "Gauge")
    for x0, x1 in ((0.15, 1.00), (-1.00, -0.15)):
        b.box((x0, -0.95, 2.955), (x1, -0.70, 2.98), "Trim", bevel=0.008)


def steering_wheel(root):
    """Steering wheel, pivot at the hub. Its local Z is the column axis:
    turn it around local Z (Unity: local Y) to steer."""
    w = c.MeshBuilder()
    ring = [(0.21 + 0.022 * math.cos(a), 0.022 * math.sin(a), "Seat")
            for a in (2 * math.pi * k / 8 for k in range(9))]
    w.lathe((0, 0, 0), "Z", ring, 28)
    bmesh_weld(w)
    w.lathe((0, 0, 0), "Z", [(0.0, 0.035, "Chrome"), (0.03, 0.035, "Dash"),
                             (0.07, 0.03, "Dash"), (0.08, 0.0, "Dash"),
                             (0.06, -0.05, "Dash")], 16, cap_end="Dash")
    for a in (0.0, math.pi, math.pi / 2):          # spokes: sides and bottom
        m = c.Matrix.Rotation(a, 4, "Z") @ c.Matrix.Translation((0.14, 0, 0.0))
        w.block(m, (0.15, 0.045, 0.014), "Trim")
    ob = w.to_object("SteeringWheel", root)
    ob.location = WHEEL_HUB
    ob.rotation_euler.x = WHEEL_TILT
    return ob


def bmesh_weld(b):
    import bmesh
    bmesh.ops.remove_doubles(b.bm, verts=b.bm.verts, dist=1e-5)


def pedal(name, root, x, pivot, pad_lo, pad_hi):
    p = c.MeshBuilder()
    pad_top = ((pad_lo[0] + pad_hi[0]) / 2, (pad_lo[1] + pad_hi[1]) / 2, pad_hi[2])
    p.tube(pivot, pad_top, 0.012, "Metal", segments=6)
    p.box(pad_lo, pad_hi, "Dash", bevel=0.008)
    return p.to_object(name, root, origin=pivot)


def controls(root):
    """Moving parts, each its own object with the pivot where it turns."""
    steering_wheel(root)
    for name, x, wide in (("Pedal_Clutch", 0.40, 0.08), ("Pedal_Brake", 0.58, 0.11)):
        pedal(name, root, x, (x, -1.12, 1.62),
              (x - wide / 2, -1.02, 1.34), (x + wide / 2, -0.995, 1.46))
    g = c.MeshBuilder()   # floor-hinged throttle
    g.hull([(0.72, -1.12, 1.29), (0.82, -1.12, 1.29), (0.72, -0.98, 1.50),
            (0.82, -0.98, 1.50), (0.72, -0.96, 1.49), (0.82, -0.96, 1.49),
            (0.72, -1.10, 1.262), (0.82, -1.10, 1.262)], "Dash", bevel=0.006)
    g.to_object("Pedal_Gas", root, origin=(0.77, -1.12, 1.29))
    lv = c.MeshBuilder()
    base, top = (0.30, -0.76, 1.52), (0.27, -0.62, 1.98)
    lv.tube(base, top, 0.012, "Chrome", segments=8)
    lv.lathe(top, "Z", [(0.0, -0.03, "Dash"), (0.035, -0.02, "Dash"),
                        (0.04, 0.02, "Dash"), (0.025, 0.05, "Dash"), (0.0, 0.055, "Dash")], 12)
    lv.box((0.29, -0.64, 1.99), (0.32, -0.60, 2.01), "Turn")          # range splitter
    lv.to_object("GearLever", root, origin=base)
    c.empty("DriverEye", DRIVER_EYE, root, size=0.1)


def cab_colliders(root):
    """Convex pieces so the cab is hollow for physics too: hood, floor,
    dash, windshield, roof, back wall, side walls, seats, bunk, cabinets.
    Collider_Door_* sit where the closed doors are: parent each one under
    its Door_* in Unity (keeping world position) so it swings with it."""
    cc = c.convex_collider
    cc("Collider", [((-1.24, -3.40, 0.40), (1.24, -3.30, 0.82)), ((-1.27, -3.08, 0.40), (1.27, -1.50, 1.05)),
                    ((-1.24, -2.85, 1.10), (1.24, -1.88, 1.22)), ((-1.14, -3.10, 1.05), (1.14, -2.80, 1.37))], root)
    cc("Collider_Hood", [((-0.69, -3.14, 1.00), (0.69, -1.30, 1.35)), ((-0.58, -3.05, 1.95), (0.58, -1.30, 2.10))], root)
    # frame only: the trailer nose swings over the deck, through where fenders and stacks are
    cc("Collider_Frame", [((-0.50, 0.85, 0.60), (0.50, 3.56, 0.92))], root)
    cc("Collider_Floor", [((-1.25, -1.30, 0.40), (1.25, 0.85, FLOOR_Z))], root)
    cc("Collider_Dash", [((-1.14, -1.30, FLOOR_Z), (1.14, -0.98, 2.21))], root)
    cc("Collider_Windshield", [((-1.20, -1.32, 2.20), (1.20, -1.26, 2.26)),
                               ((-1.20, -1.05, 2.95), (1.20, -0.98, 3.04))], root)
    cc("Collider_Roof", [((-1.20, -1.05, 3.04), (1.20, -0.45, 3.12)),
                         ((-1.20, 0.25, 3.49), (1.20, 0.85, CAB_TOP))], root)
    cc("Collider_Back", [((-1.20, 0.79, FLOOR_Z), (1.20, 0.85, CAB_TOP))], root)
    for s in (1, -1):
        side = "L" if s > 0 else "R"
        cc(f"Collider_Cleaner_{side}", [((*xr(s, 0.77, 1.23)[:1], -1.79, 1.17), (*xr(s, 0.77, 1.23)[1:], -1.33, 2.12))], root)
        w0, w1 = xr(s, 1.20 - WALL, 1.20)
        cc(f"Collider_Side_{side}", [((w0, -0.14, 1.15), (w1, 0.85, 3.15)), ((w0, 0.28, 3.15), (w1, 0.85, CAB_TOP))], root)
        cc(f"Collider_Pillar_{side}", [((w0, -1.32, 1.15), (w1, -1.22, 2.22)),
                                       ((*xr(s, 1.08, 1.14)[:1], -1.05, 2.95),
                                        (*xr(s, 1.08, 1.14)[1:], -1.00, 3.04))], root)
        d0, d1 = xr(s, 1.20 - WALL, 1.255)
        cc(f"Collider_Door_{side}", [((d0, -1.22, 1.20), (d1, -0.14, 2.22)),
                                     ((d0, -1.00, 2.90), (d1, -0.14, 2.95))], root)
    for cx in (DRIVER_X, -0.62):
        cc(f"Collider_Seat_{'L' if cx > 0 else 'R'}",
           [((cx - 0.27, -0.68, FLOOR_Z), (cx + 0.27, -0.14, 1.70)),
            ((cx - 0.25, -0.08, 1.70), (cx + 0.25, 0.04, 2.72))], root)
    cc("Collider_Doghouse", [((-0.30, -1.26, FLOOR_Z), (0.30, -0.72, 1.52))], root)
    cc("Collider_Bunk", [((-1.14, 0.22, FLOOR_Z), (1.14, 0.79, 1.68))], root)
    cc("Collider_Cabinets", [((-1.10, 0.46, 3.13), (1.10, 0.79, 3.48))], root)


def build_cab():
    root = c.empty("Truck_Cab", size=1.0)
    b = c.MeshBuilder()

    # chassis: frame rails, catwalk, fifth wheel and its mount
    for q in (1, -1):
        b.box((*xr(q, 0.36, 0.48)[:1], -3.20, 0.60), (*xr(q, 0.36, 0.48)[1:], 3.50, 0.92), "Metal", bevel=0.02)
    for y in (-3.15, -1.30, 0.10, 1.25, 2.45, 3.40):     # crossmembers tie the two rails together
        b.box((-0.40, y, 0.64), (0.40, y + 0.10, 0.88), "Metal", bevel=0.02)
    b.box((-0.60, -1.30, 0.90), (0.60, 0.85, 1.17), "Metal", bevel=0.02)
    # front axle beam with leaf springs up to the frame
    b.box((-0.90, -2.42, 0.44), (0.90, -2.28, 0.56), "Metal", bevel=0.02)
    for s in (1, -1):
        sp0, sp1 = xr(s, 0.34, 0.48)
        b.box((sp0, -2.95, 0.54), (sp1, -1.75, 0.62), "Metal", bevel=0.015)
    # rear tandem: axle housings, springs, differentials, driveshafts
    running_gear(b, [1.85, 3.05], hub_x=0.62, hang_z=0.60)
    for y in (1.85, 3.05):
        b.cylinder((0, y, WHEEL_R), 0.20, 0.34, "Y", "Metal", segments=12)
    b.tube((0, -1.2, 0.62), (0, 1.70, WHEEL_R), 0.05, "Metal", segments=8)
    b.tube((0, 2.00, WHEEL_R), (0, 2.90, WHEEL_R), 0.05, "Metal", segments=8)
    b.box((-1.00, 1.05, 0.92), (1.00, 1.45, 0.97), "Metal")
    _, fy, fz = FIFTH_WHEEL
    b.box((-0.50, 2.08, 0.90), (0.50, 2.82, 0.96), "Metal", bevel=0.015)
    for q in (1, -1):                                    # stands the fifth wheel pivots on
        b.prism([(fy - 0.26, 0.94), (fy + 0.26, 0.94), (fy + 0.10, 1.15), (fy - 0.10, 1.15)],
                *xr(q, 0.30, 0.40), "Metal", bevel=0.015)
    # fifth wheel: round plate, two ramps at the back and the slot that guides the kingpin
    plate = Skin(mirror=True).add(sk.lathe([(0.47, fz - 0.10), (0.50, fz - 0.03), (0.50, fz - 0.02)], (0, fy, 0), round=0.02))
    plate.add(sk.box((0.12, fy, fz - 0.10), (0.42, fy + 0.66, fz - 0.01), 0.03), 0.06)
    plate.cut(sk.box((-0.3, fy - 0.05, fz - 0.3), (0.065, fy + 0.9, fz + 0.2), 0.05), 0.02)
    plate.cut(sk.plate([(0.05, fy + 0.40), (0.05, fy + 0.8), (0.24, fy + 0.8)], 2, fz - 0.3, fz + 0.2, 0.01), 0.03)
    plate.bend(lambda d, p: np.maximum(d, 0.95 * (p[:, 2] - fz) + 0.30 * (p[:, 1] - fy - 0.42)))   # ramps slope down
    plate.mesh(b, "Steel", 0.03, 440)

    # bumper: one pressed bar, wrapped round to the fenders, with its slots pressed in
    bar = Skin(mirror=True).add(sk.plate([(-0.2, -3.42), (1.06, -3.42), (1.20, -3.36), (1.29, -3.24), (1.30, -3.08),
                                          (1.10, -3.08), (1.02, -3.14), (-0.2, -3.14)], 2, 0.38, 0.84, 0.055))
    slots = [sk.box((0.74, -3.6, 0.525), (1.02, -3.385, 0.625), 0.03), sk.box((-0.3, -3.6, 0.50), (0.17, -3.385, 0.66), 0.03)]
    for slot in slots:
        bar.cut(slot, 0.025)
    bar.mesh(b, "Chrome", 0.03, 560, [(lambda p, f=slot[0]: np.maximum(
        f(np.column_stack([np.abs(p[:, 0]), p[:, 1:]])) - 0.004, -3.402 - p[:, 1]), "Metal") for slot in slots])
    for q in (1, -1):                                    # bumper irons back to the frame
        b.box((*xr(q, 0.36, 0.47)[:1], -3.20, 0.56), (*xr(q, 0.36, 0.47)[1:], -3.02, 0.74), "Metal", bevel=0.01)
    # grille: one chrome shell with an arched top and a deep opening
    shell = [(-0.3, 0.86), (0.64, 0.86), (0.655, 1.32), (0.60, 1.86), (0.52, 1.99), (0.36, 2.055), (-0.3, 2.07)]
    grille = Skin(mirror=True).add(sk.plate(shell, 1, -3.13, -2.90, 0.05))
    hole = [(-0.4, 0.95), (0.545, 0.95), (0.555, 1.32), (0.51, 1.80), (0.43, 1.90), (0.30, 1.945), (-0.4, 1.955)]
    grille.cut(sk.plate(hole, 1, -3.4, -3.06, 0.02), 0.02)
    grille.mesh(b, "Chrome", 0.03, 520, [(lambda p: np.maximum(sk.plate(hole, 1, -3.4, -3.06, 0.02)[0](
        np.column_stack([np.abs(p[:, 0]), p[:, 1:]])) - 0.004, -3.075 - p[:, 1]), "Metal")])
    for i, top in enumerate((1.84, 1.93, 1.955, 1.955, 1.955, 1.955, 1.955, 1.93, 1.84)):   # under the arch
        x = -0.48 + i * 0.12
        b.box((x - 0.022, -3.125, 0.93), (x + 0.022, -3.05, top), "Chrome", bevel=0.012)

    # hood, fenders and headlight pods: one pressed skin, every joint a real fillet
    nose = Skin(mirror=True)
    side = [(-2.98, 0.94), (-2.98, 1.84), (-2.90, 1.98), (-2.74, 2.045), (-2.0, 2.085), (-1.24, 2.12), (-1.24, 0.94)]
    nose.add(sk.plate(side, 0, -1.0, 1.0, 0.04))
    nose.bend(lambda d, p: -sk.smin(-d, 0.68 - 0.10 * np.clip((p[:, 2] - 1.30) / 0.6, 0, 1.3) - p[:, 0], 0.20))
    nose.bend(lambda d, p: d - 0.022 * np.exp(-(p[:, 0] / 0.13) ** 2) * (p[:, 2] > 1.8))    # raised centre line
    fender = [(-3.12, 0.80), (-3.10, 0.98), (-3.00, 1.12), (-2.82, 1.205), (-2.60, 1.24), (-2.10, 1.24), (-1.86, 1.20),
              (-1.66, 1.10), (-1.53, 0.95), (-1.50, 0.80)]
    nose.add(sk.plate(fender, 0, 0.45, 1.27, 0.06), 0.16)
    nose.add(sk.box((0.75, -3.06, 1.02), (1.15, -2.62, 1.385), 0.07), 0.10)                  # headlight pod
    nose.cut((lambda p: np.hypot(p[:, 1] + 2.35, p[:, 2] - WHEEL_R) - 0.64, 0, 0), 0.02)    # wheel arch
    nose.bend(lambda d, p: np.maximum(d, np.where(p[:, 0] < 0.52, 0.94 - p[:, 2], -9)))
    nose.mesh(b, "Paint", 0.035, 2000)

    mk = c.MeshBuilder()  # all cab marker lenses, one switchable object
    for s in (1, -1):
        side = "L" if s > 0 else "R"
        # headlight housing: high beam inboard, low beam outboard, front
        # turn signal across the top; each lens recessed in a chrome frame
        h0, h1 = xr(s, 0.76, 1.14)
        b.box((h0, -3.085, 1.045), (h1, -2.98, 1.36), "Chrome", bevel=0.03)
        for kind, a, e in (("High", 0.79, 0.94), ("Low", 0.96, 1.11)):
            lamp(f"Lamp_{kind}_{side}", root, (s * (a + e) / 2, -3.10, 1.155),
                 lambda lb, a=a, e=e: lamp_rect(b, lb, *xr(s, a, e), 1.08, 1.23,
                                                -3.10, -1, "Headlight"))
        lamp(f"Lamp_Turn_F{side}", root, (s * 0.95, -3.10, 1.30),
             lambda lb: lamp_rect(b, lb, *xr(s, 0.80, 1.10), 1.27, 1.33, -3.10, -1,
                                  "Turn", rim=0.012))
        # side marker on the fender
        lamp_round(b, mk, (s * 1.27, -2.90, 1.13), "X", s, 0.03, "Marker", segments=10)
        # hood mirror on a chrome stalk
        b.pipe([(s * 1.10, -2.70, 1.20), (s * 1.103, -2.70, 1.255), (s * 1.12, -2.702, 1.30), (s * 1.32, -2.765, 1.94)],
               [0.05, 0.035, 0.016, 0.014], "Chrome", 8)
        hood_mirror(s, root)
        # air cleaner beside the hood: can, two bands and a domed cap turned in one piece
        C, M = "Chrome", "Metal"
        can = [(0.10, 1.13, C), (0.19, 1.15, C), (0.225, 1.19, C), (0.23, 1.38, M), (0.24, 1.385, M), (0.24, 1.445, M),
               (0.23, 1.45, C), (0.23, 1.86, M), (0.24, 1.865, M), (0.24, 1.925, M), (0.23, 1.93, C), (0.23, 2.03, M),
               (0.255, 2.045, M), (0.255, 2.075, M), (0.235, 2.105, M), (0.12, 2.125, M), (0, 2.13, M)]
        b.lathe((s * 1.00, -1.56, 0), "Z", can, 16, cap_start=C)
        for z in (1.415, 1.895):                         # clamps back to the cab
            b.box((*xr(s, 0.95, 1.05)[:1], -1.36, z - 0.03), (*xr(s, 0.95, 1.05)[1:], -1.29, z + 0.03), M, bevel=0.01)
        # fuel tank: domed ends and both straps turned in one piece, on brackets off the frame
        tank = [(0.17, -0.635, C), (0.27, -0.625, C), (0.31, -0.59, C), (0.32, -0.54, C), (0.32, -0.53, M), (0.332, -0.525, M),
                (0.332, -0.475, M), (0.32, -0.47, C), (0.32, 0.47, M), (0.332, 0.475, M), (0.332, 0.525, M), (0.32, 0.53, C),
                (0.32, 0.54, C), (0.31, 0.59, C), (0.27, 0.625, C), (0.17, 0.635, C)]
        b.lathe((s * 0.95, -0.55, 0.72), "Y", tank, 20, cap_start=C, cap_end=C)
        for y in (-1.05, -0.05):
            b.box((*xr(s, 0.46, 0.72)[:1], y - 0.03, 0.50), (*xr(s, 0.46, 0.72)[1:], y + 0.03, 0.90), M, bevel=0.015)
        sh0, sh1 = xr(s, 0.48, 0.92)
        b.box((sh0, -1.45, 0.45), (sh1, -1.40, 0.92), "Metal", bevel=0.015)
        s0, s1 = xr(s, 0.90, 1.22)
        b.box((s0, -1.45, 0.45), (s1, -1.17, 0.53), "Chrome", bevel=0.02)
        b.box((s0, -1.45, 0.82), (s1, -1.17, 0.90), "Chrome", bevel=0.02)
        # grab handle behind the door
        b.pipe([(s * 1.17, -0.04, 1.40), (s * 1.255, -0.04, 1.40), (s * 1.255, -0.04, 2.40), (s * 1.16, -0.04, 2.40)],
               0.016, "Chrome", 8, bend=0.06)
        # black quarter fenders over the rear tandem: one rolled sheet each
        for y in (1.85, 3.05):
            arc = [math.radians(20 + 140 * k / 10) for k in range(11)]
            sheet = ([(y + 0.60 * math.cos(a), WHEEL_R + 0.60 * math.sin(a)) for a in arc]
                     + [(y + 0.565 * math.cos(a), WHEEL_R + 0.565 * math.sin(a)) for a in reversed(arc)])
            b.prism(sheet, *xr(s, 0.58, 1.24), "Metal", smooth=[*range(10), *range(11, 21)])
            b.pipe([(s * 0.44, y, 0.84), (s * 0.62, y, 1.04), (s * 0.62, y, 1.10)], 0.03, "Metal", 8, bend=0.06)
        bb0, bb1 = xr(s, 0.48, 1.20)
        b.box((bb0, 0.15, 0.50), (bb1, 0.75, 1.05), "Metal", bevel=0.05)
        side_mirror(s, root)
        # exhaust: pipe from the frame into a muffler canister, stack rising
        # out of the muffler top with a heat shield and a bent tip
        x, y = s * 1.10, 1.04
        steps = [(0.80, 0.07, M), (1.00, 0.07, M), (1.01, 0.075, C), (1.06, 0.15, C), (1.10, 0.17, C), (1.18, 0.174, M),
                 (1.23, 0.17, C), (1.64, 0.174, M), (1.69, 0.17, C), (1.76, 0.17, C), (1.81, 0.15, C), (1.88, 0.085, C), (2.08, 0.085, C),
                 (2.10, 0.11, C), (2.90, 0.11, C), (2.92, 0.085, C), (3.92, 0.085, C)]
        b.pipe([(s * 0.42, y, 0.80)] + [(x, y, z) for z, _, _ in steps] + [(x, y + 0.30, 4.18)],
               [0.07] + [q for _, q, _ in steps] + [0.085], [M] + [q for _, _, q in steps] + [C], 12, bend=0.14)
        # brackets from the sleeper back to the muffler and stack
        for z in (1.40, 2.40, 3.30):
            e0, e1 = xr(s, 0.98, 1.10)
            b.box((e0, 0.80, z), (e1, y, z + 0.05), "Chrome", bevel=0.015)
        # mudflap and hanger behind the rear tandem, small tail light
        mf0, mf1 = xr(s, 0.62, 1.22)
        b.box((mf0, 3.61, 0.25), (mf1, 3.65, 0.99), "Metal", bevel=0.015)
        b.pipe([(s * 0.42, 3.45, 0.84), (s * 0.42, 3.63, 0.985), (s * 1.24, 3.63, 0.985)], 0.035, "Chrome", 8, bend=0.10)
        # rear cluster on the frame end: tail/brake, turn, reverse
        hs0, hs1 = xr(s, 0.12, 0.50)
        b.box((hs0, 3.46, 0.66), (hs1, 3.56, 0.86), "Metal", bevel=0.02)
        for name, xx, r, mat in ((f"Lamp_Tail_{side}", 0.40, 0.045, "Taillight"),
                                 (f"Lamp_Turn_R{side}", 0.27, 0.045, "Turn"),
                                 (f"Lamp_Reverse_{side}", 0.16, 0.035, "Reverse")):
            lamp(name, root, (s * xx, 3.565, 0.76),
                 lambda lb, xx=xx, r=r, mat=mat: lamp_round(
                     b, lb, (s * xx, 3.565, 0.76), "Y", 1, r, mat))
        facing_back(c.empty(f"Taillight_{side}", (s * 0.40, 3.60, 0.76), root))
        # sleeper side window
        w0, w1 = xr(s, 1.17, 1.18)
        b.box((w0, 0.25, 2.75), (w1, 0.65, 3.10), "Glass")

    # split windshield: glass set in the openings cut through the shell
    for x0, x1 in ((0.05, 1.06), (-1.06, -0.05)):
        b.prism(windshield_quad(0.012), x0, x1, "Glass")
    interior(b)
    # chrome sun visor with marker lights, tucked into the roof edge
    b.prism([(-1.50, 2.90), (-1.475, 2.955), (-1.40, 3.00), (-1.28, 3.035), (-1.12, 3.06), (-0.94, 3.07),
             (-0.94, 2.99), (-1.12, 3.02), (-1.28, 2.995), (-1.40, 2.96), (-1.465, 2.92)],
            -1.20, 1.20, "Chrome", bevel=0.006, smooth=range(11))
    for x in (-0.6, -0.3, 0.0, 0.3, 0.6):
        b.box((x - 0.045, -1.27, 3.0), (x + 0.045, -1.16, 3.12), "Chrome", bevel=0.03)
        lamp_round(b, mk, (x, -1.27, 3.068), "Y", -1, 0.03, "Marker", segments=10)
    # roof air horns on the flat roof, ahead of the fairing
    for x in (-0.35, 0.35):
        b.lathe((x, -0.80, 3.18), "Y", [(0.03, 0.22, "Chrome"), (0.022, 0.20, "Chrome"), (0.024, 0.06, "Chrome"),
                                        (0.036, 0.0, "Chrome"), (0.075, -0.08, "Chrome"), (0.08, -0.09, "Metal"),
                                        (0.03, -0.02, "Metal")], 14, cap_start="Chrome", cap_end="Metal")
        b.box((x - 0.025, -0.68, 3.06), (x + 0.025, -0.60, 3.18), "Chrome", bevel=0.012)
    # lean the cab sides in above the belt line (doors get the same)
    b.warp(tumble, in_cab, cut_z=BELT_Z)
    mk.warp(tumble, in_cab)
    mk.to_object("Lamp_Marker", root)
    # cab and sleeper: ONE hollow shell, so cab, roof, fairing and sleeper
    # flow into each other with no seams, inside and out
    b.merge(cab_shell())

    b.to_object("Body", root)
    door("Door_L", 1, root)
    door("Door_R", -1, root)
    wheel("Wheel_FL", 1.04, -2.35, root, dual=False)
    wheel("Wheel_FR", -1.04, -2.35, root, dual=False)
    for i, y in ((1, 1.85), (2, 3.05)):
        wheel(f"Wheel_RL{i}", 0.90, y, root, dual=True, drive=True)
        wheel(f"Wheel_RR{i}", -0.90, y, root, dual=True, drive=True)
    c.empty("Headlight_L", (0.95, -3.14, 1.16), root)
    c.empty("Headlight_R", (-0.95, -3.14, 1.16), root)
    c.empty("FifthWheel", FIFTH_WHEEL, root)
    controls(root)
    # hood and hollow cab only; the open rear deck stays clear for the trailer nose
    cab_colliders(root)
    return root


# -------------------------------------------------------------- trailers

def trailer_common(b, root, rear, axles, deck_z, gear_y, frame=True, markers=()):
    """Running gear shared by all trailers: frame under the rear, wheels,
    landing legs, rear bumper, lights and mudflaps.
    markers: extra marker lamps as (center, axis, sign, material)."""
    mk = c.MeshBuilder()
    for center, axis, sign, mat in markers:
        lamp_round(b, mk, center, axis, sign, 0.03, mat, segments=10)
    for x in (-0.15, 0.0, 0.15):  # rear ID lights on the bumper
        lamp_round(b, mk, (x, rear - 0.02, 0.56), "Y", 1, 0.025, "MarkerRed", segments=10)
    mk.to_object("Lamp_Marker", root)
    if frame:
        b.box((-0.50, axles[0] - 1.2, 1.00), (0.50, rear - 0.2, deck_z), "Metal",
              bevel=0.02)
    legs = c.MeshBuilder()
    for s in (1, -1):
        g0, g1 = xr(s, 0.79, 0.91)
        # legs cranked up: feet clear the ground while the trailer is hitched.
        # The inner leg slides in the outer tube and still overlaps it when down.
        b.box((g0, gear_y, 0.48), (g1, gear_y + 0.12, deck_z), "Metal")
        i0, i1 = xr(s, 0.805, 0.895)
        legs.box((i0, gear_y + 0.015, LEG_UP + 0.06), (i1, gear_y + 0.105, 0.95), "Steel")
        f0, f1 = xr(s, 0.70, 1.00)
        legs.box((f0, gear_y - 0.09, LEG_UP), (f1, gear_y + 0.21, LEG_UP + 0.06), "Metal")
        # mudflap on a hanger bar, strut up to the frame
        fy = axles[-1] + 0.62
        mf0, mf1 = xr(s, 0.62, 1.22)
        b.box((mf0, fy, 0.25), (mf1, fy + 0.04, 0.95), "Metal")
        hb0, hb1 = xr(s, 0.45, 1.22)
        b.box((hb0, fy - 0.02, 0.95), (hb1, fy + 0.06, 1.02), "Metal")
        st0, st1 = xr(s, 0.45, 0.52)
        b.box((st0, fy - 0.02, 1.02), (st1, fy + 0.06, deck_z), "Metal")
        # rear cluster on top of the bumper: tail/brake outboard, turn inboard
        side = "L" if s > 0 else "R"
        hs0, hs1 = xr(s, 0.70, 1.12)
        b.box((hs0, rear - 0.06, 0.64), (hs1, rear + 0.02, 0.84), "Metal", bevel=0.01)
        for name, xx, mat in ((f"Lamp_Tail_{side}", 0.98, "Taillight"),
                              (f"Lamp_Turn_R{side}", 0.84, "Turn")):
            lamp(name, root, (s * xx, rear + 0.025, 0.74),
                 lambda lb, xx=xx, mat=mat: lamp_round(
                     b, lb, (s * xx, rear + 0.025, 0.74), "Y", 1, 0.05, mat))
        facing_back(c.empty(f"Taillight_{side}", (s * 0.98, rear + 0.06, 0.74), root))
        # bumper posts sit under the frame rails
        p0, p1 = xr(s, 0.40, 0.50)
        b.box((p0, rear - 0.25, 0.62), (p1, rear - 0.15, deck_z), "Metal")
    legs.to_object("LandingLegs", root)
    b.box((-0.95, gear_y + 0.02, 0.50), (0.95, gear_y + 0.10, 0.58), "Metal")
    # landing-leg crossmember, so the legs hang from the frame
    b.box((-0.95, gear_y, deck_z - 0.10), (0.95, gear_y + 0.12, deck_z), "Metal")
    running_gear(b, axles, hub_x=0.62, hang_z=deck_z)
    b.box((-1.15, rear - 0.20, 0.48), (1.15, rear - 0.02, 0.64), "Metal", bevel=0.02)
    b.cylinder((0, 0, KINGPIN[2] - 0.05), 0.05, 0.14, "Z", "Metal", segments=8)
    for i, y in enumerate(axles, 1):
        wheel(f"Wheel_L{i}", 0.90, y, root, dual=True)
        wheel(f"Wheel_R{i}", -0.90, y, root, dual=True)
    c.empty("Kingpin", KINGPIN, root)


def side_markers(x, z, amber_ys, red_y):
    """Side marker lamps on both sides at |x|, height z: amber at amber_ys,
    red at red_y (rear), facing outward."""
    out = []
    for s in (1, -1):
        out += [((s * x, y, z), "X", s, "Marker") for y in amber_ys]
        if red_y is not None:
            out.append(((s * x, red_y, z), "X", s, "MarkerRed"))
    return out


def build_box():
    root = c.empty("Trailer_Box", size=1.0)
    rear = FRONT + 13.6
    b = c.MeshBuilder()
    b.prism([(FRONT, 1.32), (FRONT, 4.00), (rear, 4.00), (rear, 1.32)], -1.27, 1.27,
            "Trailer", bevel=0.05, chamfer=[(FRONT, 0.10)])
    b.box((-1.20, FRONT + 0.02, 1.25), (1.20, rear, 1.32), "Metal")
    for s in (1, -1):
        b.box((*xr(s, 1.25, 1.30)[:1], FRONT + 0.12, 1.25),
              (*xr(s, 1.25, 1.30)[1:], rear, 1.38), "Metal", bevel=0.01)
        b.box((*xr(s, 1.25, 1.30)[:1], FRONT + 0.12, 3.93),
              (*xr(s, 1.25, 1.30)[1:], rear, 4.03), "Metal", bevel=0.01)
    # reefer unit on the front face: housing, grille, two fans
    b.hull([(sx * w, y, z) for sx in (1, -1) for w, y, zs in
            ((0.95, FRONT + 0.02, (2.55, 3.85)), (0.85, FRONT - 0.42, (2.65, 3.75)))
            for z in zs], "Steel", bevel=0.04)
    b.box((-0.75, FRONT - 0.45, 2.75), (0.75, FRONT - 0.41, 3.65), "Metal")
    for x in (-0.38, 0.38):
        b.cylinder((x, FRONT - 0.46, 3.20), 0.28, 0.04, "Y", "Steel", segments=16)
    # rear: door frame, two doors, lock bars, hinges
    b.box((-1.29, rear, 1.25), (1.29, rear + 0.05, 4.03), "Metal")
    for s in (1, -1):
        d0, d1 = xr(s, 0.02, 1.22)
        b.box((d0, rear + 0.05, 1.40), (d1, rear + 0.08, 3.92), "Trailer", bevel=0.01)
        for x in (0.35, 0.95):
            b.box((s * x - 0.02, rear + 0.08, 1.45), (s * x + 0.02, rear + 0.11, 3.86), "Chrome")
        h0, h1 = xr(s, 1.16, 1.26)
        for z in (1.8, 2.6, 3.4):
            b.box((h0, rear + 0.08, z), (h1, rear + 0.11, z + 0.08), "Metal")
    axles = [rear - 3.15, rear - 1.85]
    markers = side_markers(1.30, 1.315, [FRONT + 0.3, FRONT + 6.5], rear - 0.3)
    markers += [((x, rear + 0.11, 3.96), "Y", 1, "MarkerRed") for x in (-1.15, -0.2, 0.0, 0.2, 1.15)]
    trailer_common(b, root, rear, axles, deck_z=1.25, gear_y=FRONT + 2.2, markers=markers)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-1.29, FRONT - 0.45, 1.25), (1.29, rear + 0.12, 4.03))], root)
    return root


def build_tank():
    root = c.empty("Trailer_Tank", size=1.0)
    rear = FRONT + 12.4
    f, r = FRONT + 0.2, rear - 0.2
    zc = 2.45
    b = c.MeshBuilder()
    b.lathe((0, 0, zc), "Y", [(0.60, f, "Tank"), (0.95, f + 0.12, "Tank"),
                              (1.10, f + 0.40, "Tank"), (1.10, r - 0.40, "Tank"),
                              (0.95, r - 0.12, "Tank"), (0.60, r, "Tank")],
            20, cap_start="Tank", cap_end="Tank", scale=(1, 1, 0.88))
    for y in (f + 2.4, f + 5.0, r - 5.0, r - 2.4):
        b.cylinder((0, y, zc), 1.115, 0.08, "Y", "Metal", segments=20, scale=(1, 1, 0.88))
    top = zc + 1.10 * 0.88
    for y in (f + 2.0, (f + r) / 2, r - 2.0):
        b.cylinder((0, y, top + 0.05), 0.25, 0.16, "Z", "Metal", segments=12)
    b.box((-0.28, f + 1.0, top - 0.02), (0.28, r - 1.0, top + 0.04), "Steel")
    # ladder on the rear end
    for x in (-0.24, 0.20):
        b.box((x, r + 0.02, 1.45), (x + 0.04, r + 0.06, top + 0.05), "Chrome")
    for i in range(7):
        z = 1.60 + i * 0.28
        b.box((-0.22, r + 0.02, z), (0.22, r + 0.05, z + 0.03), "Chrome")
    # front cradle carrying the kingpin, rear subframe
    b.box((-0.55, FRONT, 1.25), (0.55, FRONT + 2.2, 1.52), "Metal", bevel=0.02)
    b.box((-0.95, FRONT + 1.55, 1.25), (0.95, FRONT + 1.72, 1.40), "Metal")
    b.box((-0.60, rear - 4.6, 1.00), (0.60, rear - 0.2, 1.52), "Metal", bevel=0.02)
    axles = [rear - 3.0, rear - 1.7]
    markers = (side_markers(0.55, 1.38, [FRONT + 0.5], None)
               + side_markers(0.60, 1.26, [rear - 4.4], rear - 0.5))
    trailer_common(b, root, rear, axles, deck_z=1.25, gear_y=FRONT + 1.6, frame=False,
                   markers=markers)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-1.12, FRONT, 1.00), (1.12, rear, top + 0.15))], root)
    return root


def build_log():
    root = c.empty("Trailer_Log", size=1.0)
    rear = FRONT + 13.0
    b = c.MeshBuilder()
    b.box((-0.45, FRONT, 1.05), (0.45, rear, 1.35), "Metal", bevel=0.02)
    for y in (FRONT + 0.4, FRONT + 4.0, rear - 5.0, rear - 0.8):
        b.box((-1.25, y, 1.35), (1.25, y + 0.18, 1.52), "Metal", bevel=0.02)
        for s in (1, -1):
            s0, s1 = xr(s, 1.12, 1.25)
            b.box((s0, y, 1.52), (s1, y + 0.18, 3.00), "Metal", bevel=0.015)
    axles = [rear - 3.0, rear - 1.7]
    markers = side_markers(0.45, 1.20, [FRONT + 0.2, FRONT + 6.5], rear - 0.3)
    trailer_common(b, root, rear, axles, deck_z=1.05, gear_y=GEAR_CLEAR, markers=markers)
    b.to_object("Body", root)

    # load: three rows of logs, slightly uneven so it reads as natural
    logs = c.MeshBuilder()
    rows = [(1.52 + 0.22, (-0.88, -0.44, 0.0, 0.44, 0.88)),
            (1.52 + 0.60, (-0.66, -0.22, 0.22, 0.66)),
            (1.52 + 0.98, (-0.44, 0.0, 0.44))]
    n = 0
    for z, xs in rows:
        for x in xs:
            r = 0.21 + 0.015 * ((n * 7) % 3 - 1)
            y0 = FRONT + 0.25 + 0.08 * ((n * 5) % 4)
            y1 = rear - 0.25 - 0.08 * ((n * 3) % 4)
            logs.lathe((x, 0, z), "Y", [(0.9 * r, y0, "Bark"), (r, y0 + 0.06, "Bark"),
                                        (r, y1 - 0.06, "Bark"), (0.9 * r, y1, "Bark")],
                       10, cap_start="Wood", cap_end="Wood")
            n += 1
    logs.to_object("Cargo", root)
    c.convex_collider("Collider", [((-1.25, FRONT, 1.05), (1.25, rear, 3.00))], root)
    return root


def build_lowboy():
    root = c.empty("Trailer_Lowboy", size=1.0)
    f = FRONT
    rear = f + 14.6
    b = c.MeshBuilder()
    # gooseneck over the fifth wheel, slope down to the low deck
    # gooseneck, drop, low deck, rise and rear deck as ONE piece, angled nose
    b.prism([(f, 1.30), (f + 0.15, 1.62), (f + 2.7, 1.62), (f + 3.5, 0.85),
             (f + 10.8, 0.85), (f + 11.4, 1.42), (rear, 1.42), (rear, 1.12),
             (f + 11.4, 1.12), (f + 10.8, 0.55), (f + 3.5, 0.55), (f + 2.7, 1.24),
             (f, 1.24)], -1.28, 1.28, "Steel", bevel=0.03, chamfer=[(f, 0.15)])
    for s in (1, -1):
        r0, r1 = xr(s, 1.27, 1.33)
        b.box((r0, f + 3.5, 0.52), (r1, f + 10.8, 0.88), "Steel", bevel=0.01)
        # loading ramp, hinged at the rear and folded up
        a = (rear, 1.42)
        d = (math.cos(math.radians(62)), math.sin(math.radians(62)))
        nrm = (-d[1], d[0])
        L, t = 1.5, 0.08
        p1 = (a[0] + L * d[0], a[1] + L * d[1])
        b.prism([a, (a[0] + t * nrm[0], a[1] + t * nrm[1]),
                 (p1[0] + t * nrm[0], p1[1] + t * nrm[1]), p1],
                *xr(s, 0.35, 1.05), "Steel", bevel=0.01)
        # landing legs reach up to the gooseneck, not the low deck
        g0, g1 = xr(s, 0.79, 0.91)
        b.box((g0, f + 2.2, 1.12), (g1, f + 2.32, 1.24), "Metal")
    axles = [f + 12.3, f + 13.6]
    markers = (side_markers(1.28, 1.43, [f + 0.5], None)
               + side_markers(1.33, 0.70, [f + 7.0], None)
               + side_markers(1.28, 1.27, [], rear - 0.3))
    trailer_common(b, root, rear, axles, deck_z=1.12, gear_y=f + 2.2, frame=False,
                   markers=markers)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-1.25, f, 1.24), (1.25, f + 2.7, 1.62))], root)
    c.convex_collider("Collider_Deck", [((-1.33, f + 2.7, 0.52), (1.33, f + 11.4, 0.88))], root)
    c.convex_collider("Collider_Rear", [((-1.30, f + 10.8, 1.12), (1.30, rear, 1.42))], root)
    c.empty("CargoMount", (0, f + 7.15, 0.85), root)   # middle of the low deck
    return root


PEN_DECK = 1.37      # top of the pen's floor
PEN_STALL = 3.0      # length of one stall: an animal is 2.6 m long
PEN_TOP = 2.74       # top of the walls: an animal looks over them


def pen_boards(b, lo, hi, axis, face, out):
    """Slatted wall between lo and hi along axis ("X" or "Y"), outer face at
    face, out = +1/-1 the way it faces: closed at the bottom, open higher up."""
    for z0, z1, mat, t in ((1.42, 1.67, "BarnRed", 0.04), (1.69, 1.94, "BarnRed", 0.04),
                           (2.16, 2.36, "BarnRed", 0.04), (2.60, PEN_TOP, "BarnWhite", 0.055)):
        d0, d1 = sorted((face - out * t, face))
        if axis == "Y":
            b.box((d0, lo, z0), (d1, hi, z1), mat, bevel=0.012 if mat == "BarnWhite" else 0)
        else:
            b.box((lo, d0, z0), (hi, d1, z1), mat, bevel=0.012 if mat == "BarnWhite" else 0)


def build_pen():
    root = c.empty("Trailer_Pen", size=1.0)
    front = FRONT + 0.20                     # inside of the front wall
    rear = front + 3 * PEN_STALL + 0.05
    b = c.MeshBuilder()
    for s in (1, -1):
        b0, b1 = xr(s, 0.40, 0.50)
        b.box((b0, FRONT + 0.6, 1.00), (b1, rear, 1.25), "Metal")
        r0, r1 = xr(s, 1.22, 1.30)           # rub rail
        b.box((r0, FRONT, 1.18), (r1, rear, 1.40), "Steel", bevel=0.01)
    b.box((-1.27, FRONT, 1.25), (1.27, rear, 1.33), "Metal")
    b.box((-1.22, FRONT, 1.33), (1.22, rear, PEN_DECK), "DeckWood")
    # walls: steel posts inside, boards outside, one board per half stall so the joints show
    posts = [front + i * PEN_STALL / 2 for i in range(7)]
    for s in (1, -1):
        p0, p1 = xr(s, 1.17, 1.25)
        for y in posts:
            y = min(max(y, FRONT + 0.05), rear - 0.05)
            b.box((p0, y - 0.045, PEN_DECK), (p1, y + 0.045, 2.66), "Steel")
        for i in range(3):
            y0 = FRONT if i == 0 else front + i * PEN_STALL + 0.006
            y1 = rear if i == 2 else front + (i + 1) * PEN_STALL - 0.006
            pen_boards(b, y0, y1, "Y", s * 1.30, s)
    pen_boards(b, -1.26, 1.26, "X", FRONT, -1)
    for x in (-0.6, 0.0, 0.6):
        b.box((x - 0.045, FRONT + 0.04, PEN_DECK), (x + 0.045, FRONT + 0.12, 2.66), "Steel")
    # straw: a trampled heap in each stall and loose stalks
    rnd = random.Random(7)
    for i in range(3):
        cy = front + (i + 0.5) * PEN_STALL
        rim = [(x, y) for x, y in ((0.98 * rnd.uniform(0.86, 1.0) * math.cos(a), 1.32 * rnd.uniform(0.86, 1.0) * math.sin(a))
                                   for a in (2 * math.pi * k / 18 for k in range(18)))]
        b.hull([(x, cy + y, PEN_DECK) for x, y in rim] + [(x * 0.72, cy + y * 0.72, PEN_DECK + 0.045) for x, y in rim], "Straw")
        for _ in range(16):
            at = (rnd.uniform(-1.0, 1.0), cy + rnd.uniform(-1.3, 1.3), PEN_DECK + rnd.uniform(0.02, 0.05))
            m = c.Matrix.Translation(at) @ c.Matrix.Rotation(rnd.uniform(0, math.pi), 4, "Z") @ c.Matrix.Rotation(rnd.uniform(-0.15, 0.15), 4, "Y")
            b.block(m, (rnd.uniform(0.22, 0.40), 0.022, 0.016), "Straw")
    axles = [rear - 2.1]
    markers = side_markers(1.32, 1.29, [FRONT + 0.3, front + PEN_STALL * 1.5], rear - 0.3)
    trailer_common(b, root, rear, axles, deck_z=1.25, gear_y=FRONT + 2.2, markers=markers)
    b.to_object("Body", root)

    for i in (1, 2):                         # tube gates between the stalls
        y = front + i * PEN_STALL
        g = c.MeshBuilder()
        for z in (1.55, 1.85, 2.15, 2.48):
            g.tube((-1.12, y, z), (1.12, y, z), 0.025, "Steel", segments=6)
        for x in (-1.12, 0.0, 1.12):
            g.tube((x, y, 1.50), (x, y, 2.53), 0.032, "Steel", segments=6)
        g.to_object(f"Divider_{i}", root, origin=(1.15, y, PEN_DECK))
        c.convex_collider(f"Collider_Divider_{i}", [((-1.15, y - 0.03, 1.50), (1.15, y + 0.03, 2.53))], root)
    for s, side in ((1, "L"), (-1, "R")):    # rear gates, braced like barn doors
        g = c.MeshBuilder()
        x0, x1 = xr(s, 0.015, 1.24)
        pen_boards(g, x0, x1, "X", rear + 0.05, 1)
        for x in (0.07, 1.185):
            u0, u1 = xr(s, x - 0.055, x + 0.055)
            g.box((u0, rear + 0.045, 1.40), (u1, rear + 0.085, PEN_TOP), "BarnWhite", bevel=0.01)
        g.box((x0, rear + 0.045, 1.40), (x1, rear + 0.085, 1.50), "BarnWhite", bevel=0.01)
        w, h, mid = 1.0, 1.10, c.Vector((s * 0.6275, rear + 0.06, 2.05))
        for a in (1, -1):
            m = c.Matrix.Translation(mid) @ c.Matrix.Rotation(a * math.atan2(h, w), 4, "Y")
            g.block(m, (math.hypot(w, h), 0.03, 0.09), "BarnWhite")
        for z in (1.62, 2.45):               # hinges
            h0, h1 = xr(s, 1.10, 1.27)
            g.box((h0, rear + 0.08, z), (h1, rear + 0.10, z + 0.07), "Metal")
        if s > 0:                            # latch across the middle
            g.box((-0.14, rear + 0.085, 2.02), (0.20, rear + 0.11, 2.09), "Metal")
        g.to_object(f"Gate_{side}", root, origin=(s * 1.25, rear + 0.05, PEN_DECK))
        c.convex_collider(f"Collider_Gate_{side}", [((x0, rear, 1.40), (x1, rear + 0.11, PEN_TOP))], root)
        w0, w1 = xr(s, 1.17, 1.30)
        c.convex_collider(f"Collider_Wall_{side}", [((w0, FRONT, 1.37), (w1, rear, PEN_TOP))], root)
    c.convex_collider("Collider", [((-1.30, FRONT, 1.00), (1.30, rear, PEN_DECK))], root)
    c.convex_collider("Collider_Front", [((-1.26, FRONT, 1.37), (1.26, FRONT + 0.12, PEN_TOP))], root)
    for i in range(3):                       # an animal's middle is 0.13 m ahead of its origin
        c.empty(f"CargoMount_{i + 1}", (0, front + (i + 0.5) * PEN_STALL + 0.13, PEN_DECK), root)
    return root


EGG_DECK = 1.37      # top of the flatbed deck
EGG_H, EGG_R = 1.00, 0.36    # a 1 m egg
EGG_SINK = 0.14              # how far each egg sits down into its cup
EGG_COLS = (-0.80, 0.0, 0.80)
EGG_PITCH = 0.85             # row spacing along the trailer
TRAY_TOP = EGG_DECK + 0.10


def egg_radius(z):
    """Egg profile: blunt bottom, pointed top, widest 42 % up."""
    zc = 0.42 * EGG_H
    a = zc if z < zc else EGG_H - zc
    return EGG_R * math.sqrt(max(0.0, 1 - ((z - zc) / a) ** 2)) * (1 - 0.08 * max(0.0, z - zc) / a)


EGG_ZS = [0.0, 0.03, 0.10, 0.22, 0.42, 0.60, 0.76, 0.88, 0.96, 1.0]


def egg(name, x, y, mat, root):
    """One giant egg sitting in its cup; pivot at the bottom of the egg."""
    base = (x, y, TRAY_TOP - EGG_SINK)
    e = c.MeshBuilder()
    e.lathe(base, "Z", [(egg_radius(z * EGG_H), z * EGG_H, mat) for z in EGG_ZS], 16)
    e.to_object(name, root, origin=base)
    # faceted hull of the egg: square slices at a few heights
    boxes = []
    for z in (0.06, 0.25, 0.42, 0.65, 0.88, 0.99):
        r = egg_radius(z * EGG_H) * 0.97
        boxes.append(((x - r, y - r, base[2] + z * EGG_H), (x + r, y + r, base[2] + z * EGG_H)))
    c.convex_collider(f"Collider_{name}", boxes, root)


def strap_over(st, y, top):
    """Ratchet strap across one row: from a winch, up the outer egg, over the
    three tops, down to the other winch."""
    pts = [(-1.24, y, 1.30)]
    xo = EGG_COLS[0]
    for z in (0.30, 0.50, 0.66, 0.80, 0.92, 1.0):
        pts.append((xo - egg_radius(z * EGG_H) - 0.015, y, top - EGG_H + z * EGG_H + 0.015))
    pts += [(x, y, top + 0.015) for x in EGG_COLS]
    pts += [(-px, py, pz) for px, py, pz in reversed(pts[:-3])]
    for a, b in zip(pts, pts[1:]):
        st.tube(a, b, 0.012, "Strap", segments=4)


def build_eggs():
    root = c.empty("Trailer_Eggs", size=1.0)
    rear = FRONT + 7.4
    b = c.MeshBuilder()
    # main beams, deck, side rub rails with stake pockets
    for s in (1, -1):
        b0, b1 = xr(s, 0.40, 0.50)
        b.box((b0, FRONT + 0.6, 1.00), (b1, rear, 1.25), "Metal")
    b.box((-1.27, FRONT, 1.25), (1.27, rear, 1.33), "Metal")
    b.box((-1.22, FRONT, 1.33), (1.22, rear, EGG_DECK), "DeckWood")
    for i in range(1, 12):                  # plank seams
        x = -1.22 + i * 2.44 / 12
        b.box((x - 0.004, FRONT, EGG_DECK), (x + 0.004, rear, EGG_DECK + 0.002), "Metal")
    stakes = [FRONT + 0.6 + i * (7.4 - 0.9) / 4 for i in range(5)]
    for s in (1, -1):
        r0, r1 = xr(s, 1.22, 1.30)
        b.box((r0, FRONT, 1.18), (r1, rear, 1.40), "Steel", bevel=0.01)
        st0, st1 = xr(s, 1.22, 1.29)
        for y in stakes:
            b.box((st0, y - 0.04, 1.40), (st1, y + 0.04, 1.95), "Steel")
        bd0, bd1 = xr(s, 1.29, 1.32)
        for z in (1.48, 1.74):
            b.box((bd0, FRONT + 0.4, z), (bd1, rear - 0.1, z + 0.17), "DeckWood", bevel=0.008)
    # headache rack at the front keeps the load off the cab
    hf, hr = FRONT + 0.05, FRONT + 0.20
    for s in (1, -1):
        p0, p1 = xr(s, 1.10, 1.25)
        b.box((p0, hf, EGG_DECK), (p1, hr, 2.70), "Metal", bevel=0.01)
    b.box((-1.25, hf, 2.55), (1.25, hr, 2.70), "Metal", bevel=0.01)
    b.box((-1.25, hf, 1.90), (1.25, hr, 2.00), "Metal")
    for i in range(7):
        x = -0.90 + i * 0.30
        b.box((x - 0.03, hf + 0.04, EGG_DECK), (x + 0.03, hr - 0.04, 2.55), "Steel")

    # giant moulded egg tray: base slab, rim, and pulp cones between the cups
    rows = 7
    y0 = FRONT + 0.40 + EGG_PITCH / 2
    ys = [y0 + i * EGG_PITCH for i in range(rows)]
    ty0, ty1 = ys[0] - EGG_PITCH / 2, ys[-1] + EGG_PITCH / 2
    b.box((-1.20, ty0, EGG_DECK), (1.20, ty1, TRAY_TOP), "Pulp", bevel=0.03)
    for s in (1, -1):
        b.box((*xr(s, 1.12, 1.20)[:1], ty0, TRAY_TOP), (*xr(s, 1.12, 1.20)[1:], ty1, TRAY_TOP + 0.16), "Pulp", bevel=0.02)
    for yy in (ty0, ty1 - 0.08):
        b.box((-1.20, yy, TRAY_TOP), (1.20, yy + 0.08, TRAY_TOP + 0.16), "Pulp", bevel=0.02)
    for i in range(rows + 1):
        for x in (-0.40, 0.40):
            y = ty0 + i * EGG_PITCH
            y = min(max(y, ty0 + 0.12), ty1 - 0.12)
            b.hull([(x + dx, y + dy, TRAY_TOP) for dx in (-0.16, 0.16) for dy in (-0.16, 0.16)]
                   + [(x, y, TRAY_TOP + 0.34)], "Pulp")
    axles = [rear - 1.55]
    markers = side_markers(1.32, 1.29, [FRONT + 0.3], rear - 0.3)
    trailer_common(b, root, rear, axles, deck_z=1.25, gear_y=FRONT + 2.2, markers=markers)
    b.to_object("Body", root)

    n = 0
    for y in ys:
        for x in EGG_COLS:
            n += 1
            egg(f"Egg_{n:02d}", x, y, "EggBrown" if n % 5 == 3 else "Egg", root)
    top = TRAY_TOP - EGG_SINK + EGG_H
    st = c.MeshBuilder()
    for y in (ys[1], ys[3], ys[5]):
        strap_over(st, y, top)
        for s in (1, -1):
            w0, w1 = xr(s, 1.18, 1.30)
            st.box((w0, y - 0.06, 1.05), (w1, y + 0.06, 1.18), "Steel")
    st.to_object("Straps", root)
    c.convex_collider("Collider", [((-1.30, FRONT, 1.00), (1.30, rear, TRAY_TOP))], root)
    c.convex_collider("Collider_Rack", [((-1.25, hf, EGG_DECK), (1.25, hr, 2.70))], root)
    return root


TRAILERS = [("Trailer_Box", build_box), ("Trailer_Tank", build_tank),
            ("Trailer_Log", build_log), ("Trailer_Lowboy", build_lowboy),
            ("Trailer_Pen", build_pen), ("Trailer_Eggs", build_eggs)]


REBUILT = ("Truck_Cab",)          # in the smooth style: joints and hit boxes are checked


def no_hitbox(p):
    """No hit box here on purpose: the deck the trailer nose swings over (rear fenders,
    stacks, fifth wheel), the sun visor, the hood mirror stalks and the cabin's fittings."""
    inside = abs(p.x) < 1.16 and -1.27 < p.y < 0.80 and FLOOR_Z < p.z < 3.5
    return inside or p.y > 0.86 or (p.y < -0.94 and p.z > 2.85) or (abs(p.x) > 1.05 and p.y < -2.6 and p.z > 1.22)


def hitch(trailer, cab):
    trailer.location = cab.location + c.Vector(FIFTH_WHEEL) - c.Vector(KINGPIN)


def copy_hierarchy(root, parent=None):
    """Linked copy of root and all its descendants (preview only)."""
    new = root.copy()
    c.bpy.context.scene.collection.objects.link(new)
    if parent:
        new.parent = parent
    for ch in root.children:
        copy_hierarchy(ch, new)
    return new


def build_models():
    """Export each asset from its own clean scene so names never clash."""
    tris = {}
    for name, build in [("Truck_Cab", build_cab)] + TRAILERS:
        if c.only() and name not in c.only():
            continue
        c.reset_scene()
        root = build()
        if name in REBUILT:
            c.check_joints(root)
            c.check_hitbox(root, 0.12, skip=("Wheel_", "Mirror"), clear=no_hitbox)
        exp = c.expected(root)
        tris[name] = c.visible_tris(root)
        path = c.export_fbx(root, name + ".fbx")
        c.check_fbx(path, exp)
    for name, n in tris.items():
        print(f"TRIS {name}={n}")
    return tris


def main():
    tris = build_models()
    if c.only():
        return
    worst = tris["Truck_Cab"] + max(n for k, n in tris.items() if k != "Truck_Cab")
    print(f"TRIS cab + biggest trailer={worst} budget={TRI_BUDGET}")
    assert worst <= TRI_BUDGET, f"truck over budget: {worst} > {TRI_BUDGET}"

    # Previews: close-up of the cab with the box trailer, then the lineup.
    c.reset_scene()
    cab = build_cab()
    trailers = [build() for _, build in TRAILERS]
    hitch(trailers[0], cab)
    for t in trailers[1:]:
        for ob in c.hierarchy(t):
            ob.hide_render = True
    c.bpy.context.view_layer.update()
    cam = c.preview_scene(moon=0.8, fill_at=(7.5, -11, 6.2), fill_target=(0, 0, 1.8))
    cam.data.lens = 32
    cam.location = (7.5, -11.0, 3.2)
    c.look_at(cam, (0, 0, 1.8))
    c.headlamps(cab)
    c.render("truck_front.png")

    # daytime close-ups of the cab so detail and chrome read
    c.studio_mode()
    cam.data.lens = 35
    cam.location = (5.5, -7.5, 2.6)
    c.look_at(cam, (0, -1.2, 1.6))
    c.render("cab_studio_front.png")
    for ob in c.hierarchy(trailers[0]):
        ob.hide_render = True
    cam.location = (-5.5, 7.0, 3.0)
    c.look_at(cam, (0, 1.0, 1.4))
    c.render("cab_studio_rear.png")
    # low side view: axles, springs and mounts under the cab
    cam.location = (7.5, 0.3, 0.55)
    c.look_at(cam, (0, 0.3, 1.1))
    cam.data.lens = 28
    c.render("cab_studio_side.png")
    cam.data.lens = 35

    rigs = []
    for i, t in enumerate(trailers):
        rig = cab if i == 0 else copy_hierarchy(cab)
        rigs.append(rig)
        rig.location = (-10.0 + 5.0 * i, 0, 0)
        hitch(t, rig)
        for ob in c.hierarchy(t):
            ob.hide_render = ob.name.startswith("Collider")
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 42
    cam.location = (32.5, -24.0, 26.0)
    c.look_at(cam, (2.5, 7.5, 1.0))
    c.render("truck_lineup.png")

    # egg trailer close-up: hitched to a cab, seen from behind and above
    eggs = trailers[-1]
    for t, rig in zip(trailers[:-1], rigs[:-1]):
        for ob in c.hierarchy(t) + c.hierarchy(rig):
            ob.hide_render = True
    cam.data.type = "PERSP"
    cam.data.lens = 30
    base = eggs.location
    cam.location = base + c.Vector((6.5, 13.5, 5.5))
    c.look_at(cam, base + c.Vector((0, 2.5, 1.8)))
    c.render("trailer_eggs.png")
    cam.location = base + c.Vector((-5.5, -4.5, 2.4))
    c.look_at(cam, base + c.Vector((0, 2.0, 1.9)))
    c.render("trailer_eggs_close.png")
    c.save_blend("truck.blend")


main()
