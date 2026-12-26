"""What the checks of the trucks, the trailers and the cargo share."""
import glob
import math
import os
import re
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TRUCKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Trucks")
MAX_TRIANGLES = 255  # Unity's limit for a convex mesh collider
MAX_LOOSE = 0.012  # metres. Panels and doors that come off or open have up to 10 mm of room
MAX_LOOSE_WHEEL = 0.03  # two tyres side by side do not touch, and the bolts of a wheel are this far from the rim
MAX_BACKS = 0.05  # percent of the view. Unity does not draw the back of a surface, so it is a hole you can see through


def tree(obj, matrix=None):
    obj.data.calc_loop_triangles()
    matrix = matrix or obj.matrix_world
    return BVHTree.FromPolygons([matrix @ v.co for v in obj.data.vertices], [t.vertices[:] for t in obj.data.loop_triangles])


def check_part(obj, fail):
    """Checks one part or hit box on its own."""
    if re.search(r"\.\d+$", obj.name):
        fail(f"{obj.name}: the old model was still in the file when this one was built")
    if (obj.scale - Vector((1, 1, 1))).length > 1e-6:
        fail(f"{obj.name}: scale is not 1")
    if obj.name.startswith("COL_"):
        return
    if not obj.data.uv_layers or not obj.data.materials or None in list(obj.data.materials):
        fail(f"{obj.name}: no UV map or material")
    if any(piece.closed and piece.volume < 0 for piece in pieces(obj)):
        fail(f"{obj.name}: a piece of it is inside out")
    check_doubled(obj, fail)


def check_doubled(obj, fail):
    """Two faces in the same place flicker in the game."""
    spots = [tuple(sorted(tuple(round(x, 5) for x in obj.data.vertices[i].co) for i in p.vertices)) for p in obj.data.polygons]
    doubled = len(spots) - len(set(spots))
    if doubled:
        fail(f"{obj.name}: {doubled} faces lie on top of another face")


class Piece:
    """A bit of a part whose faces hang together, such as one bolt."""

    def __init__(self, part, verts):
        number = {v: i for i, v in enumerate(verts)}
        faces = {f for v in verts for f in v.link_faces}
        self.part, self.points = part, [v.co.copy() for v in verts]
        self.low, self.high = (Vector([pick(p[i] for p in self.points) for i in range(3)]) for pick in (min, max))
        self.tree = BVHTree.FromPolygons(self.points, [[number[v] for v in f.verts] for f in faces])
        self.closed = all(len(e.link_faces) == 2 for f in faces for e in f.edges)
        self.volume = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in faces) / 3

    def touches(self, other):
        room = MAX_LOOSE_WHEEL if "_Wheel_" in self.part + other.part else MAX_LOOSE
        if any(a > b + room for a, b in (*zip(self.low, other.high), *zip(other.low, self.high))):
            return False
        near = lambda a, b: any(b.tree.find_nearest(p, room)[0] for p in a.points)
        return bool(self.tree.overlap(other.tree)) or near(self, other) or near(other, self)


def pieces(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    found, seen = [], set()
    for start in bm.verts:
        if start in seen:
            continue
        group = [start]
        seen.add(start)
        for v in group:  # grows while it runs
            new = [w for e in v.link_edges for w in [e.other_vert(v)] if w not in seen]
            group += new
            seen.update(new)
        found.append(Piece(obj.name, group))
    bm.free()
    return found


def check_loose(parts, fail):
    """Every piece must touch the model, directly or through other pieces."""
    loose = [piece for o in parts for piece in pieces(o)]
    held = [max(loose, key=lambda p: (p.high - p.low).length)]
    loose.remove(held[0])
    for piece in held:  # grows while it runs
        new = [other for other in loose if piece.touches(other)]
        held += new
        loose = [other for other in loose if other not in new]
    for piece in loose:
        middle = ", ".join(f"{x:.2f}" for x in (piece.low + piece.high) / 2)
        fail(f"{piece.part}: a piece of it hangs loose, at {middle}")


def backs_seen(parts):
    """Looks at the model from 24 sides. Returns the percent of the view that shows the back of a surface."""
    trees = [tree(o) for o in parts]
    corners = np.array([o.matrix_world @ Vector(c) for o in parts for c in o.bound_box])
    middle, size = Vector((corners.min(0) + corners.max(0)) / 2), np.linalg.norm(np.ptp(corners, axis=0)) / 2
    seen = backs = 0
    for i in range(24):
        z = 1 - 1.3 * (i + 0.5) / 24  # from the top to a little below the middle
        side, turn = math.sqrt(1 - z * z), i * math.pi * (3 - math.sqrt(5))
        out = Vector((side * math.cos(turn), side * math.sin(turn), z))
        right = out.orthogonal().normalized()
        up = out.cross(right)
        for x in np.linspace(-size, size, 90):
            for y in np.linspace(-size, size, 90):
                start = middle + out * 2 * size + right * x + up * y
                hits = [hit for t in trees if (hit := t.ray_cast(start, -out))[0]]
                if hits:
                    seen += 1
                    backs += min(hits, key=lambda hit: hit[3])[1].dot(out) < -0.02
    return 100 * backs / seen


def check_backs(parts, fail):
    percent = backs_seen(parts)
    if percent > MAX_BACKS:
        fail(f"{percent:.2f}% of the view shows the back of a surface, which is a hole in the game")


def hit_box_planes(boxes, fail):
    """Checks that each hit box is closed, convex and light. Returns the planes of their faces, for outside()."""
    planes = []
    for o in boxes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        faces = [(f.normal.copy(), f.normal.dot(f.verts[0].co)) for f in bm.faces if f.calc_area() > 1e-8]
        if len(bm.faces) > MAX_TRIANGLES:
            fail(f"{o.name}: {len(bm.faces)} triangles")
        if any(len(e.link_faces) != 2 for e in bm.edges):
            fail(f"{o.name}: has a hole")
        if max(n.dot(v.co) - d for n, d in faces for v in bm.verts) > 0.002:
            fail(f"{o.name}: not convex")
        planes.append(faces)
        bm.free()
    return planes


def outside(planes, point):
    """How far a point is outside the nearest hit box. Below 0 it is inside one."""
    return min(max(n.dot(point) - d for n, d in faces) for faces in planes)


def largest_gap(planes, points):
    """How far the point that is furthest outside all hit boxes sticks out. The same as outside() for each point, but fast."""
    points = np.array(points)
    gaps = [(points @ np.array([n for n, _ in faces]).T - np.array([d for _, d in faces])).max(axis=1) for faces in planes]
    return np.min(gaps, axis=0).max()


def add_semi(seats):
    """Puts a semi in the open file. Returns its objects by name."""
    with bpy.data.libraries.load(os.path.join(TRUCKS, f"Truck_Semi_{seats}Seat.blend")) as (source, into):
        into.objects = [n for n in source.objects if n.startswith(("SM_Semi", "Semi_"))]
    for o in into.objects:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    return {re.sub(r"\.\d+$", "", o.name): o for o in into.objects}


def check_scripts(names, fail):
    if set(names) - {t.name for t in bpy.data.texts}:
        fail("a build script is missing from the file")


def run(check, folder):
    """Runs check(fail) on the files after --, or on every file in the folder, and ends Blender."""
    files = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sorted(glob.glob(os.path.join(folder, "*.blend")))
    failed = False
    for path in map(os.path.abspath, files):
        bpy.ops.wm.open_mainfile(filepath=path)
        bpy.context.view_layer.update()
        errors = []
        check(errors.append)
        print("FAIL" if errors else "PASS", os.path.basename(path), *errors, sep="\n     " if errors else " ")
        failed = failed or bool(errors)
    sys.exit(1 if failed else 0)
