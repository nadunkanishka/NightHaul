"""Writes one FBX per truck and trailer, and the tractor from the cargo, into Assets/Models: blender -b --factory-startup -P export_vehicles.py [-- names...]"""
import bpy, glob, os, sys
from bpy_extras.io_utils import axis_conversion
from mathutils import Matrix
here = os.path.dirname(os.path.abspath(__file__))
models = os.path.abspath(f'{here}/../../Assets/Models')
files = {os.path.basename(p)[:-6]: p for kind in ('Trucks/*', 'Trailers/*', 'Cargo/Cargo_Tractor') for p in sorted(glob.glob(f'{here}/{kind}.blend'))}
names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if set(names) - set(files): sys.exit(f'No such model: {sorted(set(names) - set(files))}')


def show(layer):
    """The hit boxes are in a hidden collection, and hidden parts are not exported."""
    layer.exclude = layer.hide_viewport = layer.collection.hide_viewport = False
    for child in layer.children: show(child)


def turn_axes(parts):
    """Turns the points of every part to Unity's axes, so that parts arrive with no rotation of their own.
    bake_space_transform is meant for this, but it moves parts of parts, such as the tailgate, to the wrong place."""
    turn = axis_conversion(to_forward='-Z', to_up='Y').to_4x4()
    local = {o: (o.parent.matrix_world.inverted() if o.parent else Matrix()) @ o.matrix_world for o in parts}
    for o, m in local.items():
        o.matrix_parent_inverse = Matrix()
        o.matrix_basis = (turn if o.parent else Matrix()) @ m @ turn.inverted()
    for mesh in {o.data for o in parts if o.type == 'MESH'}: mesh.transform(turn)


for name, path in files.items():
    if names and name not in names: continue
    bpy.ops.wm.open_mainfile(filepath=path)
    show(bpy.context.view_layer.layer_collection)
    studio = set(bpy.data.collections['Studio'].all_objects)     # cameras, lights and a floor for pictures
    for o in bpy.context.view_layer.objects:
        o.hide_viewport = False; o.hide_set(False); o.select_set(o not in studio)
    turn_axes(bpy.context.selected_objects)
    bpy.ops.export_scene.fbx(filepath=f'{models}/{os.path.basename(os.path.dirname(path))}/{name}.fbx', use_selection=True, object_types={'MESH', 'EMPTY'}, axis_forward='-Z', axis_up='Y',
                             apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='OFF', bake_anim=False, path_mode='STRIP')
    print('Q exported', name)
