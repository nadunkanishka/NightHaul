"""Writes one FBX per model for Unity: blender -b --factory-startup -P export.py -- <nature folder> <Unity Assets/Models/Nature folder> [names...]"""
import bpy, sys, os, glob
src, out, *names = sys.argv[sys.argv.index('--')+1:]
src, out = os.path.abspath(src), os.path.abspath(out)     # Blender would look for a relative path beside the open file
os.makedirs(out, exist_ok=True)
for n in names or sorted(os.path.basename(p)[:-6] for p in glob.glob(src+'/*.blend') if not os.path.basename(p).startswith('Review_')):
    bpy.ops.wm.open_mainfile(filepath=f'{src}/{n}.blend')
    for o in bpy.data.objects: o.hide_viewport = False; o.hide_set(False); o.select_set(True)
    # turn the points themselves, so every part arrives in Unity with no rotation and a scale of 1
    bpy.ops.export_scene.fbx(filepath=f'{out}/{n}.fbx', use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True,
                             mesh_smooth_type='OFF', colors_type='LINEAR', use_mesh_modifiers=False, bake_anim=False, path_mode='STRIP')
    print('Q exported', n)
im = next(i for i in bpy.data.images if i.name.startswith('T_Nature_Palette')); im.filepath_raw = f'{out}/T_Nature_Palette.png'; im.file_format = 'PNG'; im.save()
