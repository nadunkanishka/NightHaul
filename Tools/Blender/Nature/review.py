"""Puts the sample beside the truck: blender -b --factory-startup -P review.py -- <nature folder> <truck.blend> <out folder> <day|night|save>"""
import bpy, sys, math, os
from mathutils import Vector
src, truck, out, mode = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'
def app(p, want):
    with bpy.data.libraries.load(p) as (a, b): b.objects = [n for n in a.objects if want(n)]
    return b.objects
for o in app(truck, lambda n: n.startswith('SM_Truck') or n == 'Truck_Root'): sc.collection.objects.link(o)
lib = {}
def put(n, x, y, rot=0, s=1):
    if n not in lib: lib[n] = app(f'{src}/{n}.blend', lambda k: k.startswith('SM_') and k.endswith('_LOD0'))[0].data
    o = bpy.data.objects.new('SM_'+n, lib[n]); o.location = (x, y, 0); o.rotation_euler.z = math.radians(rot); o.scale = (s,)*3; sc.collection.objects.link(o)
for a in [('PineTree_1', -6.5, 5), ('PineTree_3', -12.2, 6.5, 40), ('CommonTree_2', 7.5, 7.5, 20), ('BirchTree_4', 2.2, 11, 10), ('Willow_1', -10.6, -4.2), ('CommonTree_Dead_1', 7.6, -4.6, 25), ('Willow_Dead_2', 12.5, 1.5, 30), ('BirchTree_Dead_3', -4.2, 9.5),
          ('BushBerries_2', -4.3, -1.2, 10), ('Bush_1', 4.6, 2.4, 60), ('Rock_7', 5.6, -7.0, 20), ('Rock_Moss_4', -5.9, -9.8, 15), ('Rock_3', 10.4, -1.2, 10), ('TreeStump_Moss', 3.5, -8.6, 200), ('WoodLog_Moss', -4.6, -5.6, 14), ('Grass', -2.9, -7.4), ('Grass_2', 4.6, -9.2, 80), ('Grass', -6.6, -4.0, 50), ('Grass_Short', -2.6, -4.2), ('Flowers', -2.2, -8.8),
          ('Plant_1', -3.2, -9.6, 30), ('Plant_4', 6.6, -9.0, 70), ('Plant_3', 2.7, -6.4), ('PineTree_2', 12.5, 13, 60), ('PineTree_4', -2.5, 15, 130), ('PineTree_5', -10.5, 13, 200), ('PineTree_1', 7, 17, 250, 1.1),
          ('PineTree_1', 8.5, -17, 15), ('PineTree_2', -8.5, -19, 75), ('PineTree_3', 12, -10, 160), ('PineTree_4', 5.5, -27, 220), ('PineTree_1', -5, -30, 100), ('CommonTree_Dead_4', -5.6, -15, 200), ('PineTree_5', 14, -24, 10), ('PineTree_2', -14, -27, 320)]: put(*a)
bpy.ops.mesh.primitive_plane_add(size=400); g = bpy.context.object; g.name = 'Review_Ground'; m = bpy.data.materials.new('M_Review_Ground'); m.use_nodes = True
b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.17, .135, .10, 1); b.inputs['Roughness'].default_value = .95; g.data.materials.append(m)
bpy.context.view_layer.update(); night = mode == 'night'
def lamp(kind, e, loc, look=None, rot=None, col=(1, 1, 1), **k):
    l = bpy.data.lights.new('Review_'+kind, kind); l.energy = e; l.color = col; [setattr(l, a, v) for a, v in k.items()]; o = bpy.data.objects.new(l.name, l); o.location = loc
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler() if look else [math.radians(x) for x in rot]; sc.collection.objects.link(o)
w = bpy.data.worlds.new('Review'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
if night:
    bg.inputs[0].default_value = (.020, .034, .060, 1); bg.inputs[1].default_value = 1.0; lamp('SUN', .55, (0, 0, 30), rot=(50, 0, 60), col=(.55, .70, 1), angle=.05)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -10, 12)); f = bpy.context.object; f.name = 'Review_Fog'; f.scale = (120, 120, 25); fm = bpy.data.materials.new('M_Review_Fog'); fm.use_nodes = True; ft = fm.node_tree; ft.nodes.clear()
    v = ft.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = .010; v.inputs['Anisotropy'].default_value = .3; ft.links.new(v.outputs[0], ft.nodes.new('ShaderNodeOutputMaterial').inputs['Volume']); f.data.materials.append(fm)
    h = bpy.data.objects['SM_Truck_Lights_Head']; P = [h.matrix_world@Vector(c) for c in h.bound_box]; y = min(p.y for p in P)-.05; z = sum(p.z for p in P)/8
    for x in (min(p.x for p in P)+.12, max(p.x for p in P)-.12): lamp('SPOT', 3600, (x, y, z), look=(x*1.5, y-20, .5), col=(1, .86, .62), spot_size=math.radians(62), spot_blend=.7, shadow_soft_size=.08)
    eye, at, lens = (4.6, 9.2, 5.0), (-1.6, -10, 1.6), 26
else:
    bg.inputs[0].default_value = (.60, .66, .72, 1); bg.inputs[1].default_value = .75; lamp('SUN', 3.0, (0, 0, 30), rot=(48, 0, 38), col=(1, .95, .88), angle=.1)
    eye, at, lens = (5.6, -22.5, 4.6), (-1.5, 0, 3.7), 30
cam = bpy.data.objects.new('Review_Camera', bpy.data.cameras.new('Review_Camera')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = lens; cam.data.clip_end = 500; cam.location = eye
cam.rotation_euler = (Vector(at)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
if not night:   # keep the road clear for the day camera
    for o in sc.objects:
        if o.name.startswith(('SM_Pine', 'SM_Common')) and o.location.y < -9.5: o.hide_render = True
if night:       # and the trees beside the night camera out of its view
    for o in sc.objects:
        if o.name.startswith(('SM_CommonTree_2', 'SM_BirchTree_4', 'SM_BirchTree_Dead', 'SM_Bush_1', 'SM_Rock_3', 'SM_Willow_Dead')): o.hide_render = True
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 48; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = .6 if night else 0
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.image_settings.file_format = 'PNG'
if mode == 'save': bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'Review_Sample.blend'), compress=True)
else: sc.render.filepath = f'{out}/review_{mode}.png'; bpy.ops.render.render(write_still=True)
