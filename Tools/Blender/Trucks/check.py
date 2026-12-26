"""Checks the truck files. Nothing is saved.

blender -b --factory-startup -P Tools/Blender/Trucks/check.py              every truck
blender -b --factory-startup -P Tools/Blender/Trucks/check.py -- a.blend   only these files
"""
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from model_checks import check_backs, check_loose, check_part, check_scripts, hit_box_planes, largest_gap, run, tree  # noqa: E402

RADIUS = 0.51  # of every wheel
MAX_STEER = 35  # degrees, as in Truck.cs
WHEELS = {f"Wheel_{w}" for w in ("FL", "FR", "R1L", "R1R", "R2L", "R2R")}
OWN_PARTS = {"Body", "Glass", "Chassis", "Interior", "SteeringWheel", "Needle_Speed", "Needle_Engine", "Needle_Fuel",
             "Seat_FL", "Seat_FR", "Mirror_L", "Mirror_R"} | WHEELS
# How far a part may stick out of the hit boxes, in metres. The mud flaps hang under the chassis, and the hitch plate must not catch a trailer
MAX_GAP = {"Chassis": 0.40, "FifthWheel": 0.32, "Bed": 0.22, "FrontTrim": 0.18, "Lights_Marker": 0.18, "Wheel": 0.18}


def points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def check_names(kind, parts, root, fail):
    """The game finds the parts it moves by their names."""
    seats = int(re.search(r"(\d)Seat", bpy.data.filepath)[1])
    needed = OWN_PARTS | ({"Seat_RL", "Seat_RR"} if seats == 4 else set()) | ({"FifthWheel", "Mirror_In"} if kind == "Semi" else {"Bed", "Tailgate"})
    if needed - set(parts):
        fail(f"not a separate part: {', '.join(sorted(needed - set(parts)))}")
    if sum(n.startswith("Seat_") for n in parts) != seats:
        fail(f"it does not have {seats} seats")
    if (kind == "Semi") != ("Semi_Hitch" in bpy.data.objects):
        fail("only a semi has a hitch point, and every semi needs one")
    if root.matrix_world != Matrix():
        fail(f"{root.name}: not at the middle of the file, or turned")
    if kind == "Truck" and "Tailgate" in parts and parts["Tailgate"].parent != parts.get("Bed"):
        fail("the tailgate does not move with the bed")


def check_wheels(parts, fail):
    for name in WHEELS & set(parts):
        o = parts[name]
        low, middle = min(p.z for p in points(o)), o.matrix_world.translation
        if abs(low) > 0.005:
            fail(f"{name}: not on the ground, {low:.3f} m")
        if abs(middle.z - RADIUS) > 0.005:
            fail(f"{name}: does not turn around its middle")
        if (middle.x > 0) != name.endswith("L"):
            fail(f"{name}: on the wrong side")
        if name[6] == "F" and abs(middle.y) > 0.005 or name[6] == "R" and middle.y < 2:
            fail(f"{name}: at the wrong end. The front of a truck points along -Y")
    solid = [tree(o) for n, o in parts.items() if n in ("Body", "FrontTrim")]
    for name in ("Wheel_FL", "Wheel_FR"):
        for angle in range(-MAX_STEER, MAX_STEER + 1, 7) if name in parts else ():
            turned = tree(parts[name], parts[name].matrix_world @ Matrix.Rotation(math.radians(angle), 4, "Z"))
            if any(turned.overlap(t) for t in solid):
                fail(f"{name}: hits the truck when it steers {angle} degrees")
                break


def check_boxes(kind, parts, boxes, fail):
    if not boxes:
        return fail("no hit boxes")
    planes = hit_box_planes(boxes, fail)
    trees = [tree(o) for o in parts.values()]
    for o in boxes:
        name = o.name.removeprefix(f"COL_{kind}_")
        far = max(min(t.find_nearest(p)[3] for t in trees) for p in points(o))
        if far > 0.05:
            fail(f"{o.name}: {far:.2f} m away from the truck")
        moves_with = "Tailgate" if name == "Tailgate" else "Bed" if name.startswith("Bed") else None
        if moves_with and o.parent != parts.get(moves_with):
            fail(f"{o.name}: does not follow the {moves_with.lower()}")
        if min(p.z for p in points(o)) < 0.10:
            fail(f"{o.name}: so low that it drags on the road")
    for name, o in parts.items():
        if name in ("Wheel_FL", "Wheel_FR"):  # wheel colliders carry them
            continue
        gap = largest_gap(planes, points(o))
        if gap > MAX_GAP.get(name.split("_R")[0] if name in WHEELS else name, 0.10):
            fail(f"{name}: {gap:.2f} m of it is outside the hit boxes")


def check(fail):
    root = bpy.data.objects.get("Semi_Root") or bpy.data.objects.get("Truck_Root")
    if not root:
        return fail("no Truck_Root or Semi_Root")
    kind = root.name.removesuffix("_Root")
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    parts = {o.name.removeprefix(f"SM_{kind}_"): o for o in meshes if o.name.startswith("SM_")}
    boxes = list(bpy.data.collections["Hitboxes"].objects)
    strays = [o.name for o in bpy.data.objects if o.name.startswith(("SM_", "COL_")) and o not in meshes]
    if strays:
        fail(f"not part of the truck: {', '.join(sorted(strays))}")
    for o in meshes:
        check_part(o, fail)
    check_names(kind, parts, root, fail)
    check_loose(parts.values(), fail)
    check_backs(parts.values(), fail)
    check_wheels(parts, fail)
    check_boxes(kind, parts, boxes, fail)
    check_scripts({"build_truck.py"}, fail)


run(check, HERE)
