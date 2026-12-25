"""Checks the cargo files. Nothing is saved.

blender -b --factory-startup -P Tools/Blender/Cargo/check.py              every load
blender -b --factory-startup -P Tools/Blender/Cargo/check.py -- a.blend   only these files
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
TRAILERS = os.path.join(HERE, "..", "Trailers")
TRUCKS = os.path.join(HERE, "..", "Trucks")
MAX_TRIANGLES = 255  # Unity's limit for a convex mesh collider
HALF_WIDTH = 1.25  # half the width of a trailer
MIN_TURN = 90  # degrees the trailer must turn on the hitch before the load touches the semi
EXPECTED = {
    "Duck": {"Cargo_Duck"},
    "Egg": {"Cargo_EggWhite", "Cargo_EggBrown", "Cargo_EggWhiteCracked", "Cargo_EggBrownCracked"},
    "Milk": {"Cargo_MilkCarton", "Cargo_MilkBottle"},
    "Log": {"Cargo_Log" + k for k in ("Pine", "Birch", "Oak", "Dead", "Mossy", "Peeled")},
    "Crate": {"Cargo_Crate"},
    "Tractor": {"Cargo_Tractor"},
    "Livestock": {"Cargo_Cow", "Cargo_Bull"},
    "Gnome": {"Cargo_Gnome"},
    "Jack": {"Cargo_JackClosed", "Cargo_JackOpen"},
}
TRAILER = {"Egg": "Egg", "Log": "Log", "Crate": "Box", "Livestock": "Livestock"}  # the others go on the lowboy
STACKED = {"Log", "Crate"}  # these files hold a full load in their Stack collection
MOVING = {  # parts the game moves by themselves
    "Cargo_Tractor": {"Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"},
    "Cargo_Cow": {"Head", "Tail", "Leg_FL", "Leg_FR", "Leg_BL", "Leg_BR"},
    "Cargo_Bull": {"Head", "Tail", "Leg_FL", "Leg_FR", "Leg_BL", "Leg_BR"},
    "Cargo_Gnome": {"Head", "Arm_L", "Arm_R"},
    "Cargo_JackClosed": {"Lid", "Crank"},
    "Cargo_JackOpen": {"Lid", "Crank", "Spring", "Head"},
}


def points(obj, matrix=None):
    return [(matrix or obj.matrix_world) @ v.co for v in obj.data.vertices]


def tree(obj, matrix=None):
    obj.data.calc_loop_triangles()
    return BVHTree.FromPolygons(points(obj, matrix), [t.vertices[:] for t in obj.data.loop_triangles])


def check_part(o, fail):
    if re.search(r"\.\d+$", o.name):
        fail(f"{o.name}: the old load was still in the file when this one was built")
    if (o.scale - Vector((1, 1, 1))).length > 1e-6:
        fail(f"{o.name}: scale is not 1")
    if not o.data.uv_layers or not o.data.materials or None in list(o.data.materials):
        fail(f"{o.name}: no UV map or material")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    if any(len(e.link_faces) != 2 for e in bm.edges):
        fail(f"{o.name}: its surface has a hole")
    if bm.calc_volume(signed=True) <= 0:
        fail(f"{o.name}: inside out")
    bm.free()


def check_boxes(name, parts, boxes, fail):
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
    if not boxes:
        return fail(f"{name}: no hit boxes")

    def outside(point):
        return min(max(n.dot(point) - d for n, d in faces) for faces in planes)

    # the puddle of egg white round a yolk is thin and stops nothing
    gap = max(outside(p) for o in parts if not o.name.endswith("_Yolk") for p in points(o))
    if gap > 0.10:
        fail(f"{name}: {gap:.2f} m of it is outside the hit boxes")
    trees = [tree(o) for o in parts]
    for o in boxes:
        far = max(min(t.find_nearest(p)[3] for t in trees) for p in points(o))
        if far > 0.05:
            fail(f"{o.name}: {far:.2f} m away from the load")


def check_dents(duck, fail):
    key = duck.data.shape_keys and duck.data.shape_keys.key_blocks.get("Dented")
    if not key:
        return fail("the duck has no Dented shape")
    if key.value:
        fail("the duck is saved with its dents on")
    moved = [(a.co - b.co).length for a, b in zip(key.data, duck.data.vertices)]
    if not 0.10 < max(moved) < 0.45:
        fail(f"the deepest dent is {max(moved):.2f} m")
    eyes = {i for i, m in enumerate(duck.data.materials) if m.name == "M_Cargo_Black"}
    face = {v for p in duck.data.polygons if p.material_index in eyes for v in p.vertices}
    if max(moved[v] for v in face) > 0.02:
        fail("a dent moves the eyes")


def origin(root, kind):
    """Loads stand next to each other in their file. The milk bottle stays where it is, behind the carton."""
    return Vector() if kind == "Milk" else root.matrix_world.translation


def check_fit(kind, only, fail):
    """Puts the load on its trailer. It must rest on the deck and touch nothing else. only: the loads that go on together."""
    trailer = TRAILER.get(kind, "Lowboy")
    with bpy.data.libraries.load(os.path.join(TRAILERS, f"Trailer_{trailer}.blend")) as (source, into):
        into.objects = [n for n in source.objects if n.startswith(("SM_", "Mount_", "Trailer_"))]
    for o in into.objects:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    # eggs and animals are in soft straw, so they may touch it
    straw = {"Egg": "Nests", "Livestock": "Floor"}.get(kind, "-")
    solid = {re.sub(r"\.\d+$", "", o.name): tree(o) for o in into.objects if o.type == "MESH" and straw not in o.name}
    hitch = next(o for o in into.objects if o.name.startswith("Trailer_Hitch")).matrix_world.translation
    placed = []
    if kind in STACKED:
        placed = place_stack(kind, into.objects, fail)
    loads = [] if kind in STACKED else sorted(only)
    for i, mount in enumerate(o for o in into.objects if o.name.startswith("Mount_")):
        for name in loads[i % 2 : i % 2 + 1] if kind in ("Egg", "Livestock") else loads:  # the two kinds in turn
            root = bpy.data.objects[name]
            for o in root.children:
                if o.name.startswith("SM_"):
                    placed.append((f"{name} on {mount.name}", o, Matrix.Translation(mount.matrix_world.translation + Vector((0, 0, 0.01)) - origin(root, kind)) @ o.matrix_world))
    trees = []
    for name, o, at in placed:
        t = tree(o, at)
        for other, s in solid.items():
            if t.overlap(s):
                fail(f"{name}: does not fit, touches {other}")
        for other, s in trees:
            if other != name and t.overlap(s):
                fail(f"{name}: touches {other}")
        trees.append((name, t))
        ps = points(o, at)
        if max(abs(p.x) for p in ps) > HALF_WIDTH:
            fail(f"{name}: wider than the trailer")
    if trailer == "Lowboy":
        for name in {name for name, *_ in placed}:
            low = min((p for n, o, at in placed if n == name for p in points(o, at)), key=lambda p: p.z)
            if solid["SM_Trailer_Lowboy_Floor"].find_nearest(low)[3] > 0.03:
                fail(f"{name}: does not stand on the deck")
    if kind == "Egg" and len(placed) != 8:
        fail(f"{len(placed)} eggs on the trailer, not 8")
    if kind == "Crate" and len(placed) != 16:
        fail(f"{len(placed)} crates in the trailer, not 16")
    if kind in STACKED:
        check_support(placed, solid, trees, fail)
    if kind == "Log":
        check_logs(placed, fail)
    for seats in (2, 4):
        check_turn(placed, hitch, seats, fail)


def place_stack(kind, trailer, fail):
    """The full load in the Stack collection, put on the trailer's Load mount."""
    mount = next(o for o in trailer if o.name.startswith("Mount_Load")).matrix_world.translation
    stack = bpy.data.objects["Stack"]
    logs = {o.data: o for n in EXPECTED[kind] for o in bpy.data.objects[n].children if o.name.startswith("SM_")}
    missing = set(logs) - {o.data for o in stack.children}
    if missing:
        fail(f"not in the stack: {', '.join(sorted(m.name for m in missing))}")
    lift = Matrix.Translation(mount + Vector((0, 0, 0.01))) @ stack.matrix_world.inverted()
    return [(o.name, logs[o.data], lift @ o.matrix_world) for o in sorted(stack.children, key=lambda o: o.name)]


def check_support(placed, solid, trees, fail):
    for name, o, at in placed:
        lower = tree(o, Matrix.Translation((0, 0, -0.03)) @ at)  # 0.01 of it is the gap place_logs adds
        if not any(lower.overlap(t) for t in solid.values()) and not any(lower.overlap(t) for n, t in trees if n != name):
            fail(f"{name}: hangs in the air")


def check_logs(placed, fail):
    """Every log reaches the first and last bunk, and the straps are close to the top of the load."""
    bunks = [b.matrix_world.translation.y for b in bpy.data.objects if b.name.startswith("SM_Trailer_Log_Strap_")]
    for name, o, at in placed:
        ys = [p.y for p in points(o, at)]
        if min(ys) > min(bunks) - 0.1 or max(ys) < max(bunks) + 0.1:
            fail(f"{name}: does not reach the first and last bunk")
    strap = bpy.data.objects["SM_Trailer_Log_Strap_1"]
    gap = min(p.z for p in points(strap) if abs(p.x) < 1.235) - max(p.z for _, o, at in placed for p in points(o, at))
    if gap > 0.10:
        fail(f"the straps are {gap:.2f} m above the load")


def check_turn(placed, hitch, seats, fail):
    """Turns the loaded trailer on the hitch of a semi. The load's hit boxes must stay clear of the semi."""
    with bpy.data.libraries.load(os.path.join(TRUCKS, f"Truck_Semi_{seats}Seat.blend")) as (source, into):
        into.objects = [n for n in source.objects if n.startswith(("SM_Semi", "Semi_"))]
    for o in into.objects:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    at_hitch = next(o for o in into.objects if o.name.startswith("Semi_Hitch")).matrix_world.translation
    move = Matrix.Translation(hitch - at_hitch)
    semi = [(o.name, tree(o, move @ o.matrix_world)) for o in into.objects if o.type == "MESH"]
    boxes = []
    for name, part, at in {(p[0], p[1].parent): p for p in placed}.values():
        offset = at @ part.matrix_world.inverted()
        boxes += [(name, b, offset @ b.matrix_world) for b in part.parent.children_recursive if b.name.startswith("COL_")]
    for pitch in (0, 4, -4):
        for yaw in range(1 - MIN_TURN, MIN_TURN, 5):
            turn = Matrix.Translation(hitch) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Translation(-hitch)
            hits = {f"{name} on {s}" for name, b, at in boxes for box in [tree(b, turn @ at)] for s, t in semi if box.overlap(t)}
            if hits:
                return fail(f"{seats}-seat semi: turned {yaw} and tilted {pitch} degrees, {', '.join(sorted(hits))}")
    for o in into.objects:
        bpy.data.objects.remove(o)


def check(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    errors = []
    fail = errors.append
    collection = next(c for c in bpy.data.collections if c.name.startswith("Cargo_"))
    kind = collection.name.removeprefix("Cargo_")
    roots = {o.name: o for o in collection.objects if o.type == "EMPTY"}
    if set(roots) != EXPECTED[kind]:
        fail(f"loads in the file: {', '.join(sorted(roots))}")
    for name, root in roots.items():
        meshes = [o for o in root.children_recursive if o.type == "MESH"]
        parts = [o for o in meshes if o.name.startswith("SM_")]
        for o in parts:
            check_part(o, fail)
        check_boxes(name, parts, [o for o in meshes if o.name.startswith("COL_")], fail)
        missing = MOVING.get(name, set()) - {o.name.removeprefix(f"SM_{name}_") for o in parts}
        if missing:
            fail(f"{name}: not a separate part: {', '.join(sorted(missing))}")
        shapes = {o: tree(o) for o in parts} if name in MOVING else {}
        for o, t in shapes.items():  # a part must touch the rest of its load, or it was put in the wrong place
            rest = [s for other, s in shapes.items() if other != o]
            if not any(t.overlap(s) or min(s.find_nearest(p)[3] for p in points(o)) < 0.02 for s in rest):
                fail(f"{o.name}: hangs loose from the rest")
        if abs(min(p.z for o in parts for p in points(o))) > 0.002:
            fail(f"{name}: does not stand on the ground")
    if kind == "Duck":
        check_dents(bpy.data.objects["SM_Cargo_Duck"], fail)
    whole = {n for n in EXPECTED[kind] if "Cracked" not in n}
    for only in [{n} for n in sorted(whole)] if kind == "Jack" else [whole]:  # the closed and the open box take turns
        check_fit(kind, only, fail)
    if {"build_cargo.py", "build_truck.py"} - {t.name for t in bpy.data.texts}:
        fail("a build script is missing from the file")
    print("PASS" if not errors else "FAIL", os.path.basename(path), *errors, sep="\n     " if errors else " ")
    return errors


files = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sorted(glob.glob(os.path.join(HERE, "*.blend")))
sys.exit(1 if sum([len(check(os.path.abspath(f))) for f in files]) else 0)
