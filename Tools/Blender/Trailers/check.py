"""Checks the trailer files. Nothing is saved.

blender -b --factory-startup -P Tools/Blender/Trailers/check.py              every trailer
blender -b --factory-startup -P Tools/Blender/Trailers/check.py -- a.blend   only these files
"""
import glob
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
TRUCKS = os.path.join(HERE, "..", "Trucks")
MAX_TRIANGLES = 255  # Unity's limit for a convex mesh collider
MIN_TURN = 90  # degrees the trailer must turn on the hitch before it touches the semi


def tree(obj, matrix=None):
    obj.data.calc_loop_triangles()
    matrix = matrix or obj.matrix_world
    return BVHTree.FromPolygons([matrix @ v.co for v in obj.data.vertices], [t.vertices[:] for t in obj.data.loop_triangles])


def turn(degrees, axis):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def lowest(obj, matrix=None):
    return min(((matrix or obj.matrix_world) @ v.co).z for v in obj.data.vertices)


def check_parts(parts, boxes, fail):
    for o in [*parts.values(), *boxes]:
        if re.search(r"\.\d+$", o.name):
            fail(f"{o.name}: the old trailer was still in the file when this one was built")
        if (o.scale - Vector((1, 1, 1))).length > 1e-6:
            fail(f"{o.name}: scale is not 1")
    for o in parts.values():
        if not o.data.uv_layers or not o.data.materials or None in list(o.data.materials):
            fail(f"{o.name}: no UV map or material")
        bm = bmesh.new()
        bm.from_mesh(o.data)
        if bm.calc_volume(signed=True) <= 0:
            fail(f"{o.name}: inside out")
        bm.free()


def check_boxes(parts, boxes, fail):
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
        moving = o.name.replace("COL_", "SM_")
        if "Gate" in o.name and (not o.parent or o.parent.name != moving):
            fail(f"{o.name}: does not follow {moving}")

    def outside(point):
        return min(max(n.dot(point) - d for n, d in faces) for faces in planes)

    for name in {"Body", "Floor", "Nests"} & set(parts):
        gap = max(outside(parts[name].matrix_world @ v.co) for v in list(parts[name].data.vertices)[::3])
        if gap > 0.10:
            fail(f"{name}: {gap:.2f} m of it is outside the hit boxes")
    trees = [tree(o) for o in parts.values()]
    for o in boxes:
        far = max(min(t.find_nearest(o.matrix_world @ v.co)[3] for t in trees) for v in o.data.vertices)
        if far > 0.15 and "Wheel" not in o.name:
            fail(f"{o.name}: {far:.2f} m away from the trailer")
    for o in bpy.data.objects:
        if o.name.startswith("Mount_") and outside(o.matrix_world.translation + Vector((0, 0, 0.15))) < 0:
            fail(f"{o.name}: inside a hit box")


def check_wheels(parts, fail):
    for name, o in parts.items():
        if name.startswith("Wheel"):
            if abs(lowest(o)) > 0.012:
                fail(f"{name}: not on the ground")
            up = tree(o, Matrix.Translation((0, 0, 0.10)) @ o.matrix_world)
            if any(up.overlap(tree(parts[p])) for p in ("Body", "Floor") if p in parts):
                fail(f"{name}: hits the trailer when it moves up 10 cm")


def check_gates(parts, fail):
    """Opens each livestock gate on its own. Returns the meshes of the open gates."""
    still = {n: tree(o) for n, o in parts.items()}
    opened = {}
    for i in ("1", "2", "3"):
        gate, ramp = parts["Gate_" + i], parts["GateRamp_" + i]
        base = gate.matrix_world.copy()
        fold = base.inverted() @ ramp.matrix_world
        down, over = -90.0, -150.0
        for _ in range(30):  # the angle at which the end of the ramp meets the ground
            middle = (down + over) / 2
            if lowest(ramp, base @ turn(middle, "Y") @ fold @ turn(180, "Y")) > 0:
                down = middle
            else:
                over = middle
        steps = [(a, 0) for a in (-3, -10, -20, -40, -60, -80, -90)] + [(-90, u) for u in range(20, 181, 20)]
        steps += [(a, 180) for a in (-95, -100, -105, -110, down)]
        for angle, unfold in steps:
            at = base @ turn(angle, "Y")
            pair = tree(gate, at), tree(ramp, at @ fold @ turn(unfold, "Y"))
            for name, t in still.items():
                if name not in (f"Gate_{i}", f"GateRamp_{i}") and any(p.overlap(t) for p in pair):
                    fail(f"gate {i}: touches {name} at {angle:.0f} degrees")
        opened[i] = pair
        if -down - 90 > 30:
            fail(f"gate {i}: the ramp is {-down - 90:.0f} degrees steep")
    if any(a.overlap(b) for i in opened for j in opened if i < j for a in opened[i] for b in opened[j]):
        fail("two open gates touch each other")
    return [t for pair in opened.values() for t in pair]


def check_semi(parts, seats, open_gates, fail):
    with bpy.data.libraries.load(os.path.join(TRUCKS, f"Truck_Semi_{seats}Seat.blend")) as (source, into):
        into.objects = [n for n in source.objects if n.startswith(("SM_Semi", "Semi_"))]
    semi = {re.sub(r"\.\d+$", "", o.name): o for o in into.objects}
    for o in semi.values():
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    pin = bpy.data.objects["Trailer_Hitch"].matrix_world.translation.copy()
    move = Matrix.Translation(pin - semi["Semi_Hitch"].matrix_world.translation)
    solid = {n: tree(o, move @ o.matrix_world) for n, o in semi.items() if o.type == "MESH"}

    if solid["SM_Semi_FifthWheel"].overlap(tree(parts["Chassis"])):
        fail(f"{seats}-seat semi: its hitch plate cuts into the trailer")
    if any(g.overlap(s) for g in open_gates for s in solid.values()):
        fail(f"{seats}-seat semi: an open gate touches it")
    del solid["SM_Semi_FifthWheel"]  # it tilts with the trailer
    for pitch in (0, 4, -4):
        for yaw in range(0, MIN_TURN, 5):
            at = Matrix.Translation(pin) @ turn(yaw, "Z") @ turn(pitch, "X") @ Matrix.Translation(-pin)
            moved = {n: tree(o, at @ o.matrix_world) for n, o in parts.items() if not n.startswith("Wheel")}
            hits = [f"{n} on {s}" for n, t in moved.items() for s, u in solid.items() if t.overlap(u)]
            if hits:
                fail(f"{seats}-seat semi: turned {yaw} and tilted {pitch} degrees, touches {', '.join(hits)}")
                break
    for o in semi.values():
        bpy.data.objects.remove(o)


def check_load(parts, kind, fail):
    """Puts plain test eggs and logs in place. The nests are soft, so an egg may touch them."""
    loads = []
    if kind == "Egg":
        for i in range(1, 9):
            at = bpy.data.objects[f"Mount_Egg_{i}"].matrix_world.translation + Vector((0, 0, 0.525))
            loads.append((f"egg {i}", at, Matrix.Diagonal((0.525, 0.725, 0.525, 1)), ("Body", "Floor")))
    if kind == "Log":
        for i in range(12):
            at = Vector((-0.8 + 0.533 * (i % 4), 3.75, 1.862 + 0.512 * (i // 4)))
            loads.append((f"log {i + 1}", at, turn(90, "X"), tuple(parts)))
    for name, at, shape, against in loads:
        bm = bmesh.new()
        if kind == "Egg":
            bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
        else:
            bmesh.ops.create_cone(bm, segments=20, radius1=0.255, radius2=0.255, depth=7.6, cap_ends=True)
        bm.transform(Matrix.Translation(at) @ shape)
        load = BVHTree.FromBMesh(bm)
        bm.free()
        for p in against:
            if load.overlap(tree(parts[p])):
                fail(f"{name}: does not fit, touches {p}")


def check(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    errors = []
    fail = errors.append
    collection = next(c for c in bpy.data.collections if c.name.startswith("Trailer_"))
    kind = collection.name.removeprefix("Trailer_")
    parts = {o.name.removeprefix(f"SM_Trailer_{kind}_"): o for o in collection.objects if o.type == "MESH"}
    boxes = list(bpy.data.collections["Hitboxes"].objects)
    check_parts(parts, boxes, fail)
    check_boxes(parts, boxes, fail)
    check_wheels(parts, fail)
    open_gates = check_gates(parts, fail) if "Gate_1" in parts else []
    check_load(parts, kind, fail)
    for seats in (2, 4):
        check_semi(parts, seats, open_gates, fail)
    if {"build_trailer.py", "build_truck.py"} - {t.name for t in bpy.data.texts}:
        fail("a build script is missing from the file")
    print("PASS" if not errors else "FAIL", os.path.basename(path), *errors, sep="\n     " if errors else " ")
    return errors


files = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sorted(glob.glob(os.path.join(HERE, "*.blend")))
sys.exit(1 if sum([len(check(os.path.abspath(f))) for f in files]) else 0)
