"""What the checks of the trailers and the cargo share."""
import glob
import os
import re
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

TRUCKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Trucks")
MAX_TRIANGLES = 255  # Unity's limit for a convex mesh collider


def tree(obj, matrix=None):
    obj.data.calc_loop_triangles()
    matrix = matrix or obj.matrix_world
    return BVHTree.FromPolygons([matrix @ v.co for v in obj.data.vertices], [t.vertices[:] for t in obj.data.loop_triangles])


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
