"""Writes one FBX per model from Tools/Blender/build/Nature into Assets/Models/Nature: blender -b --factory-startup -P export.py [-- names...]"""
import bpy, sys, os, glob
names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
here = os.path.dirname(os.path.abspath(__file__))
src, out = os.path.abspath(f'{here}/../build/Nature'), os.path.abspath(f'{here}/../../../Assets/Models/Nature')
files = {os.path.basename(p)[:-6]: p for p in sorted(glob.glob(src+'/*.blend')) if not os.path.basename(p).startswith('Review_')}
if not files or set(names) - set(files): sys.exit(f'Not in {src}: {sorted(set(names) - set(files)) or "any model"}')
for n, path in files.items():
    if names and n not in names: continue
    bpy.ops.wm.open_mainfile(filepath=path)
    for o in bpy.data.objects: o.hide_viewport = False; o.hide_set(False); o.select_set(True)
    # turn the points themselves, so every part arrives in Unity with no rotation and a scale of 1
    bpy.ops.export_scene.fbx(filepath=f'{out}/{n}.fbx', use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True,
                             mesh_smooth_type='OFF', colors_type='LINEAR', use_mesh_modifiers=False, bake_anim=False, path_mode='STRIP')
    print('Q exported', n)
im = next(i for i in bpy.data.images if i.name.startswith('T_Nature_Palette')); im.filepath_raw = f'{out}/T_Nature_Palette.png'; im.file_format = 'PNG'; im.save()
