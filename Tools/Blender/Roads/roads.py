"""Makes the road tiles: the colour pictures, one Blender file and one FBX per tile, and checks that they fit together.

blender -b --factory-startup -P Tools/Blender/Roads/roads.py

A tile starts at its origin and runs forward. The empty "End" is where the next tile starts.
Every tile also fits when it is turned around, so a bend to the right is also a bend to the left.
"""
import math
import os
import zlib

import bpy
import numpy as np
from bpy_extras.io_utils import axis_conversion

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.abspath(f"{HERE}/../build/Roads")
MODELS = os.path.abspath(f"{HERE}/../../../Assets/Models/Roads")

LENGTH, GRADE, HALF = 20.0, 0.1, 6.0  # metres, rise per metre, half the width with the buried edges
WHEELS = 0.95                         # the wheels of every truck and trailer run this far from the middle
# How the surface is formed: rut depth, ridges beside the ruts, bumps
FORMS = {"Asphalt": (0.012, 0, 0.006), "Gravel": (0.07, 0.015, 0.018), "Dirt": (0.09, 0.03, 0.025), "Mud": (0.11, 0.06, 0.035)}
FEWER_STONES = {"Asphalt": 0.5, "Gravel": 0, "Dirt": 0.4, "Mud": 0.6}
BLENDS = (("Asphalt", "Gravel"), ("Asphalt", "Dirt"), ("Gravel", "Dirt"), ("Gravel", "Mud"), ("Dirt", "Mud"))
# name: (surface at the start, surface at the end, radius and degrees of the bend, grade at the start, grade at the end)
TILES = {f"Road_{a}To{b}": (a, b, None, 0, 0) for a, b in BLENDS}
for surface in FORMS:
    TILES[f"Road_{surface}_Straight"] = (surface, surface, None, 0, 0)
    TILES[f"Road_{surface}_Bend15"] = (surface, surface, (80, 15), 0, 0)
    TILES[f"Road_{surface}_Bend30"] = (surface, surface, (40, 30), 0, 0)
    if surface != "Mud":
        TILES[f"Road_{surface}_HillStart"] = (surface, surface, None, 0, GRADE)
        TILES[f"Road_{surface}_Hill"] = (surface, surface, None, GRADE, GRADE)
        TILES[f"Road_{surface}_HillTop"] = (surface, surface, None, GRADE, 0)
SIDE = [0.25, 0.5, 0.72, 0.95, 1.18, 1.4, 1.65, 2, 2.6, 3.2, 3.7, 4.1, 4.5, 4.9, 5.4, HALF]
ACROSS = np.array([-x for x in reversed(SIDE)] + [0] + SIDE)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- colour pictures ----------
# Each picture repeats along the road, and looks the same turned around, so no joint between two tiles shows.
WIDE, LONG = 1024, 2048
RIGHT, ALONG = np.meshgrid((np.arange(WIDE) + 0.5) / WIDE * 2 * HALF - HALF, (np.arange(LONG) + 0.5) / LONG * LENGTH)


def turned(a):
    return a[::-1, ::-1]


def noise(rng, size):
    """Soft spots of about this many metres, from 0 to 1."""
    rows, cols = round(LENGTH / size), round(2 * HALF / size)
    grid = rng.random((rows, cols))
    y, x = ALONG / LENGTH * rows - 0.5, (RIGHT + HALF) / (2 * HALF) * cols - 0.5
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    ty, tx = smooth(0, 1, y - y0), smooth(0, 1, x - x0)
    at = lambda i, j: grid[(y0 + i) % rows, (x0 + j) % cols]
    n = (at(0, 0) * (1 - tx) + at(0, 1) * tx) * (1 - ty) + (at(1, 0) * (1 - tx) + at(1, 1) * tx) * ty
    return np.clip(0.5 + (n + turned(n) - 1) * 0.75, 0, 1)


def pebbles(rng, size, density):
    """Round stones in a grid of this many metres. Returns how much each pixel is stone, and a shade per stone."""
    rows, cols = round(LENGTH / size), round(2 * HALF / size)
    ys, xs, shade, keep = (rng.random((rows, cols)) for _ in range(4))
    half = np.arange(rows * cols).reshape(rows, cols) < rows * cols // 2
    ys, xs = (np.where(half, a, 1 - turned(a)) for a in (ys, xs))
    shade, keep = (np.where(half, a, turned(a)) for a in (shade, keep))
    y, x = ALONG / LENGTH * rows, (RIGHT + HALF) / (2 * HALF) * cols
    row, col = np.floor(y).astype(int), np.floor(x).astype(int)
    nearest, tone = np.full_like(y, 9), np.zeros_like(y)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            r, c = (row + i) % rows, (col + j) % cols
            away = np.hypot(row + i + ys[r, c] - y, col + j + xs[r, c] - x)
            middle = (c + xs[r, c]) / cols * 2 * HALF - HALF
            there = keep[r, c] < density(np.abs(middle))
            away = np.where(there, away, 9)
            tone = np.where(away < nearest, shade[r, c], tone)
            nearest = np.minimum(nearest, away)
    return 1 - smooth(0.3, 0.46, nearest), tone


def mix(a, b, t):
    return a + (np.asarray(b) - a) * np.asarray(t)[..., None]


def rut(side):
    return np.exp(-(((np.abs(side) - WHEELS) / 0.34) ** 2))


def paint():
    """Red, green and blue as the screen shows them, and in alpha how much the ground shines."""
    rng = np.random.default_rng(7)
    big, middle, small, fine = (noise(rng, s) for s in (2.5, 0.7, 0.2, 0.06))
    grain = 0.35 * big + 0.3 * middle + 0.2 * small + 0.15 * fine
    side = np.abs(RIGHT)
    worn = rut(RIGHT)
    edge = side + (big - 0.5) * 0.9 + (middle - 0.5) * 0.7 + (small - 0.5) * 0.35
    canvas = np.ones((LONG, WIDE, 1))

    # the same greens as the grass of the Terrain in LoopTest
    grass = mix(canvas * (0.23, 0.29, 0.13), (0.36, 0.40, 0.20), smooth(0.2, 0.8, grain))
    earth = mix(canvas * (0.27, 0.22, 0.16), (0.36, 0.30, 0.22), grain)

    gravel = mix(canvas * (0.37, 0.335, 0.29), (0.52, 0.475, 0.415), smooth(0.25, 0.75, grain))
    gravel = mix(gravel, (0.36, 0.315, 0.265), worn * (0.45 + 0.4 * middle))
    loose = lambda s: 0.55 - 0.5 * rut(s) + 0.3 * smooth(2, 4, s)
    for size, strength in ((0.07, 0.6), (0.15, 0.9)):
        stone, tone = pebbles(rng, size, (lambda s, share=1 if size < 0.1 else 0.4: loose(s) * share))
        gravel = mix(gravel, gravel * 0.72, np.clip(stone * 3, 0, 1) * strength * (stone < 0.6))  # a dark line around each stone
        gravel = gravel + (mix(canvas * (0.40, 0.375, 0.35), (0.63, 0.60, 0.555), tone) - gravel) * (smooth(0.35, 0.8, stone) * strength)[..., None]

    mud = mix(canvas * (0.165, 0.115, 0.075), (0.275, 0.20, 0.135), smooth(0.25, 0.75, grain))
    tread = smooth(0.2, 0.8, 0.5 + 0.5 * np.cos(2 * np.pi * (ALONG / LENGTH * 80))) * smooth(0.5, 0.8, worn)
    mud = mix(mud, (0.13, 0.09, 0.06), worn * 0.45 + tread * 0.35)
    puddle = smooth(0.56, 0.66, big * 0.65 + middle * 0.35 + worn * 0.2 - smooth(1.4, 3.5, side) * 0.25)
    mud = mix(mud, (0.085, 0.068, 0.055), puddle * 0.85)
    stone, tone = pebbles(rng, 0.15, lambda s: 0.04 + 0.1 * smooth(1.5, 3.5, s))
    mud = mix(mud, (0.30, 0.245, 0.195), smooth(0.35, 0.8, stone) * (1 - puddle) * (0.3 + 0.5 * tone))

    # packed earth, with grass between the two tracks
    dirt = mix(canvas * (0.35, 0.265, 0.18), (0.50, 0.395, 0.28), smooth(0.25, 0.75, grain))
    dirt = mix(dirt, (0.42, 0.33, 0.235), worn * 0.6)
    dirt = mix(dirt, (0.29, 0.215, 0.15), smooth(0.62, 0.75, middle) * 0.35)
    stone, tone = pebbles(rng, 0.13, lambda s: 0.08 - 0.06 * rut(s))
    dirt = mix(dirt, mix(canvas * (0.40, 0.35, 0.29), (0.56, 0.51, 0.44), tone), smooth(0.35, 0.8, stone) * 0.6)
    strip = 1 - smooth(0.2, 0.36, side + (middle - 0.5) * 0.5 + (small - 0.5) * 0.35)
    dirt = dirt + (grass - dirt) * (strip * smooth(0.3, 0.45, big))[..., None]

    # carpet: smooth asphalt with worn white lines, thin cracks and a broken edge on a strip of gravel
    asphalt = mix(canvas * (0.175, 0.175, 0.185), (0.255, 0.255, 0.26), 0.5 * grain + 0.5 * fine)
    asphalt = mix(asphalt, (0.155, 0.155, 0.165), worn * 0.4)
    stone, tone = pebbles(rng, 0.05, lambda s: 0.3 + 0 * s)
    asphalt = mix(asphalt, (0.36, 0.36, 0.36), stone * tone * 0.3)
    crack = (1 - smooth(0.008, 0.02, np.abs(middle * 0.7 + small * 0.3 - 0.5))) * smooth(0.5, 0.62, big)
    asphalt = mix(asphalt, (0.09, 0.09, 0.095), crack * 0.85)
    dash = smooth(-0.32, -0.28, np.cos(2 * np.pi * (ALONG / LENGTH * 4))) * (1 - smooth(0.055, 0.07, side))
    line = 1 - smooth(0.05, 0.065, np.abs(side - 3.4))
    asphalt = mix(asphalt, (0.74, 0.73, 0.69), np.maximum(dash, line) * (0.35 + 0.6 * smooth(0.25, 0.6, small * 0.5 + fine * 0.5)) * (1 - crack))
    broken = smooth(3.62, 3.68, side + (middle - 0.5) * 0.25 + (small - 0.5) * 0.3)
    asphalt = asphalt + (gravel - asphalt) * broken[..., None]

    pictures = {}
    for name, ground, shine in (("Asphalt", asphalt, 0.3 - 0.24 * broken), ("Gravel", gravel, 0.06 + 0.06 * worn), ("Dirt", dirt, 0.06 + 0.04 * worn), ("Mud", mud, 0.16 + 0.48 * puddle)):
        ground = mix(ground, earth, smooth(3.75, 4.2, edge) * 0.85)
        ground = ground + (grass - ground) * smooth(4.35, 4.75, edge)[..., None]
        shine = shine * (1 - smooth(3.8, 4.4, edge))
        pictures[name] = np.dstack([ground, shine])
    # The second surface comes in patches, and first in the ruts
    line = ALONG / LENGTH + (big - 0.5) * 0.45 + (middle - 0.5) * 0.3 + worn * 0.12
    ends = smooth(0, 0.15, ALONG / LENGTH), smooth(0.85, 1, ALONG / LENGTH)
    second = np.maximum(smooth(0.42, 0.62, line) * ends[0], ends[1])[..., None]
    for a, b in BLENDS:
        pictures[f"{a}To{b}"] = pictures[a] * (1 - second) + pictures[b] * second

    # The outer 20 cm are under the ground. They hold the plain greys of the loose stones
    bands = np.array([0.40, 0.46, 0.52, 0.43])[(ALONG / LENGTH * 8).astype(int) % 4]
    bands = np.where(ALONG < LENGTH / 2, bands, turned(bands))
    for p in pictures.values():
        p[side > HALF - 0.2] = np.dstack([bands, bands * 0.965, bands * 0.95, bands * 0 + 0.1])[side > HALF - 0.2]
    return pictures


def save_picture(name, pixels):
    image = bpy.data.images.new(f"T_Road_{name}", WIDE, LONG, alpha=True)
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(pixels, 0, 1).astype("f4").ravel())
    image.filepath_raw, image.file_format = f"{MODELS}/T_Road_{name}.png", "PNG"
    image.save()


def make_material(name):
    image = bpy.data.images.load(f"{MODELS}/T_Road_{name}.png")
    image.name = f"T_Road_{name}"
    image.alpha_mode = "CHANNEL_PACKED"
    image.pack()
    material = bpy.data.materials.new(f"M_Road_{name}")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    picture, rough = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeMath")
    picture.image = image
    rough.operation = "SUBTRACT"
    rough.inputs[0].default_value = 1
    links.new(picture.outputs["Color"], surface.inputs["Base Color"])
    links.new(picture.outputs["Alpha"], rough.inputs[1])
    links.new(rough.outputs[0], surface.inputs["Roughness"])
    return material


# ---------- shapes ----------
class Tile:
    def __init__(self, name):
        self.name = name
        self.start, self.end, self.bend, self.grade, self.end_grade = TILES[name]
        self.length = math.radians(self.bend[1]) * self.bend[0] if self.bend else LENGTH
        self.rng = np.random.default_rng(zlib.crc32(name.encode()))
        self.waves = self.rng.random((4, 3)) * 2 * np.pi

    def form(self, along):
        """Rut depth, ridges and bumps at a place along the tile."""
        t = smooth(0, self.length, along)
        return [a + (b - a) * t for a, b in zip(FORMS[self.start], FORMS[self.end])]

    def height(self, along, right):
        """The road surface. Both ends of every tile have the same shape, the same on the left and the right."""
        depth, ridge, bump = self.form(along)
        side = np.abs(right)
        calm = smooth(0, 2.5, along) * smooth(0, 2.5, self.length - along)
        a, b, *_ = self.waves
        edge = side + calm * np.where(right > 0, 1, -1) * 0.22 * (np.sin(along * 0.9 + a[0]) + np.sin(along * 2.1 + a[1]) * 0.6)
        z = 0.15 - 0.01 * side - depth * rut(right) + ridge * np.exp(-(((side - 1.62) / 0.28) ** 2)) + ridge * np.exp(-((side / 0.3) ** 2))
        z = z + calm * bump * (np.sin(along * 1.3 + right * 0.8 + b[0]) + np.sin(along * 2.3 - right * 1.4 + b[1]) + np.sin(right * 2.2 + along * 0.5 + b[2])) / 2 * (0.4 + 0.6 * smooth(1.6, 2.6, side))
        z = z - 0.55 * smooth(4.0, HALF + 0.4, edge)
        change = (self.end_grade - self.grade) / self.length
        return z + self.grade * along + change * along**2 / 2

    def place(self, along, right, up):
        """Along the road, to the right and up, turned into Blender's axes: the front of every model points along -Y."""
        along, right, up = np.broadcast_arrays(along, right, up)
        if self.bend:
            radius, turn = self.bend[0], along / self.bend[0]
            x, y = radius - (radius - right) * np.cos(turn), (radius - right) * np.sin(turn)
        else:
            x, y = right, along
        return np.stack([-x, -y, up], -1)

    def surface(self, steps):
        along, right = np.meshgrid(np.linspace(0, self.length, steps + 1), ACROSS, indexing="ij")
        points = self.place(along, right, self.height(along, right)).reshape(-1, 3)
        # The normals come from the exact shape, so that the light does not break at a joint
        e = 0.01
        ahead = self.place(along + e, right, self.height(np.minimum(along + e, self.length), right) + np.where(along + e > self.length, e * self.end_grade, 0)) - self.place(along - e, right, self.height(np.maximum(along - e, 0), right) - np.where(along - e < 0, e * self.grade, 0))
        across = self.place(along, right + e, self.height(along, right + e)) - self.place(along, right - e, self.height(along, right - e))
        normals = np.cross(ahead, across).reshape(-1, 3)
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        normals *= np.sign(normals[:, 2:])
        uvs = np.stack([(right + HALF) / (2 * HALF), along / self.length], -1).reshape(-1, 2)
        n = len(ACROSS)
        faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(steps) for j in range(n - 1)]
        a, b, c = points[list(faces[0][:3])]
        if np.cross(b - a, c - a)[2] < 0:
            faces = [f[::-1] for f in faces]
        return points, faces, normals, uvs

    def stone(self, size):
        """The points and faces of one loose stone."""
        import bmesh
        ball = bmesh.new()
        bmesh.ops.create_icosphere(ball, subdivisions=2 if size > 0.09 else 1, radius=1)
        points = np.array([v.co for v in ball.verts])
        faces = [tuple(v.index for v in f.verts) for f in ball.faces]
        ball.free()
        # flat sides, like the rocks of the nature set
        for cut in self.rng.normal(size=(5, 3)):
            cut /= np.linalg.norm(cut)
            points -= np.outer(np.maximum(points @ cut - self.rng.uniform(0.6, 0.85), 0), cut)
        points *= size * self.rng.uniform((0.8, 0.8, 0.5), (1.3, 1.1, 0.8))
        turn = self.rng.uniform(0, 2 * np.pi)
        points[:, :2] = points[:, :2] @ np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
        return points, faces

    def stones(self):
        """Loose stones, most of them along the edges. They are only to look at: wheels go through them."""
        parts, at = ([], [], [], []), 0
        for _ in range(70):
            along = self.rng.uniform(0.4, self.length - 0.4)
            kind = self.start if along < self.length / 2 else self.end
            at_edge = self.rng.random() < 0.8
            size = self.rng.uniform(0.05, 0.17) ** 1.15 if at_edge else self.rng.uniform(0.025, 0.05)
            right = self.rng.choice((-1, 1)) * (self.rng.normal(4.25, 0.35) if at_edge else self.rng.uniform(1.8, 3.6))
            if self.rng.random() < FEWER_STONES[kind] or kind == "Asphalt" and not at_edge:
                continue
            points, faces = self.stone(size)
            points += self.place(along, right, self.height(np.array(along), np.array(right)) + size * 0.2)
            shade = (self.rng.integers(8) + 0.5) / 8
            for part, new in zip(parts, (points, [tuple(k + at for k in f) for f in faces], [None] * len(points), [(0.1 / (2 * HALF), shade)] * len(points))):
                part.extend(new)
            at += len(points)
        return parts

    def build(self, material):
        near = self.surface(round(self.length / 0.5))
        stones = self.stones()
        count = len(near[0])
        both = (list(near[0]) + stones[0], near[1] + [tuple(i + count for i in f) for f in stones[1]], list(near[2]) + stones[2], list(near[3]) + stones[3])
        add_mesh(f"SM_{self.name}_LOD0", both, material)
        add_mesh(f"SM_{self.name}_LOD1", self.surface(5), material)
        add_mesh(f"COL_{self.name}", self.surface(round(self.length)), None).hide_render = True
        end = bpy.data.objects.new("End", None)
        bpy.context.scene.collection.objects.link(end)
        end.location = self.place(self.length, 0, (self.grade + self.end_grade) / 2 * self.length)
        end.rotation_euler.z = -math.radians(self.bend[1] if self.bend else 0)


def add_mesh(name, parts, material):
    points, faces, normals, uvs = parts
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in points], [], faces)
    if material:
        mesh.materials.append(material)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array(uvs)[[l.vertex_index for l in mesh.loops]].astype("f4").ravel())
        smooth_faces = [normals[f[0]] is not None for f in faces]
        mesh.polygons.foreach_set("use_smooth", smooth_faces)
        flat = [p.normal[:] for p in mesh.polygons for _ in p.vertices]
        mesh.normals_split_custom_set([tuple(normals[l.vertex_index]) if normals[l.vertex_index] is not None else flat[i] for i, l in enumerate(mesh.loops)])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export(name):
    """Turns the points themselves, so that every part arrives in Unity with no rotation and a scale of 1."""
    turn = axis_conversion(to_forward="-Z", to_up="Y").to_4x4()
    for o in bpy.data.objects:
        o.select_set(True)
        o.matrix_basis = o.matrix_basis @ turn.inverted()
        if o.type == "MESH":
            o.data.transform(turn)
    bpy.ops.export_scene.fbx(filepath=f"{MODELS}/{name}.fbx", use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="OFF", bake_anim=False, path_mode="STRIP")


# ---------- checks ----------
def check(tiles):
    """Fails if two tiles do not meet exactly, or if a picture shows its joint."""
    ends = {}
    for tile in tiles:
        for at, kind, grade in ((0, tile.start, tile.grade), (tile.length, tile.end, tile.end_grade)):
            rise = 0 if at == 0 else (tile.grade + tile.end_grade) / 2 * tile.length
            ends.setdefault(kind, []).append((tile.name, tile.height(np.full(len(ACROSS), float(at)), ACROSS) - rise))
    for kind, shapes in ends.items():
        for name, shape in shapes:
            assert np.allclose(shape, shapes[0][1], atol=1e-6), f"{name} does not meet {shapes[0][0]}"
            assert np.allclose(shape, shape[::-1], atol=1e-6), f"{name} does not fit when turned around"
    for tile in tiles:
        along, right = np.meshgrid(np.linspace(0, tile.length, 200), np.linspace(-4, 4, 161))
        slope = tile.grade * along + (tile.end_grade - tile.grade) / tile.length * along**2 / 2
        assert (tile.height(along, right) - slope).min() > 0, f"{tile.name} has a hole that the ground shows through"
    print("Q every joint fits")


def check_pictures(pictures):
    for name in FORMS:
        p = pictures[name]
        assert np.allclose(p, turned(p), atol=1e-6), f"{name} is not the same turned around"
        assert np.abs(p[0] - p[-1]).mean() < 2 * np.abs(np.diff(p, axis=0)).mean(), f"{name} shows a joint"
    for a, b in BLENDS:
        blend = pictures[f"{a}To{b}"]
        assert np.abs(blend[0] - pictures[a][0]).mean() < 1e-3 and np.abs(blend[-1] - pictures[b][-1]).mean() < 1e-3, f"{a}To{b} does not meet both"


def main():
    os.makedirs(FILES, exist_ok=True)
    os.makedirs(MODELS, exist_ok=True)
    pictures = paint()
    check_pictures(pictures)
    check([Tile(n) for n in TILES])
    for name, pixels in pictures.items():
        save_picture(name, pixels)
    for name in TILES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tile = Tile(name)
        tile.build(make_material(tile.start if tile.start == tile.end else f"{tile.start}To{tile.end}"))
        bpy.ops.wm.save_as_mainfile(filepath=f"{FILES}/{name}.blend", compress=True)
        export(name)
        print("Q made", name, *(f"{o.name[-4:]} {len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons)}" for o in bpy.data.objects if o.type == "MESH"))


main()
