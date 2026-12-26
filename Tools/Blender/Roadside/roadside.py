"""Makes the roadside props, one Blender file and one Unity file each, and checks them.

blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/Roadside/roadside.py                          every prop
blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/Roadside/roadside.py -- Prop_Sign_Deer        only these

The paint and the mesh tools come from the dump truck's file, so the props always match the trucks.
Metres. The front of every prop points along -Y and faces the driver. The ground is at 0, and posts go on below it.
A guardrail runs along +X, to the right as the driver sees it. The empty "End" is where the next piece starts.
"""
import math
import os
import sys
from collections import Counter

import bpy
from bpy_extras.io_utils import axis_conversion
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from model_checks import TRUCKS, check_loose, hit_box_planes, outside  # noqa: E402

FILES = os.path.abspath(f"{HERE}/../build/Roadside")
MODELS = os.path.abspath(f"{HERE}/../../../Assets/Models/Roadside")

RAIL = [(0, 0.42), (0, 0.46), (0.08, 0.50), (0.08, 0.56), (0.015, 0.60), (0.015, 0.66), (0.08, 0.70), (0.08, 0.76), (0, 0.80), (0, 0.84)]  # how far the rail stands out at each height
STEEL = 0.03  # how thick the rail is
RAIL_LENGTH, END_LENGTH = 4.0, 2.0
SIGN_HEIGHT, SIGN_SIDE = 2.35, 0.92  # the middle of a warning sign above the ground, and the length of its side
FACE = -0.13  # the front of a sign's yellow plate
POLE_TOP, SPAN, SAG = 8.4, 30.0, 0.7
WIRES = ((-1.05, -0.21, 7.98), (0, 0, 8.62), (1.05, -0.21, 7.98))  # where the wires sit on the insulators

near = True  # the near version has rounded edges, the far one has none


def load_tools():
    """Reads the truck's build script out of its Blender file, and adds the colours only the props use."""
    with bpy.data.libraries.load(os.path.join(TRUCKS, "Truck_Dump_2Seat.blend")) as (_, into):
        into.texts = ["build_truck.py"]
    text = into.texts[0]
    tools = text.as_module()
    bpy.data.texts.remove(text)
    tools.WOOD = tools.mat("M_Trailer_Wood", "7D5A41", 0.8)
    tools.RUST = tools.mat("M_Cargo_Rust", "7A4A32", 0.9)
    tools.POLE = tools.mat("M_Prop_PoleWood", "665348", 0.85)
    tools.YELLOW = tools.mat("M_Prop_SignYellow", "E8AE38", 0.5)
    tools.WHITE = tools.mat("M_Prop_PostWhite", "DEDACF", 0.6)
    tools.INSULATOR = tools.mat("M_Prop_Insulator", "6E9A8E", 0.25)
    # A little light of their own stands in for the way real reflectors send headlights back
    tools.SHINE_WHITE = tools.mat("M_Prop_ReflectorWhite", "F6F1E2", 0.2, emit=0.35)
    tools.SHINE_RED = tools.mat("M_Prop_ReflectorRed", "E2443A", 0.2, emit=0.35)
    tools.SHINE_AMBER = tools.mat("M_Prop_ReflectorAmber", "F2A03C", 0.2, emit=0.35)
    return tools


# ---------- small tools ----------
def soft(obj, width=0.012):
    return T.bevel(obj, width, 2) if near else obj


def block(x, y, z, material, corner=0.02, axis="z", width=0.010):
    """A box from (low, high) pairs, with cut corners round one axis."""
    a, b, along = {"x": (y, z, x), "y": (x, z, y), "z": (x, y, z)}[axis]
    return soft(T.prism(T.cham(*a, *b, corner), axis, *along, material), width)


def slab(poly, front, back, material, width=0.004):
    """A flat shape of (x, z) points that faces the driver."""
    return soft(T.prism(poly, "y", front, back, material), width)


def spin(profile, place, material, sides=20, axis="z"):
    return T.lathe(profile, axis, place, material, sides if near else 8)


def bolt(x, y, z, sides=6):
    return T.lathe([(0, 0), (0, 0.022), (-0.016, 0.022), (-0.022, 0.014), (-0.022, 0)], "y", (x, y, z), T.TRIM, sides)


def patch(x, z, front, size, material=None):
    """A flat spot of rust, like the ones on the tractor."""
    poly = [(x + size * u, z + size * v) for u, v in ((-1, -0.3), (-0.2, -0.9), (0.8, -0.6), (1, 0.3), (0.1, 0.8))]
    return T.prism(poly, "y", front - 0.004, front + 0.004, material or T.RUST)


def stroke(path, width):
    """The outline of a line of even width through (x, z) points."""
    left, right = [], []
    points = [Vector(p) for p in path]
    for i, p in enumerate(points):
        before = (p - points[i - 1]).normalized() if i else None
        after = (points[i + 1] - p).normalized() if i + 1 < len(points) else None
        ahead = ((before or after) + (after or before)).normalized()
        side = Vector((-ahead.y, ahead.x)) * width / 2 / max(0.5, ahead.dot(after or before))
        left.append(tuple(p + side))
        right.append(tuple(p - side))
    return left + right[::-1]


def circle(x, z, radius, sides=16):
    return [(x + radius * math.cos(2 * math.pi * i / sides), z + radius * math.sin(2 * math.pi * i / sides)) for i in range(sides)]


def turned(poly, degrees, x=0, z=0):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(x + a * c - b * s, z + a * s + b * c) for a, b in poly]


def mirrored(polys):
    return [[(-x, z) for x, z in reversed(p)] for p in polys]


def lean(parts, degrees, axis, about=(0, 0, 0)):
    matrix = Matrix.Translation(about) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-Vector(about))
    return [T.xform(p, matrix) for p in T.flat(parts)]


class Prop:
    """The parts to see, the groups of parts that each get a hit box, and the marker points."""

    def __init__(self):
        self.parts, self.solid, self.markers = [], [], {}

    def add(self, *parts, solid=True):
        parts = T.flat(parts)
        self.parts += parts
        if solid:
            self.solid.append([v.co.copy() for p in parts for v in p.data.vertices])


# ---------- guardrail ----------
def sweep(stations, lift=0.0, paint=None):
    """Bends the rail's shape along stations of (x, y, z, degrees). paint(stretch, strip) picks another material."""
    outline = [(d + lift, z) for d, z in RAIL] + [(d - STEEL, z) for d, z in reversed(RAIL)]
    count = len(outline)
    points = []
    for x, y, z, degrees in stations:
        a = math.radians(degrees)
        points += [(x - math.sin(a) * d, y - math.cos(a) * d, z + up) for d, up in outline]
    faces, colours = [tuple(range(count)), tuple(range(len(points) - 1, len(points) - count - 1, -1))], [None, None]
    for i in range(len(stations) - 1):
        for j in range(count):
            k = (j + 1) % count
            faces.append((i * count + j, i * count + k, (i + 1) * count + k, (i + 1) * count + j))
            colours.append(paint(i, j) if paint else None)
    rail = T.raw("rail", points, faces, T.RIM)
    for face, colour in zip(rail.data.polygons, colours):
        if colour:
            if colour.name not in rail.data.materials:
                rail.data.materials.append(colour)
            face.material_index = rail.data.materials.find(colour.name)
    return rail


def splice(x=0.0):
    """The plate that covers the joint with the piece before."""
    plate = sweep([(x - 0.17, 0, 0, 0), (x + 0.17, 0, 0, 0)], 0.012)
    plate.data.materials[0] = T.HUB
    bolts = [bolt(x + dx, -0.092, z) for dx in (-0.10, 0.10) for z in (0.53, 0.73)] if near else []
    return [soft(plate, 0.004)] + bolts


def rail_post(x):
    top = [(0.09, -0.55), (0.31, -0.55), (0.31, 0.90), (0.09, 0.98)]
    post = soft(T.prism(top, "x", x - 0.11, x + 0.11, T.WOOD), 0.02)
    spacer = block((x - 0.08, x + 0.08), (0.02, 0.10), (0.46, 0.80), T.TRIM, 0.015, "y")
    crack = T.prism([(x - 0.03, 0.05), (x - 0.015, 0.30), (x - 0.022, 0.05)], "y", 0.086, 0.10, T.DARK)
    return [post, spacer, crack] + ([bolt(x, -0.015, 0.63)] if near else [])


def rail_reflector(x):
    return [block((x - 0.06, x + 0.06), (-0.075, 0), (0.595, 0.665), T.TRIM, 0.01, "y", 0.004), slab(T.cham(x - 0.045, x + 0.045, 0.605, 0.655, 0.008), -0.083, -0.07, T.SHINE_AMBER)]


def guardrail_straight(prop):
    prop.add(sweep([(0, 0, 0, 0), (RAIL_LENGTH, 0, 0, 0)]), splice(), rail_reflector(RAIL_LENGTH / 2))
    for x in (1, 3):
        prop.add(rail_post(x))
    prop.markers["End"] = (RAIL_LENGTH, 0, 0)


def guardrail_end(prop, right):
    """The rail curls back on itself, with stripes, so that nothing drives onto a sharp end."""
    steps = 6
    radius = 0.24
    curl = [(0.35 - radius * math.sin(a), radius - radius * math.cos(a), 0, math.degrees(a)) for a in (math.radians(165) * i / steps for i in range(steps, -1, -1))]
    stripes = [T.WHITE, T.HAZ] * (steps // 2) + [None]  # the last stretch is the straight one
    rail = sweep(curl + [(END_LENGTH, 0, 0, 0)], paint=lambda i, j: stripes[i])
    parts, post = [rail], rail_post(1.0)
    if right:
        flip = Matrix.Translation((END_LENGTH, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0))
        parts, post = ([T.xform(p, flip) for p in group] for group in (parts, post))
        parts += splice()
    else:
        prop.markers["End"] = (END_LENGTH, 0, 0)
    prop.add(parts)
    prop.add(post)


def guardrail_bent(prop):
    """Something heavy went into it. Both ends are still in place, so it fits between two straight ones."""
    middle, reach = 2.7, 1.1

    def push(x):
        return max(0, 1 - abs(x - middle) / reach) ** 1.4

    xs = [0, 1.6, 1.9, 2.2, 2.45, 2.6, 2.8, 2.95, 3.2, 3.5, 3.8, RAIL_LENGTH]
    slope = [math.degrees(math.atan2(push(x + 0.05) - push(x - 0.05), 0.1) * 0.5) if 0 < x < RAIL_LENGTH else 0 for x in xs]
    stations = [(x, 0.5 * push(x), -0.16 * push(x), -s) for x, s in zip(xs, slope)]
    scrape = {2: range(3, 6), 6: range(4, 8)}  # the truck left some paint behind on the two ridges
    rail = sweep(stations, paint=lambda i, j: T.PAINT if i in scrape.get(j, ()) else None)
    prop.add([rail] + splice())
    # one hit box for each side of the dent, because a single one would fill it
    prop.solid[-1:] = [[p for p in prop.solid[-1] if p.x <= 2.2 + 1e-4], [Vector(v.co) for v in rail.data.vertices if 2.1 < v.co.x < 2.99], [Vector(v.co) for v in rail.data.vertices if v.co.x > 2.9]]
    prop.add(rail_post(1))
    knocked = rail_post(3)
    if near:  # the bolt went with the rail, and not with the post
        i = next(i for i, x in enumerate(xs) if x > 3)
        f = (3 - xs[i - 1]) / (xs[i] - xs[i - 1])
        x, y, z, degrees = Vector(stations[i - 1]).lerp(Vector(stations[i]), f)
        prop.add([T.xform(knocked.pop(), Matrix.Translation((x, y, z)) @ Matrix.Rotation(-math.radians(degrees), 4, "Z") @ Matrix.Translation((-3, 0, 0)))], solid=False)
    knocked = lean(knocked, -25, "X", (0, 0.2, 0))
    prop.add([T.xform(p, Matrix.Translation((0, 0.13, 0))) for p in knocked])
    prop.markers["End"] = (RAIL_LENGTH, 0, 0)


# ---------- signs ----------
def bend():
    path = [(-0.10, -0.27), (-0.10, -0.06), (-0.085, 0.0), (-0.05, 0.05), (0.085, 0.185)]
    return [stroke(path, 0.085), turned([(-0.105, 0), (0.105, 0), (0, 0.135)], -45, 0.075, 0.175)]


def lorry():
    """A small truck from the side, 0.3 m long, with its wheels at 0."""
    return [T.cham(-0.17, 0.04, 0.045, 0.19, 0.012), [(0.055, 0.045), (0.17, 0.045), (0.17, 0.10), (0.135, 0.115), (0.115, 0.165), (0.055, 0.165)], circle(-0.115, 0.03, 0.034), circle(-0.03, 0.03, 0.034), circle(0.12, 0.03, 0.034)]


def hill():
    slope = math.degrees(math.atan2(-0.20, 0.54))
    return [[(-0.27, -0.21), (0.27, -0.21), (-0.27, -0.01)]] + [turned(p, slope, 0.01, -0.098) for p in lorry()]


def slippery():
    tracks = [[(x + 0.035 * math.sin(i * math.pi / 3), -0.27 + 0.027 * i) for i in range(10)] for x in (-0.085, 0.085)]
    body = [T.cham(-0.14, 0.14, 0.06, 0.20, 0.02), T.cham(-0.095, 0.095, 0.215, 0.30, 0.025), T.cham(-0.13, -0.07, 0.005, 0.05, 0.01), T.cham(0.07, 0.13, 0.005, 0.05, 0.01)]
    return [stroke(t, 0.04) for t in tracks] + [turned(p, 10, 0.01, 0) for p in body]


def deer():
    """It looks straight at the driver."""
    head = T.mirpoly([(0.045, -0.27), (0.065, -0.21), (0.07, -0.12), (0.105, -0.03), (0.09, 0.045), (0.04, 0.07)])
    ear = [(0.10, 0.0), (0.235, 0.035), (0.21, 0.085), (0.095, 0.05)]
    antler = [stroke([(0.05, 0.055), (0.09, 0.13), (0.165, 0.17), (0.18, 0.27)], 0.034), stroke([(0.088, 0.12), (0.075, 0.20), (0.09, 0.26)], 0.03), stroke([(0.15, 0.165), (0.235, 0.17)], 0.03)]
    return [head, ear, *antler, *mirrored([ear, *antler])]


def danger():
    return [T.cham(-0.05, 0.05, -0.27, -0.17, 0.02), [(-0.035, -0.12), (0.035, -0.12), (0.062, 0.26), (0.042, 0.29), (-0.042, 0.29), (-0.062, 0.26)]]


def sign_post(height):
    post = block((-0.055, 0.055), (-0.055, 0.055), (-0.55, height), T.TRIM, 0.018)
    foot = block((-0.10, 0.10), (-0.10, 0.10), (-0.10, 0.07), T.TRIM, 0.03)
    return [post, foot]


def warning(prop, symbols):
    """A yellow diamond of layers: frame, plate, black line, plate, symbol."""
    diamond = [((SIGN_SIDE, FACE + 0.02, FACE + 0.07), T.TRIM), ((SIGN_SIDE - 0.05, FACE, FACE + 0.04), T.YELLOW), ((SIGN_SIDE - 0.12, FACE - 0.005, FACE + 0.02), T.DARK), ((SIGN_SIDE - 0.17, FACE - 0.010, FACE + 0.02), T.YELLOW)]
    plates = [slab(turned(T.cham(-s / 2, s / 2, -s / 2, s / 2, 0.09 * s), 45, 0, SIGN_HEIGHT), front, back, m) for (s, front, back), m in diamond]
    marks = [slab([(x, z + SIGN_HEIGHT) for x, z in p], FACE - 0.022, FACE, T.DARK, 0.003) for p in symbols]
    for x, z in (v for p in symbols for v in p):
        assert abs(x) + abs(z) < (SIGN_SIDE - 0.17) / math.sqrt(2) - 0.03, f"the symbol comes over the edge at {x:.2f}, {z:.2f}"
    rust = [patch(0.35, SIGN_HEIGHT - 0.255, FACE, 0.035), patch(-0.24, SIGN_HEIGHT + 0.375, FACE, 0.026)]
    prop.add(plates, marks, rust)
    clamps = [block((-0.24, 0.24), (FACE + 0.06, -0.05), (z - 0.035, z + 0.035), T.HUB, 0.012, "y") for z in (SIGN_HEIGHT - 0.2, SIGN_HEIGHT + 0.2)]
    prop.add(sign_post(SIGN_HEIGHT + 0.36), clamps)


def sign_deer(prop):
    warning(prop, deer())
    for x in (-0.052, 0.052):
        prop.add(slab(circle(x, SIGN_HEIGHT - 0.01, 0.02, 12), FACE - 0.030, FACE - 0.01, T.SHINE_WHITE, 0.002), solid=False)


def chevron(prop, left):
    z = 1.35
    arrow = [stroke([(-0.13, 0.30), (0.15, 0), (-0.13, -0.30)], 0.21)]
    arrow = mirrored(arrow) if left else arrow
    board = [slab(T.cham(-0.36, 0.36, z - 0.46, z + 0.46, 0.05), FACE + 0.02, FACE + 0.07, T.TRIM), slab(T.cham(-0.335, 0.335, z - 0.435, z + 0.435, 0.04), FACE, FACE + 0.04, T.DARK)]
    board += [slab([(x, z + up) for x, up in p], FACE - 0.012, FACE + 0.01, T.YELLOW) for p in arrow]
    prop.add(board)
    prop.add(sign_post(z + 0.36), [block((-0.24, 0.24), (FACE + 0.06, -0.05), (z + d - 0.035, z + d + 0.035), T.HUB, 0.012, "y") for d in (-0.25, 0.25)])


# ---------- reflector posts ----------
def reflector_post(prop, leaning):
    """Red to the driver on whose side of the road it stands, white to the ones coming the other way. It breaks off, so it has no hit box."""
    body = soft(T.prism([(-0.065, -0.4), (0.065, -0.4), (0.065, 1.04), (-0.065, 1.12)], "x", -0.09, 0.09, T.WHITE), 0.016)
    band = soft(T.prism([(-0.10, 0.66), (0.10, 0.74), (0.10, 1.0), (-0.10, 0.92)], "y", -0.075, 0.075, T.DARK), 0.006)
    shine = [slab(T.cham(-0.04, 0.04, 0.745, 0.915, 0.012), *sorted((s * 0.086, s * 0.07)), m) for s, m in ((-1, T.SHINE_RED), (1, T.SHINE_WHITE))]
    parts = [body, band, *shine]
    if leaning:
        parts = lean(lean(parts, -24, "X"), 11, "Y")
        parts.append(spin([(-0.05, 0), (-0.05, 0.24), (0.02, 0.17), (0.045, 0.09), (0.045, 0)], (0, 0.03, 0), T.SEAT, 9))  # the earth it pushed up
    prop.add(parts, solid=False)


# ---------- utility poles ----------
def insulator(x, y, z):
    """z is where the wire sits."""
    pin = spin([(-0.22, 0), (-0.22, 0.022), (-0.08, 0.022), (-0.08, 0)], (x, y, z), T.TRIM, 10)
    bell = [(-0.13, 0), (-0.13, 0.075), (-0.085, 0.06), (-0.075, 0.075), (-0.04, 0.055), (-0.02, 0.035), (0.0, 0.035), (0.02, 0.05), (0.04, 0.035), (0.04, 0)]
    return [pin, spin(bell, (x, y, z), T.INSULATOR, 16)]


def shaft():
    ring = [(-1.2, 0), (-1.2, 0.20), (0, 0.20), (POLE_TOP - 0.04, 0.135), (POLE_TOP, 0.10), (POLE_TOP, 0)]

    def radius(z):
        return 0.20 - 0.065 * z / POLE_TOP

    parts = [T.lathe(ring, "z", (0, 0, 0), T.POLE, 10 if near else 6)]
    # stripes for the headlights, and two steel bands. The far pole has fewer sides, so they stand out a little more there
    out = 0.008 if near else 0.02
    for low, high, colour in ((1.0, 1.18, T.YELLOW), (1.18, 1.36, T.DARK), (1.36, 1.54, T.YELLOW), (7.35, 7.43, T.TRIM), (5.95, 6.03, T.TRIM)):
        parts.append(T.lathe([(low, 0), (low, radius(low) + out), (high, radius(high) + out), (high, 0)], "z", (0, 0, 0), colour, 10 if near else 6))
    if near:
        parts += [T.tube([(s * radius(z) * 0.8, 0, z), (s * (radius(z) + 0.17), 0, z)], 0.016, T.TRIM, 8) for i in range(9) for z, s in [(2.8 + 0.42 * i, 1 if i % 2 else -1)]]
    parts.append(slab(T.cham(-0.10, 0.10, 1.85, 2.10, 0.03), -radius(2) - 0.03, -radius(2) + 0.03, T.PAINT))
    parts.append(slab(T.cham(-0.075, 0.075, 1.94, 2.01, 0.01), -radius(2) - 0.036, -radius(2), T.WHITE, 0.002))
    return parts


def cross_arm():
    arm = block((-1.25, 1.25), (-0.29, -0.13), (7.60, 7.78), T.WOOD, 0.03, "x", 0.015)
    braces = [T.tube([(s * 0.75, -0.21, 7.62), (s * 0.06, -0.17, 7.0)], 0.024, T.TRIM, 8 if near else 4) for s in (-1, 1)]
    return [arm] + braces + [p for x, y, z in (WIRES[0], WIRES[2]) for p in insulator(x, y, z)]


def utility_pole(prop):
    prop.add(shaft(), insulator(*WIRES[1]))
    prop.add(cross_arm())
    prop.markers.update({f"Wire_{i}": place for i, place in enumerate(WIRES, 1)})


def utility_pole_transformer(prop):
    utility_pole(prop)
    x, y, low = 0, -0.52, 5.55
    can = [(0, 0), (0, 0.24), (0.04, 0.28), (0.82, 0.28), (0.82, 0.31), (0.88, 0.31), (0.94, 0.24), (0.94, 0)]
    parts = [spin(can, (x, y, low), T.TANK, 24)]
    parts += [block((-0.07, 0.07), (-0.30, -0.12), (low + z, low + z + 0.12), T.TRIM, 0.02) for z in (0.12, 0.62)]
    parts += [block((x + 0.27 * math.sin(a) - 0.018, x + 0.27 * math.sin(a) + 0.018), (y - 0.27 * math.cos(a) - 0.05, y - 0.27 * math.cos(a)), (low + 0.14, low + 0.70), T.HUB, 0.006) for a in (-1.05, -0.7, 0.7, 1.05)]
    parts.append(slab([(-0.13, low + 0.30), (0.13, low + 0.30), (0, low + 0.54)], y - 0.31, y - 0.25, T.YELLOW))
    bolt_mark = [(0.015, 0.50), (-0.035, 0.40), (-0.005, 0.40), (-0.02, 0.325), (0.035, 0.42), (0.005, 0.42)]
    parts.append(slab([(a, low + b) for a, b in bolt_mark], y - 0.318, y - 0.29, T.DARK, 0.001))
    for s in (-1, 1):
        top = (s * 0.13, y, low + 1.12)
        parts += insulator(*top)
        parts.append(T.tube([top, (s * 0.35, y - 0.03, low + 1.45), (s * 0.80, -0.36, low + 1.85), (s * 0.98, -0.25, low + 2.25), (s * 1.05, -0.21, WIRES[2][2])], 0.014, T.DARK, 6 if near else 3))
    prop.add(parts)


def utility_pole_leaning(prop):
    """It gave up years ago: the arm hangs, and one wire is down."""
    tilt = 8
    pole = [shaft(), insulator(*WIRES[1])]
    arm = lean(cross_arm(), 24, "Y", (0, -0.2, 7.69))
    prop.add(lean(pole, tilt, "Y"))
    prop.add(lean(arm, tilt, "Y"))
    # Blender turns the low end of the arm to +X
    at = Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Translation((0, -0.2, 7.69)) @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Translation((0, 0.2, -7.69)) @ Vector(WIRES[2])
    ground = [(at.x + 0.20, -0.6, 3.2), (at.x + 0.18, -0.9, 0.7), (at.x + 0.25, -1.2, 0.08), (at.x + 0.6, -1.9, 0.02), (at.x + 0.45, -2.8, 0.02)]
    line = curve([tuple(at), (at.x + 0.12, -0.35, 5.8), *ground], 5 if near else 2)
    prop.add(T.tube(line, 0.02, T.DARK, 6 if near else 3), solid=False)


def curve(points, steps):
    """A smooth line through the points."""
    p = [Vector(q) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    line = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in (i / steps for i in range(steps)):
            line.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return [*line, p[-2]]


def utility_wires(prop):
    """Three wires from one pole to the next, 30 m ahead on flat ground."""
    steps = 16 if near else 8
    for x, y, z in WIRES:
        path = [(x, y - SPAN * i / steps, z - 4 * SAG * (i / steps) * (1 - i / steps)) for i in range(steps + 1)]
        prop.add(T.tube(path, 0.02, T.DARK, 6 if near else 3), solid=False)
    prop.markers["End"] = (0, -SPAN, 0)


PROPS = {
    "Prop_Guardrail_Straight": guardrail_straight,
    "Prop_Guardrail_EndLeft": lambda p: guardrail_end(p, False),
    "Prop_Guardrail_EndRight": lambda p: guardrail_end(p, True),
    "Prop_Guardrail_Bent": guardrail_bent,
    "Prop_Sign_BendLeft": lambda p: warning(p, mirrored(bend())),
    "Prop_Sign_BendRight": lambda p: warning(p, bend()),
    "Prop_Sign_Hill": lambda p: warning(p, hill()),
    "Prop_Sign_Slippery": lambda p: warning(p, slippery()),
    "Prop_Sign_Deer": sign_deer,
    "Prop_Sign_Danger": lambda p: warning(p, danger()),
    "Prop_Sign_ChevronLeft": lambda p: chevron(p, True),
    "Prop_Sign_ChevronRight": lambda p: chevron(p, False),
    "Prop_ReflectorPost": lambda p: reflector_post(p, False),
    "Prop_ReflectorPost_Leaning": lambda p: reflector_post(p, True),
    "Prop_UtilityPole": utility_pole,
    "Prop_UtilityPole_Transformer": utility_pole_transformer,
    "Prop_UtilityPole_Leaning": utility_pole_leaning,
    "Prop_UtilityWires": utility_wires,
}
NO_HIT_BOX = {"Prop_ReflectorPost", "Prop_ReflectorPost_Leaning", "Prop_UtilityWires"}


# ---------- put it together ----------
def unwrap(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def make(name):
    """Both distance versions, the hit boxes and the markers. Returns the finished meshes and the hit boxes."""
    global near
    T.COL.name = name
    versions = []
    for near in (False, True):  # the near one last, because its shapes make the hit boxes
        prop = Prop()
        PROPS[name](prop)
        obj = T.finish(T.join(f"SM_{name}_LOD{0 if near else 1}", prop.parts))
        unwrap(obj)
        obj.hide_viewport = obj.hide_render = not near
        versions.insert(0, obj)
    boxes = []
    for i, points in enumerate(prop.solid, 1):
        shape = T.tight_hull(points, 0.015, 48)
        mesh = bpy.data.meshes.new(f"COL_{name}_{i:02d}")
        shape.to_mesh(mesh)
        shape.free()
        box = bpy.data.objects.new(mesh.name, mesh)
        T.COL.objects.link(box)
        box.display_type = "WIRE"
        boxes.append(box)
    for marker, place in prop.markers.items():
        empty = bpy.data.objects.new(marker, None)
        empty.empty_display_size = 0.2
        empty.location = place
        T.COL.objects.link(empty)
    bpy.context.view_layer.update()
    return versions, boxes


def check_mesh(obj, fail):
    edges = Counter(key for p in obj.data.polygons for key in p.edge_keys)
    if any(n != 2 for n in edges.values()):
        fail(f"{obj.name} has a hole")
    if not obj.data.uv_layers:
        fail(f"{obj.name} has no UV map")


def check_boxes(name, boxes, points, fail):
    if bool(boxes) == (name in NO_HIT_BOX):
        fail(f"{len(boxes)} hit boxes")
    if not boxes:
        return
    planes = hit_box_planes(boxes, fail)
    if "Leaning" in name:  # its fallen wire is only to look at
        return
    gap = max(outside(planes, p) for p in points)
    if gap > 0.05:
        fail(f"{gap:.2f} m of it is outside the hit boxes")


def check_joints(name, points, fail):
    """Every end of a guardrail that meets another piece must have the exact shape of the rail."""
    shape = {(round(-d, 4), round(z, 4)) for d, z in RAIL}
    for x in {"EndLeft": (END_LENGTH,), "EndRight": (0,)}.get(name.split("_")[-1], (0, RAIL_LENGTH)):
        if not shape <= {(round(p.y, 4), round(p.z, 4)) for p in points if abs(p.x - x) < 1e-4}:
            fail(f"the rail does not meet the next one at {x} m")


def check(name, versions, boxes):
    errors = []
    triangles = [sum(len(p.vertices) - 2 for p in o.data.polygons) for o in versions]
    points = [v.co for v in versions[0].data.vertices]
    if triangles[1] > 0.6 * triangles[0]:
        errors.append(f"the far version is too heavy: {triangles}")
    for obj in versions:
        check_mesh(obj, errors.append)
    check_boxes(name, boxes, points, errors.append)
    if name != "Prop_UtilityWires":  # three wires that touch nothing
        check_loose(versions[:1], errors.append)
    if "Guardrail" in name:
        check_joints(name, points, errors.append)
    if errors:
        sys.exit(f"{name}: " + "; ".join(errors))
    print("Q made", name, *triangles, f"{len(boxes)} hit boxes")


def export(name):
    """Turns the points themselves, so that every part arrives in Unity with no rotation and a scale of 1."""
    turn = axis_conversion(to_forward="-Z", to_up="Y").to_4x4()
    for o in bpy.context.view_layer.objects:
        o.hide_viewport = False  # hidden parts are not exported
        o.select_set(True)
        o.matrix_basis = o.matrix_basis @ turn.inverted()
        if o.type == "MESH":
            o.data.transform(turn)
    bpy.ops.export_scene.fbx(filepath=f"{MODELS}/{name}.fbx", use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="OFF", bake_anim=False, path_mode="STRIP")


def main():
    global T
    names = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else list(PROPS)
    if set(names) - set(PROPS):
        sys.exit(f"No such prop: {', '.join(sorted(set(names) - set(PROPS)))}")
    os.makedirs(FILES, exist_ok=True)
    os.makedirs(MODELS, exist_ok=True)
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        T = load_tools()
        check(name, *make(name))
        bpy.ops.wm.save_as_mainfile(filepath=f"{FILES}/{name}.blend", compress=True)
        export(name)


main()
