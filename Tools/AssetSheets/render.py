"""Takes a front and a back picture of every asset and writes down its facts, for build.py. Saves no Blender file.

blender -b --factory-startup -P Tools/AssetSheets/render.py                                  every asset
blender -b --factory-startup -P Tools/AssetSheets/render.py -- Truck_Dump_2Seat Cargo_Egg    only these Blender files

The nature, road and roadside files must be in Tools/Blender/build. nature.py, roads.py and roadside.py in Tools/Blender make them.
"""
import glob
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.join(HERE, "..", "Blender")
OUT = os.path.join(HERE, "build")
FOLDERS = ("Trucks", "Trailers", "Cargo", os.path.join("build", "Nature"), os.path.join("build", "Roads"), os.path.join("build", "Roadside"))
SIDES = {"front": -1, "back": 1}  # the front of every model points along -Y


def find_files(names):
    files = {}
    for folder in FOLDERS:
        found = [p for p in sorted(glob.glob(os.path.join(BLENDER, folder, "*.blend"))) if not os.path.basename(p).startswith("Review_")]
        if not found and not names:
            sys.exit(f"No Blender files in Tools/Blender/{folder}")
        files.update({os.path.basename(p)[:-6]: os.path.abspath(p) for p in found})
    missing = set(names) - set(files)
    if missing:
        sys.exit(f"No such Blender file: {', '.join(sorted(missing))}")
    return {n: p for n, p in files.items() if not names or n in names}


def find_assets(stem):
    """The objects of each asset in the open file. A cargo file can hold several loads."""
    if not stem.startswith("Cargo_"):
        return {stem: list(bpy.data.objects)}
    return {o.name: list(o.children_recursive) for o in bpy.data.objects if o.type == "EMPTY" and not o.parent and o.name.startswith("Cargo_")}


def triangles(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def add(name, data):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def shader(tree, kind):
    return next(n for n in tree.nodes if n.type == kind)


def make_studio():
    """The same light and floor for every asset."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1000, 800, 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    scene.world = bpy.data.worlds.new("Sheet_World")
    scene.world.use_nodes = True
    sky = shader(scene.world.node_tree, "BACKGROUND")
    sky.inputs[0].default_value = (0.62, 0.66, 0.72, 1)
    sky.inputs[1].default_value = 0.8

    camera = scene.camera = add("Sheet_Camera", bpy.data.cameras.new("Sheet_Camera"))
    camera.data.lens = 60
    camera.data.clip_start, camera.data.clip_end = 0.01, 2000
    sun = add("Sheet_Sun", bpy.data.lights.new("Sheet_Sun", "SUN"))
    sun.data.energy = 3
    sun.data.angle = 0.15
    mesh = bpy.data.meshes.new("Sheet_Floor")
    mesh.from_pydata([(-500, -500, 0), (500, -500, 0), (500, 500, 0), (-500, 500, 0)], [], [(0, 1, 2, 3)])
    grey = bpy.data.materials.new("Sheet_Floor")
    grey.use_nodes = True
    surface = shader(grey.node_tree, "BSDF_PRINCIPLED")
    surface.inputs["Base Color"].default_value = (0.5, 0.52, 0.55, 1)
    surface.inputs["Roughness"].default_value = 1
    mesh.materials.append(grey)
    return camera, sun, add("Sheet_Floor", mesh)


def aim(obj, place, target):
    obj.location = place
    obj.rotation_euler = (target - place).to_track_quat("-Z", "Y").to_euler()


def take_pictures(name, parts, points, low, middle, studio):
    camera, sun, floor = studio
    floor.location = (middle.x, middle.y, low.z)
    outline = [c for p in points[:: max(1, len(points) // 4000)] for c in p]
    for o in parts:
        o.hide_render = False
    for side, sign in SIDES.items():
        toward = Vector((-0.62 * sign, sign, 0.42)).normalized()
        aim(camera, middle + toward * 10, middle)
        aim(sun, middle + Vector((0.5 * sign, 0.8 * sign, 1.3)), middle)
        bpy.context.view_layer.update()
        place, _ = camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), outline)
        camera.location = place + toward * (place - middle).length * 0.14  # a little room around the asset
        bpy.context.scene.render.filepath = os.path.join(OUT, f"{name}_{side}.jpg")
        bpy.ops.render.render(write_still=True)
    for o in parts:
        o.hide_render = True


def pictures_used(materials):
    trees = [m.node_tree for m in materials if m.node_tree]
    return sorted({n.image.name for t in trees for n in t.nodes if n.type == "TEX_IMAGE" and n.image})


def record(name, path, objects, studio):
    meshes = sorted((o for o in objects if o.type == "MESH"), key=lambda o: o.name)
    boxes = [o for o in meshes if o.name.startswith("COL_")]
    versions = [o for o in meshes if o.name[:-1].endswith("_LOD")]
    parts = versions[:1] or [o for o in meshes if o.name.startswith("SM_")]
    points = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    low, high = (Vector([pick(p[i] for p in points) for i in range(3)]) for pick in (min, max))
    if name.startswith("Prop_"):
        low.z = 0  # posts go on below the ground
    take_pictures(name, parts, points, low, (low + high) / 2, studio)
    materials = {s.material for o in parts for s in o.material_slots if s.material}
    facts = {
        "name": name,
        "file": os.path.basename(path),
        "size": [round(x, 2) for x in high - low],
        "triangles": sum(map(triangles, parts)),
        "points": len(points),
        "parts": [o.name for o in parts],
        "materials": sorted(m.name for m in materials),
        "pictures": pictures_used(materials),
        "hit_boxes": len(boxes),
        "hit_box_triangles": sum(map(triangles, boxes)),
        "distance_versions": [triangles(o) for o in versions],
        "markers": sorted(o.name for o in objects if o.type == "EMPTY"),
        "shape_keys": sorted(k.name for o in parts if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]),
    }
    with open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(facts, f, indent=1)
    print("Q rendered", name)


def main():
    files = find_files(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    os.makedirs(OUT, exist_ok=True)
    for stem, path in files.items():
        bpy.ops.wm.open_mainfile(filepath=path)
        if "Studio" in bpy.data.collections:
            for o in list(bpy.data.collections["Studio"].all_objects):
                bpy.data.objects.remove(o)
        assets = find_assets(stem)
        for o in bpy.data.objects:
            o.hide_render = True
        studio = make_studio()
        bpy.context.view_layer.update()
        for name, objects in assets.items():
            record(name, path, objects, studio)


main()
